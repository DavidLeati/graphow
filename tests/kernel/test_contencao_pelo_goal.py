"""A forma nova da contenção passa pelos quatro portões, e a antiga segue aceita (T4f1.1, .4 e .5)."""

from graphow.core.falhas import ModoFalhaMAST
from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.kernel.schema_gate import SchemaGate
from tests.kernel.lotes_sob_o_projeto import (
    aresta,
    kernel_com,
    lote_da_sessao_sob_o_projeto,
    lote_do_goal_sob_o_projeto,
    no,
    submeter,
)


def test_goal_pende_do_projeto_e_o_livro_razao_pende_do_goal_nominal() -> None:
    """T4f1.1: Projeto, Goal por `contem` do Projeto, e Criterio, Decision e Task por `contem` do Goal."""
    kernel = montar_kernel_em_memoria()

    recibo = submeter(kernel, lote_do_goal_sob_o_projeto())

    assert recibo.sucesso, recibo.mensagem
    assert {"contem-proj-goal", "contem-goal-crit", "contem-goal-dec", "contem-goal-task"} <= set(kernel.obter_estado().arestas)


def test_artifact_evidence_e_question_tambem_pendem_do_goal_nominal() -> None:
    """Artifact, Evidence e Question aceitam `contem` vindo do Goal pelos quatro portões."""
    kernel = kernel_com(lote_do_goal_sob_o_projeto())
    outros = (
        no("art", "Artifact", commit="c0ffee0000000000000000000000000000000000"),
        aresta("goal", "art", "contem"),
        no("evid", "Evidence", fonte="chamado 1", trecho="x"),
        aresta("goal", "evid", "contem"),
        no("duvida", "Question", status="aberta"),
        aresta("goal", "duvida", "contem"),
    )

    recibo = submeter(kernel, outros)

    assert recibo.sucesso, recibo.mensagem


def test_achado_tambem_e_par_de_contem_do_goal_nominal() -> None:
    """O Achado só é gravado pelo orquestrador (livro do aceite), mas a tabela de pares o admite sob o Goal."""
    pares = SchemaGate.PARES_ARESTAS_PERMITIDOS[TipoAresta.CONTEM]

    assert (TipoNo.GOAL, TipoNo.ACHADO) in pares
    assert {(TipoNo.PROJETO, TipoNo.SETOR), (TipoNo.SETOR, TipoNo.SESSAO)} <= pares


def test_goal_sob_o_projeto_sem_o_contem_ainda_cai_na_hierarquia_edge_case() -> None:
    """Caso de borda: sem a `contem` do Projeto o Goal fica solto, e a recusa diz as duas formas de pendurá-lo."""
    kernel = montar_kernel_em_memoria()

    recibo = submeter(kernel, (no("proj", "Projeto"), no("goal", "Goal")))

    assert recibo.modo_de_falha == ModoFalhaMAST.NO_FORA_DA_HIERARQUIA.value
    assert "'contem' vinda de um Projeto" in recibo.mensagem and "'produz' vinda de uma Sessao" in recibo.mensagem


def test_task_solta_indica_o_contem_do_goal_edge_case() -> None:
    """Caso de borda: a Task sem pai sugere também a `contem` vinda de um Goal."""
    kernel = kernel_com(lote_do_goal_sob_o_projeto())

    recibo = submeter(kernel, (no("solta", "Task"),))

    assert recibo.modo_de_falha == ModoFalhaMAST.NO_FORA_DA_HIERARQUIA.value
    assert "'contem' vinda de um Goal" in recibo.mensagem


def test_a_forma_antiga_segue_aceita_edge_case() -> None:
    """T4f1.4, caso de borda: Projeto, Setor, Sessao e `produz` entram como antes."""
    kernel = montar_kernel_em_memoria()
    antigo = (
        no("proj", "Projeto"),
        no("setor", "Setor"),
        aresta("proj", "setor", "contem"),
        no("sess", "Sessao"),
        aresta("setor", "sess", "contem"),
        no("goal", "Goal"),
        aresta("sess", "goal", "produz"),
        no("task", "Task"),
        aresta("goal", "task", "decompoe"),
    )

    recibo = submeter(kernel, antigo)

    assert recibo.sucesso, recibo.mensagem


def test_sessao_pende_do_projeto_e_produz_evidence_e_aprendizado_nominal() -> None:
    """T4f1.5: a Sessao por `contem` do Projeto produz a Evidence e o Aprendizado que deriva dela."""
    kernel = montar_kernel_em_memoria()

    recibo = submeter(kernel, lote_da_sessao_sob_o_projeto())

    assert recibo.sucesso, recibo.mensagem
    assert {"contem-proj-sess", "produz-sess-ev", "produz-sess-apr", "deriva_de-apr-ev"} <= set(kernel.obter_estado().arestas)


def test_agente_nao_pendura_o_goal_no_projeto_edge_case() -> None:
    """Caso de borda: a `contem` segue sendo do humano; o par novo não abre a estrutura ao planejador."""
    kernel = kernel_com((no("proj", "Projeto"),))

    recibo = submeter(kernel, (no("goal", "Goal"), aresta("proj", "goal", "contem")), PapelAutor.PLANEJADOR)

    assert recibo.sucesso is False
