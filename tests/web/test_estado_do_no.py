"""T4k2.2 e T4k2.3: o DTO do canvas diz o estado de cada tipo do livro-razao, campo a campo."""

from graphow.core.types import PapelAutor
from graphow.web.rest_canvas_controller import CanvasWebController
from tests.apoio_do_livro import (
    aceitar, aresta, kernel_com_goal, kernel_com_goal_conduzido, lote_sob_o_goal,
)

COMMIT: str = "a" * 40


def _canvas_do_goal_conduzido() -> dict[str, dict[str, str]]:
    """O Goal com os sete tipos do livro-razao, cada um com o campo de estado que o tipo guarda; devolve o `estado` por id."""
    kernel = kernel_com_goal_conduzido(status="em_andamento")
    aceitar(kernel, (
        *lote_sob_o_goal("crit", "Criterio", codigo="C1", texto="grava", verificacao="teste", estado="parcial"),
        *lote_sob_o_goal("dec", "Decision", motivo="o valor errado e pior que nenhum"),
        *lote_sob_o_goal("task", "Task", status="concluido", commit=COMMIT),
        *lote_sob_o_goal("art", "Artifact", commit=COMMIT, arquivos=["a.py"]),
        *lote_sob_o_goal("ev", "Evidence", acao="revisao_de_risco", veredito="rejeitado", commit=COMMIT, arvore=COMMIT, arquivos=["a.py"]),
        aresta("ev", "task", "deriva_de"),
        *lote_sob_o_goal("ach", "Achado", gravidade="bloqueante", estado="aberto"),
        *lote_sob_o_goal("quest", "Question", status="aberta"),
        aresta("ach", "ev", "deriva_de"),
    ), PapelAutor.ORQUESTRADOR)
    return {no_visual.id: dict(no_visual.estado) for no_visual in CanvasWebController(kernel).obter_canvas().nos}


def test_cada_tipo_do_livro_razao_traz_o_seu_estado_no_dto_nominal() -> None:
    """O Goal e os sete tipos sob ele: o `estado` do DTO tem os campos do tipo, com o valor do no."""
    estado = _canvas_do_goal_conduzido()

    assert estado["goal"] == {"status": "em_andamento"}
    assert estado["crit"] == {"estado": "parcial"}
    assert estado["dec"] == {}
    assert estado["task"] == {"status": "concluido", "commit": COMMIT}
    assert estado["art"] == {"commit": COMMIT}
    assert estado["ev"] == {"veredito": "rejeitado", "conferencia": estado["ev"]["conferencia"]}
    assert estado["ach"] == {"gravidade": "bloqueante", "estado": "aberto"}
    assert estado["quest"] == {"status": "aberta"}


def test_a_evidence_leva_a_marca_da_conferencia_nominal() -> None:
    """Sem repositorio a mao a Evidence diz que nao foi conferida, e o DTO leva essa marca."""
    assert _canvas_do_goal_conduzido()["ev"]["conferencia"].startswith("nao conferida")


def test_criterio_sem_estado_gravado_e_pendente_edge_case() -> None:
    """Caso de borda: o Criterio que o gerente gravou ainda nao tem `estado`, e a tela o mostra pendente."""
    kernel = kernel_com_goal()
    aceitar(kernel, lote_sob_o_goal("crit", "Criterio", codigo="C1", texto="grava", verificacao="teste"))

    estado = {n.id: dict(n.estado) for n in CanvasWebController(kernel).obter_canvas().nos}

    assert estado["crit"] == {"estado": "pendente"}


def test_valor_vazio_nao_vira_estado_edge_case() -> None:
    """Caso de borda: campo gravado vazio fica de fora, em vez de aparecer como etiqueta em branco."""
    kernel = kernel_com_goal()
    aceitar(kernel, lote_sob_o_goal("task", "Task", status="pendente", commit=""))

    no_visual = next(n for n in CanvasWebController(kernel).obter_canvas().nos if n.id == "task")

    assert no_visual.estado == {"status": "pendente"}
