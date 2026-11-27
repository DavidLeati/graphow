"""T4o2.3: `registrar_evidencia` grava a Evidence da Sessao com o ponteiro inteiro e recusa o meio ponteiro nomeando o que falta."""

from pathlib import Path
from typing import Any

import pytest

from graphow.core.types import TipoAresta, TipoNo

from tests.mcp.apoio_memoria_da_sessao import COMMIT, EVIDENCIA_DE_ARQUIVO, EVIDENCIA_DE_FONTE, banco_vazio, nos_do_tipo, total_de_nos

# (ponteiro, o que a recusa tem de nomear)
MEIOS_PONTEIROS: list[tuple[dict[str, Any], str]] = [
    ({"afirmacao": "a", "arquivo": "a.py", "trecho": "x", "commit": COMMIT}, "linhas"),
    ({"afirmacao": "a", "arquivo": "a.py", "linhas": "1", "commit": COMMIT}, "trecho"),
    ({"afirmacao": "a", "arquivo": "a.py", "linhas": "1-2", "trecho": "x"}, "sha256"),
    ({"afirmacao": "a", "arquivo": "a.py", "linhas": "1-2", "trecho": "x", "commit": "nao-e-hash"}, "commit"),
    ({"afirmacao": "a", "trecho": "x"}, "fonte"),
    ({"afirmacao": "a", "linhas": "1-2"}, "fonte"),
    ({"afirmacao": "a", "fonte": "uma ata"}, "trecho"),
    ({"afirmacao": "a"}, "fonte"),
]


def _pedido(repositorio: Path, ponteiro: dict[str, Any], id_sessao: str = "sess-1") -> dict[str, Any]:
    """Os argumentos de `registrar_evidencia` de uma sessao que ainda nao existe."""
    return {"id_sessao": id_sessao, "repositorio": str(repositorio), **ponteiro}


def test_evidencia_de_arquivo_com_ponteiro_inteiro_nasce_com_a_sessao_nominal(tmp_path: Path) -> None:
    """A Evidence leva o ponteiro nas propriedades, pende da Sessao por `produz`, e a Sessao entra no mesmo lote."""
    servidor, kernel = banco_vazio()

    resposta = servidor.executar_ferramenta("registrar_evidencia", _pedido(tmp_path, EVIDENCIA_DE_ARQUIVO))

    assert resposta["sucesso"] is True, resposta
    (evidencia,) = nos_do_tipo(kernel, TipoNo.EVIDENCE)
    assert resposta["id_evidencia"] == evidencia.id and evidencia.rotulo == "somar devolve a soma"
    assert {chave: evidencia.obter_propriedade(chave) for chave in ("arquivo", "linhas", "trecho", "commit")} == {
        chave: EVIDENCIA_DE_ARQUIVO[chave] for chave in ("arquivo", "linhas", "trecho", "commit")
    }
    produzidas = kernel.obter_view().obter_arestas_saida("sess-1", TipoAresta.PRODUZ)
    assert [a.destino_id for a in produzidas] == [evidencia.id]
    assert len(nos_do_tipo(kernel, TipoNo.SESSAO)) == 1


def test_evidencia_de_fonte_com_trecho_e_local_e_aceita_nominal(tmp_path: Path) -> None:
    """T4o2.3: com `fonte` e `trecho` basta; o `local` e opcional e fica guardado."""
    servidor, kernel = banco_vazio()

    sem_local = servidor.executar_ferramenta("registrar_evidencia", _pedido(tmp_path, EVIDENCIA_DE_FONTE))
    com_local = servidor.executar_ferramenta("registrar_evidencia", _pedido(tmp_path, {**EVIDENCIA_DE_FONTE, "local": "minuto 14"}))

    assert sem_local["sucesso"] is True and com_local["sucesso"] is True, (sem_local, com_local)
    assert kernel.obter_view().obter_no(com_local["id_evidencia"]).obter_propriedade("local") == "minuto 14"
    assert sem_local["id_evidencia"] != com_local["id_evidencia"] and len(nos_do_tipo(kernel, TipoNo.SESSAO)) == 1


def test_evidencia_com_sha256_no_lugar_do_commit_e_aceita_nominal(tmp_path: Path) -> None:
    """O arquivo fora de repositorio git ancora no `sha256` do conteudo."""
    servidor, _ = banco_vazio()
    ponteiro = {chave: valor for chave, valor in EVIDENCIA_DE_ARQUIVO.items() if chave != "commit"} | {"sha256": "ab" * 32}

    resposta = servidor.executar_ferramenta("registrar_evidencia", _pedido(tmp_path, ponteiro))

    assert resposta["sucesso"] is True, resposta


@pytest.mark.parametrize(("ponteiro", "campo"), MEIOS_PONTEIROS, ids=lambda valor: str(valor)[:30])
def test_meio_ponteiro_e_recusado_nomeando_o_que_falta_edge_case(tmp_path: Path, ponteiro: dict[str, Any], campo: str) -> None:
    """T4o2.3: `trecho` sem `linhas`, arquivo sem `commit` nem `sha256` e os demais voltam recusados com o campo, e nada e gravado."""
    servidor, kernel = banco_vazio()

    resposta = servidor.executar_ferramenta("registrar_evidencia", _pedido(tmp_path, ponteiro))

    assert resposta["sucesso"] is False
    assert f"'{campo}'" in resposta["erro"], resposta["erro"]
    assert total_de_nos(kernel) == 0


def test_a_recusa_do_ponteiro_diz_o_campo_no_contexto_edge_case(tmp_path: Path) -> None:
    """A mensagem estruturada traz `campo=` para o agente corrigir sem adivinhar."""
    servidor, _ = banco_vazio()

    resposta = servidor.executar_ferramenta("registrar_evidencia", _pedido(tmp_path, MEIOS_PONTEIROS[0][0]))

    assert "campo=linhas" in resposta["erro"]


def test_o_kernel_segue_recusando_o_que_a_ferramenta_deixaria_passar_edge_case(tmp_path: Path) -> None:
    """A recusa do kernel chega com o modo de falha e a mensagem: o trecho tem mais linhas que a faixa."""
    servidor, kernel = banco_vazio()
    ponteiro = {**EVIDENCIA_DE_ARQUIVO, "linhas": "1", "trecho": "a\nb\nc"}

    resposta = servidor.executar_ferramenta("registrar_evidencia", _pedido(tmp_path, ponteiro))

    assert resposta["sucesso"] is False
    assert "linhas" in (resposta.get("mensagem") or resposta.get("erro", ""))
    assert total_de_nos(kernel) == 0
