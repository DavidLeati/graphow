"""O hook não cria nó: a telemetria leva a sessão do humano, a Sessao que já existe só muda de status (T4f5.1, .2, .8)."""

import json
from pathlib import Path
from typing import Any

from graphow.context.protocolo import TITULO_DO_PROTOCOLO
from graphow.core.repositorio import localizar_raiz_do_repositorio, texto_da_raiz
from graphow.core.types import TipoNo
from tests.harness.apoio_do_hook import (
    contar_eventos,
    executar_hook,
    gravar_como_humano,
    ler_grafo,
    linhas_da_telemetria,
)
from tests.kernel.lotes_sob_o_projeto import aresta, no

SESSAO: str = "sess-do-hook"
MODELO: str = "claude-opus-5"


def _repositorio(raiz: Path) -> Path:
    """Uma pasta com `.git`, que é onde o hook roda."""
    (raiz / ".git").mkdir(parents=True)
    return raiz


def _transcricao(pasta: Path) -> Path:
    """A transcrição de duas respostas do modelo, com tokens e instantes."""
    pasta.mkdir(parents=True, exist_ok=True)
    caminho = pasta / f"{SESSAO}.jsonl"
    usos = (("m1", "2026-11-24T10:00:00.000Z", 10, 5), ("m2", "2026-11-24T10:05:00.000Z", 20, 7))
    linhas = [
        {
            "type": "assistant",
            "timestamp": instante,
            "message": {"id": mensagem, "model": MODELO, "usage": {"input_tokens": entrada, "output_tokens": saida}, "content": []},
        }
        for mensagem, instante, entrada, saida in usos
    ]
    caminho.write_text("\n".join(json.dumps(linha) for linha in linhas) + "\n", encoding="utf-8")
    return caminho


def _payload(repositorio: Path, **campos: Any) -> dict[str, Any]:
    """O JSON que o ambiente entrega ao hook."""
    return {"session_id": SESSAO, "cwd": str(repositorio), **campos}


def test_inicio_e_fim_so_deixam_a_linha_da_telemetria_e_nenhum_evento_nominal(tmp_path: Path) -> None:
    """T4f5.1: numa pasta de repositório, SessionStart e SessionEnd não acrescentam evento; a telemetria tem a sessão do humano."""
    repositorio = _repositorio(tmp_path / "meu-repo")
    transcricao = _transcricao(tmp_path / "transcricoes")

    assert executar_hook("inicio", tmp_path, _payload(repositorio, model=MODELO, source="startup"))[0] == 0
    assert executar_hook("fim", tmp_path, _payload(repositorio, transcript_path=str(transcricao), reason="other"))[0] == 0

    assert contar_eventos(tmp_path) == 0
    (linha,) = linhas_da_telemetria(tmp_path)
    assert (linha["papel"], linha["session_id"], linha["id_goal"]) == ("humano", SESSAO, "")
    assert linha["repositorio"] == texto_da_raiz(localizar_raiz_do_repositorio(repositorio))
    assert linha["inicio"] and linha["fim"]
    assert linha["modelo"] == MODELO
    assert json.loads(linha["tokens_json"]) == {"entrada": 30, "saida": 12, "cache_leitura": 0, "cache_criacao": 0, "total": 42}
    assert linha["turnos"] == 2


def test_inicio_de_sessao_retomada_reabre_a_mesma_linha_nominal(tmp_path: Path) -> None:
    """Uma linha por sessão: o início de uma sessão retomada não abre uma segunda linha."""
    repositorio = _repositorio(tmp_path / "meu-repo")

    for fase in ("inicio", "fim", "inicio", "fim"):
        assert executar_hook(fase, tmp_path, _payload(repositorio, model=MODELO))[0] == 0

    assert len(linhas_da_telemetria(tmp_path)) == 1
    assert contar_eventos(tmp_path) == 0


def _projeto_com_goal_e_duvida(dados: Path, repositorio: Path) -> None:
    """O Projeto do repositório, um Goal aberto e uma Question aberta que pende do Goal."""
    gravar_como_humano(
        dados,
        (
            no("proj-meu-repo", "Projeto", repositorio=texto_da_raiz(localizar_raiz_do_repositorio(repositorio))),
            no("goal-validar", "Goal", descricao="Validar o e-mail", status="pendente"),
            aresta("proj-meu-repo", "goal-validar", "contem"),
            no("q-aberta", "Question", status="aberta", pergunta="Qual e o formato do e-mail?"),
            aresta("goal-validar", "q-aberta", "contem"),
        ),
    )


def test_inicio_com_projeto_traz_projeto_goal_duvida_e_sessao_nominal(tmp_path: Path) -> None:
    """T4f5.2: a saída do SessionStart diz o Projeto, o Goal aberto, a dúvida aberta e o id da sessão, todos com o id."""
    repositorio = _repositorio(tmp_path / "meu-repo")
    _projeto_com_goal_e_duvida(tmp_path, repositorio)
    eventos = contar_eventos(tmp_path)

    codigo, saida = executar_hook("inicio", tmp_path, _payload(repositorio, model=MODELO))

    assert codigo == 0
    for esperado in ("proj-meu-repo", "goal-validar", "q-aberta", SESSAO, TITULO_DO_PROTOCOLO):
        assert esperado in saida, esperado
    assert contar_eventos(tmp_path) == eventos


def test_inicio_sem_projeto_traz_so_a_sessao_e_o_protocolo_edge_case(tmp_path: Path) -> None:
    """T4f5.2: num repositório sem Projeto, a saída traz o id da sessão e o protocolo, e o grafo segue vazio."""
    repositorio = _repositorio(tmp_path / "meu-repo")

    codigo, saida = executar_hook("inicio", tmp_path, _payload(repositorio, model=MODELO))

    assert codigo == 0
    assert SESSAO in saida
    assert TITULO_DO_PROTOCOLO in saida
    assert "### Goals abertos" not in saida
    assert "### Aprendizados aplicaveis" not in saida
    assert contar_eventos(tmp_path) == 0
    assert ler_grafo(tmp_path).listar_nos_por_tipo(TipoNo.PROJETO) == []


def _sessao_do_hook_no_grafo(dados: Path, repositorio: Path, status: str) -> None:
    """O Projeto do repositório e a Sessao com o id da sessão do hook, no status dado."""
    gravar_como_humano(
        dados,
        (
            no("proj-meu-repo", "Projeto", repositorio=texto_da_raiz(localizar_raiz_do_repositorio(repositorio))),
            no(SESSAO, "Sessao", status=status),
            aresta("proj-meu-repo", SESSAO, "contem"),
        ),
    )


def test_fim_conclui_e_inicio_reabre_a_sessao_que_existe_com_um_evento_cada_nominal(tmp_path: Path) -> None:
    """T4f5.8: `ativa` passa a `concluida` no fim, com um evento só, e volta a `ativa` no início da mesma sessão."""
    repositorio = _repositorio(tmp_path / "meu-repo")
    _sessao_do_hook_no_grafo(tmp_path, repositorio, "ativa")
    antes = contar_eventos(tmp_path)

    assert executar_hook("fim", tmp_path, _payload(repositorio, reason="other"))[0] == 0
    assert ler_grafo(tmp_path).obter_no(SESSAO).obter_propriedade("status") == "concluida"  # type: ignore[union-attr]
    assert contar_eventos(tmp_path) == antes + 1

    assert executar_hook("inicio", tmp_path, _payload(repositorio, source="resume"))[0] == 0
    assert ler_grafo(tmp_path).obter_no(SESSAO).obter_propriedade("status") == "ativa"  # type: ignore[union-attr]
    assert contar_eventos(tmp_path) == antes + 2


def test_sem_a_sessao_no_grafo_os_dois_disparos_nao_gravam_evento_edge_case(tmp_path: Path) -> None:
    """T4f5.8: a Sessao nasce na primeira escrita de memória, e não no hook; sem ela, nenhum evento."""
    repositorio = _repositorio(tmp_path / "meu-repo")
    gravar_como_humano(tmp_path, (no("proj-meu-repo", "Projeto", repositorio=texto_da_raiz(localizar_raiz_do_repositorio(repositorio))),))
    antes = contar_eventos(tmp_path)

    executar_hook("inicio", tmp_path, _payload(repositorio, source="startup"))
    executar_hook("fim", tmp_path, _payload(repositorio, reason="other"))

    assert contar_eventos(tmp_path) == antes
    assert not ler_grafo(tmp_path).contem_no(SESSAO)


def test_sessao_ja_concluida_nao_gera_evento_no_fim_edge_case(tmp_path: Path) -> None:
    """Caso de borda: o fim de uma Sessao que já está `concluida` não escreve de novo."""
    repositorio = _repositorio(tmp_path / "meu-repo")
    _sessao_do_hook_no_grafo(tmp_path, repositorio, "concluida")
    antes = contar_eventos(tmp_path)

    executar_hook("fim", tmp_path, _payload(repositorio, reason="other"))

    assert contar_eventos(tmp_path) == antes
