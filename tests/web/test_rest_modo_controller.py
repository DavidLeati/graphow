"""Testes do controlador do modo: a aba de configurações lê o modo de cada Projeto e o humano o grava."""

from http import HTTPStatus

from graphow.core.types import PapelAutor
from graphow.kernel.write_kernel import WriteKernel
from graphow.storage.in_memory_store import InMemoryEventStore
from graphow.web.dto import RequisicaoModo
from graphow.web.rest_modo_controller import ModoWebController
from tests.apoio_do_livro import aresta
from tests.web.legado_da_web import gravar, no_rotulado

ORQUESTRACAO_DO_GOAL: dict[str, object] = {"modo": "autonomo", "origem_do_modo": "--modo"}


def _montar() -> tuple[WriteKernel, ModoWebController]:
    """Dois Projetos; no primeiro, um Goal aberto conduzido e outro concluído; no segundo, um Goal sem laço."""
    kernel = WriteKernel(InMemoryEventStore())
    gravar(
        kernel,
        no_rotulado("proj-b", "Projeto", "Beta"),
        no_rotulado("proj-a", "Projeto", "Alfa"),
        no_rotulado("goal-aberto", "Goal", "Goal aberto", orquestracao=ORQUESTRACAO_DO_GOAL),
        aresta("proj-a", "goal-aberto", "contem"),
        no_rotulado("goal-feito", "Goal", "Goal feito", status="concluido"),
        aresta("proj-a", "goal-feito", "contem"),
        no_rotulado("goal-solto", "Goal", "Goal sem laco"),
        aresta("proj-b", "goal-solto", "contem"),
    )
    return kernel, ModoWebController(kernel)


def test_ler_traz_cada_projeto_com_o_modo_a_origem_e_os_goals_abertos_nominal() -> None:
    """T4j2.1: sem nada gravado vale `supervisionado` e `padrao`; o Goal concluído fica fora."""
    _, controlador = _montar()

    resposta = controlador.obter()

    projetos = {item["id_projeto"]: item for item in resposta.corpo["projetos"]}
    assert resposta.status == HTTPStatus.OK and resposta.corpo["sucesso"] is True
    assert [item["rotulo"] for item in resposta.corpo["projetos"]] == ["Alfa", "Beta"]
    alfa = projetos["proj-a"]
    assert (alfa["modo"], alfa["origem"], alfa["declarado"]) == ("supervisionado", "padrao", False)
    assert alfa["goals"] == [{"id": "goal-aberto", "rotulo": "Goal aberto", "modo": "autonomo", "origem_do_modo": "--modo"}]
    assert projetos["proj-b"]["goals"] == [{"id": "goal-solto", "rotulo": "Goal sem laco", "modo": None, "origem_do_modo": ""}]


def test_ler_mostra_o_modo_convertido_da_governanca_antiga_com_a_origem_nominal() -> None:
    """T4j2.1: o nó `governanca-global` em arbitragem vira `autonomo`, com a origem da conversão; o `modo` gravado vence."""
    kernel, controlador = _montar()
    gravar(kernel, no_rotulado("governanca-global", "Governanca", "Governanca global", preset="arbitragem_maxima"))

    antes = {item["id_projeto"]: item for item in controlador.obter().corpo["projetos"]}
    controlador.gravar("proj-b", RequisicaoModo(modo="supervisionado"))
    depois = {item["id_projeto"]: item for item in controlador.obter().corpo["projetos"]}

    assert antes["proj-a"]["modo"] == "autonomo"
    assert antes["proj-a"]["origem"] == "convertido de governanca-global: arbitragem_maxima"
    assert antes["proj-a"]["declarado"] is False
    beta = depois["proj-b"]
    assert (beta["modo"], beta["origem"], beta["declarado"]) == ("supervisionado", "modo do Projeto proj-b", True)


def test_gravar_autonomo_escreve_o_modo_do_projeto_como_humano_nominal() -> None:
    """T4j2.1: o PUT grava `Projeto.modo` pelo papel humano da identidade do servidor, e a leitura seguinte o devolve."""
    kernel, controlador = _montar()

    resposta = controlador.gravar("proj-a", RequisicaoModo(modo="autonomo"))

    evento = kernel.repositorio.ler_eventos("main")[-1]
    assert resposta.status == HTTPStatus.OK and resposta.corpo["sucesso"] is True
    assert kernel.obter_estado().nos["proj-a"].propriedades["modo"] == "autonomo"
    assert evento.papel == PapelAutor.HUMANO
    assert (resposta.corpo["modo"], resposta.corpo["declarado"]) == ("autonomo", True)


def test_gravar_o_mesmo_modo_ja_declarado_nao_escreve_evento_edge_case() -> None:
    """Caso de borda: repetir o que o Projeto já declara não custa evento no log."""
    kernel, controlador = _montar()
    controlador.gravar("proj-a", RequisicaoModo(modo="autonomo"))
    versao = kernel.obter_estado().versao_log

    repetida = controlador.gravar("proj-a", RequisicaoModo(modo="autonomo"))

    assert repetida.corpo["sucesso"] is True and repetida.corpo["mensagem"] == "Nada a gravar"
    assert kernel.obter_estado().versao_log == versao


def test_gravar_recusa_modo_invalido_ausente_e_projeto_inexistente_edge_case() -> None:
    """Caso de borda: modo fora dos dois e corpo sem modo dão 400, o que não é Projeto dá 404, e nada é gravado."""
    kernel, controlador = _montar()
    versao = kernel.obter_estado().versao_log

    invalido = controlador.gravar("proj-a", RequisicaoModo(modo="livre"))
    ausente = controlador.gravar("proj-a", RequisicaoModo())
    inexistente = controlador.gravar("proj-x", RequisicaoModo(modo="autonomo"))
    nao_projeto = controlador.gravar("goal-aberto", RequisicaoModo(modo="autonomo"))

    assert invalido.status == HTTPStatus.BAD_REQUEST and "livre" in invalido.corpo["problemas"][0]
    assert ausente.status == HTTPStatus.BAD_REQUEST and ausente.corpo["problemas"]
    assert inexistente.status == HTTPStatus.NOT_FOUND and nao_projeto.status == HTTPStatus.NOT_FOUND
    assert kernel.obter_estado().versao_log == versao


def test_ler_nao_lista_o_goal_cancelado_como_aberto_edge_case() -> None:
    """T4n3.1: o Goal cancelado, como o que perdeu o último critério, não sai na aba de modo."""
    kernel, controlador = _montar()
    gravar(
        kernel,
        no_rotulado("goal-cancelado", "Goal", "Goal cancelado", status="cancelado"),
        aresta("proj-a", "goal-cancelado", "contem"),
    )

    resposta = controlador.obter()

    projetos = {item["id_projeto"]: item for item in resposta.corpo["projetos"]}
    assert [goal["id"] for goal in projetos["proj-a"]["goals"]] == ["goal-aberto"]
