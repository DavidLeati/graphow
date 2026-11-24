"""O Goal e a Sessao pendurados direto no Projeto entram no resumo e no rastreio dele (T4f1.2 e .5)."""

from graphow.kernel.rastreio_projeto import RastreadorProjetoAncestral
from tests.kernel.lotes_sob_o_projeto import aresta, kernel_com, lote_da_sessao_sob_o_projeto, lote_do_goal_sob_o_projeto, no, submeter


def test_rollup_do_projeto_conta_os_nos_do_goal_nominal() -> None:
    """T4f1.2: o resumo do Projeto conta o Goal e o que pende dele."""
    kernel = kernel_com(lote_do_goal_sob_o_projeto())

    resumo = kernel.obter_view().obter_resumo("proj")

    assert resumo is not None
    assert resumo.total_nos == 5
    assert resumo.tarefas_totais == 1 and resumo.tarefas_abertas == 1


def test_rollup_do_goal_resume_o_que_pende_dele_nominal() -> None:
    """O próprio Goal é contêiner: o resumo dele traz a Task aberta."""
    resumo = kernel_com(lote_do_goal_sob_o_projeto()).obter_view().obter_resumo("goal")

    assert resumo is not None and resumo.tarefas_abertas == 1 and resumo.total_nos == 4


def test_rastreio_de_projeto_sobe_da_task_ao_projeto_pelo_goal_nominal() -> None:
    """A Task pendurada no Goal, e o Goal no Projeto, rastreiam o Projeto sem regra nova."""
    estado = kernel_com(lote_do_goal_sob_o_projeto()).obter_estado()

    assert RastreadorProjetoAncestral().rastrear("task", estado) == "proj"
    assert RastreadorProjetoAncestral().rastrear_todos("crit", estado) == ("proj",)


def test_sessao_do_projeto_aparece_no_resumo_e_tem_o_fechamento_calculado_nominal() -> None:
    """T4f1.5: a Sessao por `contem` do Projeto conta no resumo dele, e o fechamento dela sai da subárvore."""
    kernel = kernel_com(lote_da_sessao_sob_o_projeto())
    decisao = (no("dec", "Decision", motivo="m"), aresta("sess", "dec", "produz"))
    assert submeter(kernel, decisao).sucesso
    view = kernel.obter_view()

    resumo_do_projeto = view.obter_resumo("proj")
    resumo_da_sessao = view.obter_resumo("sess")

    assert resumo_do_projeto is not None and resumo_do_projeto.total_nos == 5
    assert resumo_da_sessao is not None and resumo_da_sessao.total_nos == 4
    assert resumo_da_sessao.fechamento.decisoes_vigentes == ("dec",)
