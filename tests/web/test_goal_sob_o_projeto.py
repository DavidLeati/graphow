"""O Goal pendurado direto no Projeto aparece no canvas dele (T4f1.2)."""

from graphow.web.rest_canvas_controller import CanvasWebController
from tests.kernel.lotes_sob_o_projeto import kernel_com, lote_da_sessao_sob_o_projeto, lote_do_goal_sob_o_projeto


def test_canvas_do_projeto_traz_o_goal_e_o_que_pende_dele_nominal() -> None:
    """`/api/canvas?projeto_id=proj` mostra o Projeto, o Goal e o livro-razão sob o Goal."""
    controlador = CanvasWebController(kernel_com(lote_do_goal_sob_o_projeto()))

    canvas = controlador.obter_canvas(projeto_id="proj")

    assert {no.id for no in canvas.nos} == {"proj", "goal", "crit", "dec", "task"}


def test_canvas_do_projeto_traz_a_sessao_pendurada_nele_nominal() -> None:
    """A Sessao por `contem` do Projeto, e o que ela produz, também ficam no recorte do Projeto."""
    controlador = CanvasWebController(kernel_com(lote_da_sessao_sob_o_projeto()))

    canvas = controlador.obter_canvas(projeto_id="proj")

    assert {no.id for no in canvas.nos} == {"proj", "sess", "ev", "apr"}
