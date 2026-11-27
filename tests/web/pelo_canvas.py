"""Montagem, pelo canvas, do chão da forma nova: o Projeto e o Goal sob ele (T4h2).

O trabalho que o canvas escreve pende do Goal por `contem` (`T4-regras.md`).
Quem testa a leitura do grafo antigo usa `tests/web/legado_da_web.py`.
"""

from graphow.web.dto import RequisicaoNovoNo
from graphow.web.rest_canvas_controller import CanvasWebController


def pendurar_goal(canvas: CanvasWebController, id_goal: str = "goal", id_projeto: str = "proj") -> str:
    """Cria o Projeto e o Goal sob ele, exigindo que o portão aceite, e devolve o id do Goal."""
    requisicoes = (
        RequisicaoNovoNo(tipo="Projeto", rotulo="Projeto", id_no=id_projeto),
        RequisicaoNovoNo(tipo="Goal", rotulo="Goal", id_no=id_goal, contido_em=id_projeto),
    )
    for req in requisicoes:
        recibo = canvas.criar_no(req)
        assert recibo.sucesso is True, recibo.mensagem
    return id_goal
