"""Testes do recorte e da anonimizacao de compatibilidade (T4b.3 e T4b.5)."""

from __future__ import annotations

import gzip
import json
from pathlib import Path
from typing import Any

import pytest

from graphow.storage.sqlite_store import SQLiteEventStore
from tests.compat.anonimizacao import anonimizar_eventos, gerar_recorte, ler_linhas, validar_caminho_leitura
from tests.compat.recorte import amostrar_runs, eventos_brutos, levantar_historia


def _linha(
    seq: int,
    tipo: str,
    payload: dict[str, Any],
    autor: str = "pessoa",
    papel: str = "humano",
    versao_ontologia: str | None = "1.4.0",
) -> dict[str, Any]:
    """Linha no formato da tabela `eventos`."""
    return {
        "id": f"e{seq}",
        "seq": seq,
        "timestamp_utc": f"2026-01-01T00:00:{seq:02d}+00:00",
        "autor": autor,
        "papel": papel,
        "origem": "humano",
        "tipo_evento": tipo,
        "payload_json": json.dumps(payload),
        "versao_ontologia": versao_ontologia,
    }


def _no(seq: int, id_no: str, tipo_no: str, **propriedades: Any) -> dict[str, Any]:
    """Evento de criacao de no com rotulo de texto livre."""
    return _linha(
        seq,
        "no_criado",
        {"id": id_no, "tipo": tipo_no, "rotulo": "Texto Sigiloso", "propriedades": propriedades},
    )


def _aresta(seq: int, origem: str, destino: str, tipo: str) -> dict[str, Any]:
    """Evento de criacao de aresta."""
    return _linha(
        seq,
        "aresta_criada",
        {"id": f"{origem}>{destino}", "origem_id": origem, "destino_id": destino, "tipo": tipo},
    )


def _cenario() -> list[dict[str, Any]]:
    """Cenario completo com Goal, Tasks, Evidence, Question, Constraint, Projeto e Aprendizado."""
    linhas = [
        _no(1, "p1", "Projeto", nivel_autonomia="estrito", governanca={"preset": "personalizada", "personalizada": {"excluir": "humano"}}),
        _no(2, "g-grande", "Goal", status="em_andamento", planos=[{"versao": 1, "seq": 1, "aprovado_por": "David Leati", "papel": "humano"}]),
        _no(3, "g-pequeno", "Goal"),
        _no(4, "e-solta", "Evidence"),
    ]
    for i in range(3):
        linhas += [_no(10 + i, f"t{i}", "Task", status="pendente", descricao="Texto Sigiloso", arquivos_alvo=["a", "b"])]
        linhas += [_aresta(20 + i, "g-grande", f"t{i}", "decompoe")]
    linhas += [_no(30, "t-fora", "Task"), _aresta(31, "g-pequeno", "t-fora", "decompoe")]
    linhas += [_no(32, "ev", "Evidence", veredito="rejeitado", resultado="Texto Sigiloso"), _aresta(33, "ev", "t0", "deriva_de")]
    return linhas


def test_recorte_preserva_todo_o_log_e_descarta_texto_livre() -> None:
    """Todo tipo de no sobrevive sem rotulo nem texto livre (T4b.3)."""
    saida = anonimizar_eventos(_cenario())
    criados = [e for e in saida if e["tipo_evento"] == "no_criado"]

    assert sorted(e["payload"]["tipo"] for e in criados) == [
        "Evidence", "Evidence", "Goal", "Goal", "Projeto", "Task", "Task", "Task", "Task"
    ]
    assert not any("Sigiloso" in json.dumps(e) for e in saida)
    assert not any("David" in json.dumps(e) for e in saida)
    assert not any(k in e["payload"] for e in saida for k in ("rotulo", "descricao", "resultado"))


def test_arestas_so_entram_com_as_duas_pontas_mesmo_com_amostra_de_runs() -> None:
    """Toda aresta do recorte liga dois nos criados no recorte."""
    linhas = _cenario() + [
        _linha(40, "execucao_concluida", {"id": "run-1", "id_sessao": "sess-1", "resumo": "Segredo"}, "exec", "executor"),
        _linha(41, "execucao_concluida", {"id": "run-2", "id_sessao": "sess-1", "resumo": "Segredo"}, "exec", "executor"),
        _no(42, "sess-1", "Sessao", status="concluida"),
        _aresta(43, "sess-1", "run-1", "produz"),
        _aresta(44, "sess-1", "run-2", "produz"),
    ]
    historia = levantar_historia(eventos_brutos(linhas))
    mantidos = amostrar_runs(historia, 1)
    assert len(mantidos) == 1

    saida = anonimizar_eventos(linhas, runs_mantidos=mantidos)
    nos = {e["payload"]["id"] for e in saida if e["tipo_evento"] == "no_criado"}
    runs_exec = {e["payload"]["id"] for e in saida if e["tipo_evento"].startswith("execucao_")}
    todos_nos = nos | runs_exec
    arestas = [e["payload"] for e in saida if e["tipo_evento"] == "aresta_criada"]

    assert len(arestas) == 6
    assert all(a["origem_id"] in todos_nos and a["destino_id"] in todos_nos for a in arestas)


def test_propriedades_da_lista_branca_viram_forma_sem_conteudo() -> None:
    """Categoricas ficam, estruturadas perdem autor, listas viram contagem, texto vira presenca."""
    saida = anonimizar_eventos(_cenario())
    task = next(e for e in saida if e["payload"].get("tipo") == "Task")
    assert task["payload"]["propriedades"] == {"status": "pendente", "n_arquivos_alvo": 2, "tem_descricao": True}

    evidencia = next(
        e for e in saida if e["payload"].get("tipo") == "Evidence" and e["payload"]["propriedades"]
    )
    assert evidencia["payload"]["propriedades"] == {"veredito": "rejeitado"}

    projeto = next(e for e in saida if e["payload"].get("tipo") == "Projeto")
    assert projeto["payload"]["propriedades"] == {
        "nivel_autonomia": "estrito",
        "governanca": {"preset": "personalizada"},
    }

    goal = next(e for e in saida if e["payload"].get("tipo") == "Goal" and "planos" in e["payload"]["propriedades"])
    assert goal["payload"]["propriedades"] == {
        "status": "em_andamento",
        "planos": [{"versao": 1, "seq": 1, "papel": "humano"}],
    }


def test_t4b3_descarta_rotulo_descricao_pergunta_resposta_e_caminhos_edge_case() -> None:
    """T4b.3: texto livre com rotulo, descricao, pergunta, resposta e caminho de arquivo some por completo."""
    segredo = "C:\\Users\\david\\Documents\\segredo.py"
    linhas = [
        {
            **_no(
                1,
                "q1",
                "Question",
                status="respondida",
                pergunta="Qual e o email david@exemplo.com?",
                resposta=f"Veja {segredo}",
                aberta_por="David Leati",
                papel_de_quem_abriu="humano",
            ),
            "autor": "David Leati",
        },
        _no(2, "c1", "Constraint", tipo="criterio_aceite", descricao=f"Nao ler {segredo}"),
        _no(3, "a1", "Aprendizado", alcance="global", promovido_por="David Leati", promovido_por_papel="arbitro", como_aplicar="segredo"),
        _no(4, "d1", "Decision", alcance="Texto livre longo que nao e identificador", status="adotada"),
        _no(5, "art1", "Artifact", arquivo=segredo, caminho_local=segredo, descricao="Descricao secreta"),
    ]
    saida = anonimizar_eventos(linhas)
    serializado = json.dumps(saida, ensure_ascii=False)

    for termo in ("David", "Leati", "david@exemplo.com", "Users", "segredo.py", "Texto livre"):
        assert termo not in serializado

    por_tipo = {e["payload"]["tipo"]: e["payload"]["propriedades"] for e in saida}
    assert por_tipo["Question"]["tem_pergunta"] is True
    assert por_tipo["Question"]["tem_resposta"] is True
    assert por_tipo["Question"]["aberta_por"] == "humano-1"
    assert por_tipo["Constraint"] == {"tipo": "criterio_aceite", "tem_descricao": True}
    assert por_tipo["Aprendizado"] == {
        "alcance": "global",
        "promovido_por": "humano-1",
        "promovido_por_papel": "arbitro",
        "tem_como_aplicar": True,
    }
    assert por_tipo["Decision"] == {"status": "adotada"}
    assert por_tipo["Artifact"] == {"tem_descricao": True}


def test_atualizacao_so_de_posicao_e_descartada_edge_case() -> None:
    """Caso de borda: mover o no no canvas nao deixa rastro, mas a mudanca de status sim."""
    linhas = _cenario() + [
        _linha(40, "no_atualizado", {"id": "t0", "propriedades": {"pos_x": 1, "pos_y": 2}}),
        _linha(
            41,
            "no_atualizado",
            {"id": "t0", "propriedades": {"pos_x": 3, "status": "em_andamento", "assumida_por": "agente-x"}},
        ),
    ]
    saida = [e for e in anonimizar_eventos(linhas) if e["tipo_evento"] == "no_atualizado"]

    assert [e["seq"] for e in saida] == [41]
    assert saida[0]["payload"]["propriedades"] == {"status": "em_andamento", "assumida_por": "agente-1"}


def test_autores_viram_rotulos_e_preservam_o_papel() -> None:
    """Humano e agente ganham rotulos numerados; o papel segue no evento."""
    linhas = _cenario() + [
        _linha(50, "no_atualizado", {"id": "t1", "propriedades": {"status": "concluido"}}, "exec-9", "executor")
    ]
    saida = anonimizar_eventos(linhas)

    assert {(e["autor"], e["papel"]) for e in saida} == {("humano-1", "humano"), ("agente-1", "executor")}


def test_t4b5_recusa_caminho_dentro_de_appdata_local_graphow_edge_case(tmp_path: Path) -> None:
    """T4b.5: o gerador recusa ler qualquer caminho dentro de AppData\\Local\\graphow."""
    proibido = tmp_path / "Users" / "pessoa" / "AppData" / "Local" / "graphow" / "graphow.db"
    proibido.parent.mkdir(parents=True)
    proibido.write_bytes(b"")

    with pytest.raises(ValueError, match="AppData"):
        validar_caminho_leitura(proibido)
    with pytest.raises(ValueError, match="AppData"):
        ler_linhas(proibido)


def test_t4b5_gerar_recorte_le_copia_em_ro_e_amostra_runs_se_passar_limite(tmp_path: Path) -> None:
    """Gerar recorte monta manifesto coerente e amostra Runs quando excede limite_bytes."""
    copia = tmp_path / "copia.db"
    with SQLiteEventStore(copia) as store:
        from tests.compat.anonimizacao import _para_evento_log

        for linha in _cenario() + [
            _linha(40, "no_criado", {"id": "sess-1", "tipo": "Sessao", "rotulo": "Segredo"}, "pessoa", "humano"),
            _linha(41, "execucao_concluida", {"id": "run-1", "id_sessao": "sess-1", "resumo": "Segredo"}, "exec", "executor"),
            _linha(42, "execucao_concluida", {"id": "run-2", "id_sessao": "sess-1", "resumo": "Segredo"}, "exec", "executor"),
            _linha(43, "execucao_concluida", {"id": "run-3", "id_sessao": "sess-1", "resumo": "Segredo"}, "exec", "executor"),
        ]:
            payload = json.loads(linha["payload_json"])
            ev = _para_evento_log(
                {
                    "id": linha["id"],
                    "seq": linha["seq"],
                    "timestamp_utc": linha["timestamp_utc"],
                    "autor": linha["autor"],
                    "papel": linha["papel"],
                    "origem": linha["origem"],
                    "tipo_evento": linha["tipo_evento"],
                    "payload": payload,
                    "versao_ontologia": linha["versao_ontologia"],
                }
            )
            store.append_evento(ev)

    saida_dir = tmp_path / "saida"
    recorte_path, manifesto_path, manifesto = gerar_recorte(copia, saida_dir, limite_bytes=400)

    assert recorte_path.is_file() and manifesto_path.is_file()
    assert manifesto["runs_total"] == 3
    assert manifesto["runs_amostrados"] is True
    assert manifesto["runs_no_recorte"] < 3
    with gzip.open(recorte_path, "rt", encoding="utf-8") as arq:
        assert "Segredo" not in arq.read()
