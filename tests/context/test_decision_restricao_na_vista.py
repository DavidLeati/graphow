"""A seção de restrições da vista lê a Decision `tipo: restricao` ao lado da Constraint antiga (T4f1.3)."""

from graphow.context.politicas import PoliticaExecutor
from graphow.kernel.write_kernel import WriteKernel
from tests.kernel.lotes_sob_o_projeto import aresta, kernel_com, no


def _kernel_com_restricao() -> WriteKernel:
    """Projeto, Goal e Task da forma nova, com a Decision `tipo: restricao` contida pelo Goal."""
    return kernel_com((
        no("proj", "Projeto"), no("g", "Goal"), aresta("proj", "g", "contem"),
        no("task", "Task", status="pendente"), aresta("g", "task", "contem"),
        no("r1", "Decision", tipo="restricao", texto="nao usar rede nos testes"), aresta("g", "r1", "contem"),
        no("d1", "Decision", texto="validar na borda"), aresta("g", "d1", "contem"),
    ))


def test_task_do_goal_le_a_restricao_decidida_no_goal_nominal() -> None:
    """A Task pendurada no Goal por `contem` herda a restrição do Goal, e a decisão comum não entra na seção."""
    secao = PoliticaExecutor().extrair_recorte("task", _kernel_com_restricao().obter_view()).secoes[0]

    assert secao.titulo == "Restricoes Inviolaveis"
    assert secao.ids_incluidos == ("r1",)
    assert secao.linhas[0].startswith("- [r1] (restricao) r1")
