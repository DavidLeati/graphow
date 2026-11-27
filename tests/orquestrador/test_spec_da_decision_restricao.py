"""A Decision `tipo: restricao` entra na seção de restrições da spec, ao lado da Constraint antiga (T4f1.3)."""

from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.kernel.patch_models import ItemPatch
from graphow.orquestrador.spec_do_goal import montar_spec_do_goal
from tests.apoio_do_livro import gravar_legado
from tests.kernel.lotes_sob_o_projeto import aresta, kernel_com, no, submeter


def _goal_antigo_com_constraint() -> tuple[ItemPatch, ...]:
    """Projeto, Setor, Sessao e um Goal da forma antiga, com a Constraint que o escopa."""
    return (
        no("proj", "Projeto"), no("setor", "Setor"), aresta("proj", "setor", "contem"),
        no("sess", "Sessao"), aresta("setor", "sess", "contem"),
        no("g", "Goal", descricao="x"), aresta("sess", "g", "produz"),
        no("regra", "Constraint"), aresta("sess", "regra", "produz"), aresta("regra", "g", "escopa"),
    )


def _goal_novo(*decisoes: tuple[str, dict[str, str]]) -> tuple[ItemPatch, ...]:
    """Projeto e Goal da forma nova, com cada Decision pendurada no Goal por `contem` e ligada a ele por `orienta`."""
    operacoes = [no("proj", "Projeto"), no("g", "Goal", descricao="x"), aresta("proj", "g", "contem")]
    for id_no, propriedades in decisoes:
        operacoes += [no(id_no, "Decision", **propriedades), aresta("g", id_no, "contem"), aresta(id_no, "g", "orienta")]
    return tuple(operacoes)


def test_decision_restricao_vai_para_a_secao_de_restricoes_nominal() -> None:
    """T4f1.3: o texto da Decision `tipo: restricao` sai em Restricoes, e ela não ganha código de decisão."""
    kernel = kernel_com(_goal_novo(("r1", {"tipo": "restricao", "texto": "nao usar rede nos testes"}),
                                   ("d1", {"tipo": "decisao", "texto": "validar na borda", "codigo": "D1"})))

    spec = montar_spec_do_goal(kernel.obter_view(), "g")

    restricoes = spec.texto.split("## Restricoes\n")[1].split("\n\n")[0]
    assert restricoes == "- nao usar rede nos testes"
    assert "- D1 (d1): validar na borda" in spec.texto
    assert spec.fixados.decisoes == ("D1",) and "r1" not in spec.nos_fixados.values()


def test_decision_sem_tipo_e_decisao_edge_case() -> None:
    """Caso de borda: a Decision sem `tipo` segue como decisão, numerada, e não aparece nas restrições."""
    kernel = kernel_com(_goal_novo(("d1", {"texto": "validar na borda"})))

    spec = montar_spec_do_goal(kernel.obter_view(), "g")

    assert "## Restricoes" not in spec.texto
    assert spec.fixados.decisoes == ("D1",)


def test_decision_restricao_substituida_deixa_de_valer_edge_case() -> None:
    """Caso de borda: a restrição que outra Decision substitui sai da seção."""
    kernel = kernel_com(_goal_novo(("r1", {"tipo": "restricao", "texto": "velha"}), ("r2", {"tipo": "restricao", "texto": "nova"})))
    assert submeter(kernel, (aresta("r2", "r1", "substitui"),)).sucesso

    spec = montar_spec_do_goal(kernel.obter_view(), "g")

    assert "- nova" in spec.texto and "velha" not in spec.texto


def test_decision_restricao_pendurada_so_por_contem_tambem_vale_edge_case() -> None:
    """Caso de borda: sem `orienta`, a Decision contida pelo Goal ainda é lida como restrição dele."""
    kernel = kernel_com((no("proj", "Projeto"), no("g", "Goal"), aresta("proj", "g", "contem"),
                         no("r1", "Decision", tipo="restricao", texto="so por contem"), aresta("g", "r1", "contem")))

    assert "- so por contem" in montar_spec_do_goal(kernel.obter_view(), "g").texto


def test_goal_antigo_com_constraint_sai_como_antes_edge_case() -> None:
    """Caso de borda: o Goal da forma antiga, com Constraint, segue com a restrição pelo rótulo."""
    kernel = montar_kernel_em_memoria()
    gravar_legado(kernel, _goal_antigo_com_constraint())

    spec = montar_spec_do_goal(kernel.obter_view(), "g")

    assert "## Restricoes\n- regra" in spec.texto
