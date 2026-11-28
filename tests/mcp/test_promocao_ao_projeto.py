"""A promoção do aprendizado pela ferramenta: outra sessão, no Projeto autônomo (T4o3.4 a T4o3.6; T4o1.4 na origem)."""

import pytest

from graphow.core.types import TipoAresta
from graphow.kernel.patch_models import ItemPatch, OperacaoPatch
from graphow.kernel.write_kernel import WriteKernel
from graphow.mcp.identidade_sessao import IdentidadeSessaoMCP
from graphow.mcp.server import GraphowMCPServer
from tests.apoio_do_livro import gravar_legado
from tests.kernel.lotes_sob_o_projeto import aresta, kernel_com, no

TELA: str = "tela de Memoria"


def _kernel(*, modo: str | None = "autonomo", sessao_sob_o_setor: bool = False) -> WriteKernel:
    """Projeto com o modo dado, duas Sessoes (a e b) com uma Decision na a, e um Goal.

    A Sessao a pende do Projeto; com `sessao_sob_o_setor` ela entra como o banco antigo a guarda, sob um Setor.
    """
    propriedades = {"modo": modo} if modo else {}
    sessao_a = (no("sess-a", "Sessao"), no("dec-a", "Decision"), aresta("sess-a", "dec-a", "produz"))
    kernel = kernel_com(
        (
            no("proj", "Projeto", **propriedades),
            no("sess-b", "Sessao"),
            aresta("proj", "sess-b", "contem"),
            no("goal", "Goal", descricao="Validar o e-mail"),
            aresta("proj", "goal", "contem"),
            *(() if sessao_sob_o_setor else (*sessao_a, aresta("proj", "sess-a", "contem"))),
        )
    )
    if sessao_sob_o_setor:
        gravar_legado(kernel, (no("setor", "Setor"), aresta("proj", "setor", "contem"), *sessao_a, aresta("setor", "sess-a", "contem")))
    return kernel


def _servidor(kernel: WriteKernel) -> GraphowMCPServer:
    """O servidor do humano, que é o papel com que o servidor MCP roda."""
    return GraphowMCPServer(kernel, IdentidadeSessaoMCP.criar("david", "humano"))


def _registrar_na_sessao_a(servidor: GraphowMCPServer) -> str:
    """O id de um aprendizado que a sessão A registrou."""
    registro = servidor.executar_ferramenta(
        "registrar_aprendizado",
        {"afirmacao": "Valide na borda", "como_aplicar": "aplique", "id_sessao": "sess-a", "repositorio": ".", "origens": ["dec-a"]},
    )
    assert registro["sucesso"] is True, registro
    return str(registro["id_aprendizado"])


def _promover(servidor: GraphowMCPServer, id_aprendizado: str, **mudancas: str) -> dict[str, object]:
    """A sessão B promove ao Projeto, salvo o que a mudança trocar."""
    pedido = {"id_aprendizado": id_aprendizado, "id_sessao": "sess-b", "alvo": "projeto", **mudancas}
    return servidor.executar_ferramenta("promover_aprendizado", pedido)


def _destinos(kernel: WriteKernel, id_aprendizado: str) -> list[str]:
    """Os destinos de `vale_para` gravados para o aprendizado."""
    return [a.destino_id for a in kernel.obter_view().obter_arestas_saida(id_aprendizado, TipoAresta.VALE_PARA)]


@pytest.mark.parametrize("sessao_sob_o_setor", [True, False], ids=["sessao sob o Setor", "sessao no Projeto"])
def test_no_autonomo_a_sessao_b_promove_o_que_a_sessao_a_registrou_e_o_vale_para_vai_ao_projeto_nominal(sessao_sob_o_setor: bool) -> None:
    """T4o3.4: o `vale_para` vai ao Projeto de origem, com a sessão sob um Setor ou direto nele, e fica gravado quem e de que sessão."""
    kernel = _kernel(sessao_sob_o_setor=sessao_sob_o_setor)
    servidor = _servidor(kernel)
    id_aprendizado = _registrar_na_sessao_a(servidor)

    resposta = _promover(servidor, id_aprendizado)

    assert resposta["sucesso"] is True, resposta
    assert resposta["alcance"] == "proj"
    assert _destinos(kernel, id_aprendizado) == ["proj"]
    aprendizado = kernel.obter_view().obter_no(id_aprendizado)
    assert aprendizado.obter_propriedade("promovido_por") == "david"
    assert aprendizado.obter_propriedade("promovido_por_papel") == "humano"
    assert aprendizado.obter_propriedade("promovido_na_sessao") == "sess-b"
    assert aprendizado.obter_propriedade("alcance") is None


def test_a_sessao_a_nao_promove_o_que_ela_mesma_registrou_edge_case() -> None:
    """T4o3.4: no autônomo, a sessão que registrou é recusada, com o campo, e nada é gravado."""
    kernel = _kernel()
    servidor = _servidor(kernel)
    id_aprendizado = _registrar_na_sessao_a(servidor)

    resposta = _promover(servidor, id_aprendizado, id_sessao="sess-a")

    assert resposta["sucesso"] is False
    assert "id_sessao" in resposta["erro"] and "outra sessao" in resposta["erro"]
    assert _destinos(kernel, id_aprendizado) == []
    assert kernel.obter_view().obter_no(id_aprendizado).obter_propriedade("promovido_por") is None


@pytest.mark.parametrize("modo", ["supervisionado", None], ids=["declarado", "sem modo"])
def test_no_supervisionado_a_promocao_pela_ferramenta_e_recusada_com_a_tela_edge_case(modo: str | None) -> None:
    """T4o3.5: o modo declarado e o padrão sem modo recusam, dizendo que a promoção é na tela de Memória."""
    kernel = _kernel(modo=modo)
    servidor = _servidor(kernel)
    id_aprendizado = _registrar_na_sessao_a(servidor)

    resposta = _promover(servidor, id_aprendizado)

    assert resposta["sucesso"] is False
    assert TELA in resposta["erro"] and "supervisionado" in resposta["erro"]
    assert _destinos(kernel, id_aprendizado) == []


@pytest.mark.parametrize("modo", ["autonomo", "supervisionado"])
def test_o_alvo_global_e_recusado_nos_dois_modos_edge_case(modo: str) -> None:
    """T4o3.5: o global é da tela, em qualquer modo, e a marca global não é gravada."""
    kernel = _kernel(modo=modo)
    servidor = _servidor(kernel)
    id_aprendizado = _registrar_na_sessao_a(servidor)

    resposta = _promover(servidor, id_aprendizado, alvo="global")

    assert resposta["sucesso"] is False
    assert TELA in resposta["erro"] and "alvo" in resposta["erro"]
    assert kernel.obter_view().obter_no(id_aprendizado).obter_propriedade("alcance") is None
    assert _destinos(kernel, id_aprendizado) == []


def test_o_promovido_chega_por_heranca_a_vista_de_um_goal_do_mesmo_projeto_nominal() -> None:
    """T4o3.6: antes da promoção a vista do Goal não traz a lição; depois, traz."""
    kernel = _kernel()
    servidor = _servidor(kernel)
    id_aprendizado = _registrar_na_sessao_a(servidor)
    antes = str(servidor.executar_ferramenta("ler_vista", {"id_alvo": "goal"})["conteudo"])

    _promover(servidor, id_aprendizado)

    depois = str(servidor.executar_ferramenta("ler_vista", {"id_alvo": "goal"})["conteudo"])
    assert "Valide na borda" not in antes
    assert "Valide na borda" in depois and id_aprendizado in depois


def test_promover_de_novo_o_que_ja_vale_nao_muda_nada_edge_case() -> None:
    """Caso de borda: a segunda promoção não recria a aresta nem troca quem promoveu."""
    kernel = _kernel()
    servidor = _servidor(kernel)
    id_aprendizado = _registrar_na_sessao_a(servidor)
    _promover(servidor, id_aprendizado)

    segunda = _promover(servidor, id_aprendizado, id_sessao="sess-nova")

    assert segunda["sucesso"] is True, segunda
    assert _destinos(kernel, id_aprendizado) == ["proj"]
    assert kernel.obter_view().obter_no(id_aprendizado).obter_propriedade("promovido_na_sessao") == "sess-b"


def test_a_sessao_que_promove_pode_ainda_nao_ter_no_no_grafo_edge_case() -> None:
    """Caso de borda: a sessão nasce na primeira escrita; quem só promove não ganha um nó, e o id fica gravado."""
    kernel = _kernel()
    servidor = _servidor(kernel)
    id_aprendizado = _registrar_na_sessao_a(servidor)

    resposta = _promover(servidor, id_aprendizado, id_sessao="sess-que-nao-gravou")

    assert resposta["sucesso"] is True, resposta
    assert not kernel.obter_view().contem_no("sess-que-nao-gravou")
    assert kernel.obter_view().obter_no(id_aprendizado).obter_propriedade("promovido_na_sessao") == "sess-que-nao-gravou"


def test_sessao_de_outro_projeto_ou_que_nao_e_sessao_e_recusada_com_o_campo_edge_case() -> None:
    """Caso de borda: a sessão que promove, se existe, é uma Sessao do mesmo Projeto."""
    kernel = kernel_com(
        (
            no("proj", "Projeto", modo="autonomo"),
            no("sess-a", "Sessao"),
            aresta("proj", "sess-a", "contem"),
            no("dec-a", "Decision"),
            aresta("sess-a", "dec-a", "produz"),
            no("outro", "Projeto"),
            no("sess-c", "Sessao"),
            aresta("outro", "sess-c", "contem"),
        )
    )
    servidor = _servidor(kernel)
    id_aprendizado = _registrar_na_sessao_a(servidor)

    de_outro_projeto = _promover(servidor, id_aprendizado, id_sessao="sess-c")
    nao_e_sessao = _promover(servidor, id_aprendizado, id_sessao="dec-a")

    assert de_outro_projeto["sucesso"] is False and "id_sessao" in de_outro_projeto["erro"] and "outro" in de_outro_projeto["erro"]
    assert nao_e_sessao["sucesso"] is False and "id_sessao" in nao_e_sessao["erro"] and "dec-a" in nao_e_sessao["erro"]
    assert _destinos(kernel, id_aprendizado) == []


def test_id_que_nao_e_um_aprendizado_e_recusado_com_o_campo_edge_case() -> None:
    """Caso de borda: o id inexistente e o de outro tipo de nó nomeiam o campo."""
    servidor = _servidor(_kernel())

    inexistente = _promover(servidor, "apr-x")
    de_outro_tipo = _promover(servidor, "dec-a")

    for resposta, valor in ((inexistente, "apr-x"), (de_outro_tipo, "dec-a")):
        assert resposta["sucesso"] is False and "id_aprendizado" in resposta["erro"] and valor in resposta["erro"]


def test_o_modo_vem_da_conversao_da_governanca_antiga_edge_case() -> None:
    """Caso de borda: o Projeto sem `modo` com o preset arbitragem_maxima é autônomo, como no laço."""
    kernel = kernel_com(
        (
            no("proj", "Projeto", governanca={"preset": "arbitragem_maxima"}),
            no("sess-a", "Sessao"),
            aresta("proj", "sess-a", "contem"),
            no("dec-a", "Decision"),
            aresta("sess-a", "dec-a", "produz"),
        )
    )
    servidor = _servidor(kernel)
    id_aprendizado = _registrar_na_sessao_a(servidor)

    resposta = _promover(servidor, id_aprendizado)

    assert resposta["sucesso"] is True, resposta
    assert _destinos(kernel, id_aprendizado) == ["proj"]


def test_o_aprendizado_retirado_na_verificacao_e_recusado_com_a_verificacao_edge_case() -> None:
    """T5o1.3: a proposta que a conferencia retirou nao e promovida, nem no Projeto autonomo, e a mensagem cita a verificacao."""
    kernel = _kernel()
    servidor = _servidor(kernel)
    id_aprendizado = _registrar_na_sessao_a(servidor)
    gravar_legado(kernel, (ItemPatch(op=OperacaoPatch.ADD, path=f"/nos/{id_aprendizado}/propriedades/retirado_na_verificacao", value=3),))

    resposta = _promover(servidor, id_aprendizado)

    assert resposta["sucesso"] is False
    assert "retirado" in resposta["erro"] and "verificacao 3" in resposta["erro"]
    assert _destinos(kernel, id_aprendizado) == []
