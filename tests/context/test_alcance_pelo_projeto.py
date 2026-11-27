"""O aprendizado promovido a um Setor chega, por herança, ao que pende do Projeto que contém o Setor (T4o1.1 e T4o1.2)."""

from graphow.context.aprendizados_aplicaveis import PedidoDeMemoria, montar_secao_de_aprendizados
from graphow.context.materializer import MaterializadorContexto, RequisicaoVista
from graphow.core.types import PapelAutor
from graphow.projection.graph_view import GrafoView
from tests.context.cenario_de_alcance import APRENDIZADO, PROJETO_A, kernel_do_aprendizado_promovido_ao_setor
from tests.apoio_do_livro import gravar_legado
from tests.kernel.lotes_sob_o_projeto import aresta, no

ORCAMENTO: int = 2000


def _secao(id_alvo: str) -> tuple[tuple[str, ...], str]:
    """Os ids que a seção traz para o alvo e o título dela."""
    view: GrafoView = kernel_do_aprendizado_promovido_ao_setor().obter_view()
    alvo = view.obter_no(id_alvo)
    assert alvo is not None
    secao = montar_secao_de_aprendizados(PedidoDeMemoria(alvo=alvo, view=view))
    return secao.ids_incluidos, secao.titulo


def _vista(id_alvo: str) -> str:
    """A vista do planejador sobre o alvo, como o agente a lê."""
    kernel = kernel_do_aprendizado_promovido_ao_setor()
    requisicao = RequisicaoVista(id_alvo=id_alvo, papel=PapelAutor.PLANEJADOR, orcamento_tokens=ORCAMENTO)
    return MaterializadorContexto().materializar(requisicao, kernel.obter_view()).conteudo_formatado


def test_aprendizado_do_setor_chega_ao_goal_pendurado_no_projeto_nominal() -> None:
    """T4o1.1: o Goal não tem Setor entre ele e o Projeto, e herda o que foi promovido ao Setor do Projeto."""
    ids, titulo = _secao("goal-a")

    assert ids == (APRENDIZADO,)
    assert f"herdados de {PROJETO_A}" in titulo
    assert APRENDIZADO in _vista("goal-a")


def test_aprendizado_do_setor_chega_a_task_do_goal_nominal() -> None:
    """T4o1.1: a Task do Goal sobe por `contem` até o Projeto e herda o mesmo aprendizado."""
    ids, _ = _secao("task-a")

    assert ids == (APRENDIZADO,)


def test_aprendizado_do_setor_chega_ao_projeto_que_o_contem_nominal() -> None:
    """T4o1.1: a vista do próprio Projeto traz o que foi promovido a um Setor dele."""
    ids, _ = _secao(PROJETO_A)

    assert ids == (APRENDIZADO,)


def test_aprendizado_do_setor_chega_a_outro_setor_do_mesmo_projeto_edge_case() -> None:
    """Caso de borda: valer para o Projeto é valer para todos os Setores dele, não só para o Setor gravado."""
    kernel = kernel_do_aprendizado_promovido_ao_setor()

    gravar_legado(kernel, (no("setor-b", "Setor"), aresta(PROJETO_A, "setor-b", "contem")))
    view = kernel.obter_view()
    alvo = view.obter_no("setor-b")
    assert alvo is not None

    secao = montar_secao_de_aprendizados(PedidoDeMemoria(alvo=alvo, view=view))

    assert secao.ids_incluidos == (APRENDIZADO,)


def test_aprendizado_do_setor_nao_chega_ao_goal_de_outro_projeto_edge_case() -> None:
    """T4o1.2: o Goal do outro Projeto não herda, nem pela seção nem pela vista."""
    ids, titulo = _secao("goal-b")

    assert ids == ()
    assert "herdados" not in titulo
    assert APRENDIZADO not in _vista("goal-b")
