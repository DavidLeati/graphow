"""T4o2.5: `registrar_decisao` com `id_sessao` pendura a Decision na Sessao; com `id_goal`, grava como na T4g1."""

from pathlib import Path

from graphow.core.types import TipoAresta, TipoNo

from tests.mcp.apoio_goal_do_gerente import argumentos_do_goal
from tests.mcp.apoio_memoria_da_sessao import banco_vazio, nos_do_tipo, total_de_nos


def test_decisao_com_id_sessao_pende_da_sessao_que_nasce_no_mesmo_lote_nominal(tmp_path: Path) -> None:
    """A Decision e produzida pela Sessao, e a Sessao, o Projeto dela e a Decision entram num lote so."""
    servidor, kernel = banco_vazio()

    resposta = servidor.executar_ferramenta(
        "registrar_decisao", {"id_sessao": "sess-1", "repositorio": str(tmp_path), "texto": "usar sqlite", "motivo": "ja esta no projeto"}
    )

    assert resposta["sucesso"] is True, resposta
    view = kernel.obter_view()
    (decisao,) = nos_do_tipo(kernel, TipoNo.DECISION)
    assert decisao.id == resposta["id_decisao"] and decisao.obter_propriedade("motivo") == "ja esta no projeto"
    assert [a.destino_id for a in view.obter_arestas_saida("sess-1", TipoAresta.PRODUZ)] == [decisao.id]
    assert [a.origem_id for a in view.obter_arestas_entrada("sess-1", TipoAresta.CONTEM)] == [nos_do_tipo(kernel, TipoNo.PROJETO)[0].id]
    assert not view.obter_arestas_entrada(decisao.id, TipoAresta.CONTEM)


def test_segunda_decisao_da_sessao_nao_cria_outra_sessao_nominal(tmp_path: Path) -> None:
    """A segunda encontra a Sessao e so ganha o proximo id."""
    servidor, kernel = banco_vazio()
    pedido = {"id_sessao": "sess-1", "repositorio": str(tmp_path), "texto": "t", "motivo": "m"}

    primeira = servidor.executar_ferramenta("registrar_decisao", pedido)
    segunda = servidor.executar_ferramenta("registrar_decisao", {**pedido, "texto": "outra", "substitui": primeira["id_decisao"]})

    assert segunda["sucesso"] is True, segunda
    assert primeira["id_decisao"] != segunda["id_decisao"] and len(nos_do_tipo(kernel, TipoNo.SESSAO)) == 1
    substituicoes = kernel.obter_view().obter_arestas_saida(segunda["id_decisao"], TipoAresta.SUBSTITUI)
    assert [a.destino_id for a in substituicoes] == [primeira["id_decisao"]]


def test_decisao_com_id_goal_grava_como_na_t4g1_nominal(tmp_path: Path) -> None:
    """T4o2.5: o Goal contem a Decision e ela o orienta; nenhuma Sessao nasce."""
    servidor, kernel = banco_vazio()
    id_goal = servidor.executar_ferramenta("definir_goal", argumentos_do_goal(str(tmp_path), decisoes=[]))["id_goal"]

    resposta = servidor.executar_ferramenta("registrar_decisao", {"id_goal": id_goal, "texto": "t", "motivo": "m"})

    assert resposta["sucesso"] is True, resposta
    view = kernel.obter_view()
    assert [a.origem_id for a in view.obter_arestas_entrada(resposta["id_decisao"], TipoAresta.CONTEM)] == [id_goal]
    assert [a.destino_id for a in view.obter_arestas_saida(resposta["id_decisao"], TipoAresta.ORIENTA)] == [id_goal]
    assert nos_do_tipo(kernel, TipoNo.SESSAO) == []


def test_decisao_sem_id_goal_nem_id_sessao_ou_com_os_dois_e_recusada_nomeando_os_campos_edge_case(tmp_path: Path) -> None:
    """Caso de borda: a Decision pende de um Goal ou de uma Sessao, nunca de nenhum nem dos dois."""
    servidor, kernel = banco_vazio()
    base = {"texto": "t", "motivo": "m"}

    nenhum = servidor.executar_ferramenta("registrar_decisao", base)
    ambos = servidor.executar_ferramenta("registrar_decisao", {**base, "id_goal": "g", "id_sessao": "s", "repositorio": str(tmp_path)})

    assert nenhum["sucesso"] is False and "id_goal" in nenhum["erro"] and "id_sessao" in nenhum["erro"]
    assert ambos["sucesso"] is False and "id_goal" in ambos["erro"] and "id_sessao" in ambos["erro"]
    assert total_de_nos(kernel) == 0


def test_decisao_da_sessao_que_substitui_o_que_nao_e_decisao_e_recusada_edge_case(tmp_path: Path) -> None:
    """Caso de borda: `substitui` aponta uma Decision que existe."""
    servidor, kernel = banco_vazio()

    resposta = servidor.executar_ferramenta(
        "registrar_decisao", {"id_sessao": "sess-1", "repositorio": str(tmp_path), "texto": "t", "motivo": "m", "substitui": "dec-fantasma"}
    )

    assert resposta["sucesso"] is False and "dec-fantasma" in resposta["erro"]
    assert total_de_nos(kernel) == 0
