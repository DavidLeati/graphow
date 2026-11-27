"""T4k2.1 e T4k2.7: o canvas sem parametro traz o livro-razao e as Sessoes sob o Projeto; o legado so com `legado=1`."""

from graphow.kernel.write_kernel import WriteKernel
from graphow.web.rest_canvas_controller import CanvasWebController
from tests.apoio_do_livro import kernel_com, lote_da_memoria, lote_da_sessao, lote_do_projeto, lote_sob_o_goal, lote_do_goal
from tests.web.legado_da_web import andaime_antigo, gravar, no_rotulado, task_da_sessao
from tests.apoio_do_livro import aresta

NOVOS: frozenset[str] = frozenset({"proj", "goal", "crit", "sess", "ev", "apr"})
ANTIGOS: frozenset[str] = frozenset({"setor-a", "sess-a", "t-a", "run-a", "note-a", "constr-a"})


def _kernel_misto() -> WriteKernel:
    """O Projeto com um Goal e uma Sessao da forma nova, e, sob um Setor dele, a Sessao antiga com o que ela produziu."""
    kernel = kernel_com((
        *lote_do_projeto("proj"),
        *lote_do_goal("goal", projeto="proj"),
        *lote_sob_o_goal("crit", "Criterio", codigo="C1", texto="grava", verificacao="teste"),
        *lote_da_sessao("sess", projeto="proj"),
        *lote_da_memoria("ev", "Evidence", fonte="chamado 1", trecho="o campo aceita lixo"),
        *lote_da_memoria("apr", "Aprendizado", afirmacao="validar na borda", como_aplicar="valide antes"),
        aresta("apr", "ev", "deriva_de"),
    ))
    andaime_antigo(kernel, "-a", projeto="proj", projeto_ja_existe=True, setor="setor-a", sessao="sess-a")
    task_da_sessao(kernel, "sess-a", "t-a", "Tarefa antiga")
    gravar(
        kernel,
        no_rotulado("run-a", "Run"), aresta("sess-a", "run-a", "produz"),
        no_rotulado("note-a", "Note"), aresta("sess-a", "note-a", "produz"),
        no_rotulado("constr-a", "Constraint"), aresta("setor-a", "constr-a", "contem"),
    )
    return kernel


def test_sem_parametro_o_canvas_deixa_de_fora_o_legado_e_conta_o_que_ficou_nominal() -> None:
    """Run, Setor, Note, Constraint e o que pende do Setor ficam fora, e o `recorte` diz quantos."""
    canvas = CanvasWebController(_kernel_misto()).obter_canvas()

    assert {no.id for no in canvas.nos} == NOVOS
    assert canvas.recorte["legado"] == {
        "incluido": False, "por_tipo": 4, "sob_setor": 2, "total_oculto": 6, "total_do_livro": 6, "total_legado": 6,
    }


def test_a_sessao_sob_o_projeto_vem_com_o_que_produziu_nominal() -> None:
    """T4k2.7: a Sessao nova traz o Aprendizado dela, com a aresta `produz`."""
    canvas = CanvasWebController(_kernel_misto()).obter_canvas()

    assert ("sess", "apr", "produz") in {(a.origem_id, a.destino_id, a.tipo) for a in canvas.arestas}


def test_com_legado_o_canvas_devolve_tudo_como_antes_nominal() -> None:
    """`legado=True` traz o novo e o antigo, e o recorte nao conta nada de fora."""
    canvas = CanvasWebController(_kernel_misto()).obter_canvas(legado=True)

    assert {no.id for no in canvas.nos} == NOVOS | ANTIGOS
    assert canvas.recorte["legado"] == {
        "incluido": True, "por_tipo": 0, "sob_setor": 0, "total_oculto": 0, "total_do_livro": 6, "total_legado": 6,
    }


def test_abrir_um_setor_pede_o_legado_sem_precisar_dizer_edge_case() -> None:
    """O Setor e o que ele contem sao legado: pedir `setor_id` ja os traz."""
    canvas = CanvasWebController(_kernel_misto()).obter_canvas(setor_id="setor-a")

    assert {no.id for no in canvas.nos} == {"setor-a", "sess-a", "t-a", "run-a", "note-a", "constr-a"}
