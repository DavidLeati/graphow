"""T4k2.4 (servidor): a navegacao desce Projeto, Goal e sessao, e abrir um Goal mostra o livro-razao dele."""

import json
import socket
import time
import urllib.request

from graphow.kernel.write_kernel import WriteKernel

from graphow.web.colapso_visual import OpcoesDeRecorteVisual
from graphow.web.rest_canvas_controller import CanvasWebController
from graphow.web.server import EnderecoServidor, GraphowWebServer
from tests.apoio_do_livro import kernel_com, lote_da_memoria, lote_da_sessao, lote_do_goal, lote_do_projeto, lote_sob_o_goal


def _kernel_com_dois_goals_e_uma_sessao() -> WriteKernel:
    """O Projeto com dois Goals (cada um com um Criterio e uma Task) e uma Sessao com a Evidence que produziu."""
    kernel = kernel_com((
        *lote_do_projeto("proj"),
        *lote_do_goal("goal-a", projeto="proj"), *lote_sob_o_goal("crit-a", "Criterio", goal="goal-a", codigo="C1", texto="a", verificacao="teste"),
        *lote_sob_o_goal("task-a", "Task", goal="goal-a", status="pendente"),
        *lote_do_goal("goal-b", projeto="proj"), *lote_sob_o_goal("task-b", "Task", goal="goal-b", status="pendente"),
        *lote_da_sessao("sess", projeto="proj"),
        *lote_da_memoria("ev", "Evidence", fonte="chamado 1", trecho="o campo aceita lixo"),
    ))
    return kernel


def test_abrir_um_goal_mostra_so_o_livro_razao_dele_nominal() -> None:
    """`goal_id` deixa o Goal e o que pende dele; o outro Goal, a Sessao e o Projeto ficam fora."""
    canvas = CanvasWebController(_kernel_com_dois_goals_e_uma_sessao()).obter_canvas(goal_id="goal-a")

    assert {no.id for no in canvas.nos} == {"goal-a", "crit-a", "task-a"}


def test_o_nivel_sessao_da_navegacao_traz_o_projeto_os_goals_e_as_sessoes_nominal() -> None:
    """A camada de navegacao tem Projeto, Goal e Sessao, sem o livro-razao de dentro."""
    canvas = CanvasWebController(_kernel_com_dois_goals_e_uma_sessao()).obter_canvas(opcoes=OpcoesDeRecorteVisual(colapsar_em="sessao"))

    assert {no.id for no in canvas.nos} == {"proj", "goal-a", "goal-b", "sess"}


def test_servidor_http_le_o_goal_da_query_nominal() -> None:
    """`/api/canvas?goal=...` chega ao controlador."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        porta = int(s.getsockname()[1])
    servidor = GraphowWebServer(_kernel_com_dois_goals_e_uma_sessao(), EnderecoServidor(porta=porta))
    servidor.iniciar(bloqueante=False)
    time.sleep(0.05)
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/canvas?goal=goal-b") as resp:
            canvas = json.loads(resp.read().decode("utf-8"))
    finally:
        servidor.parar()

    assert {no["id"] for no in canvas["nos"]} == {"goal-b", "task-b"}


def test_cada_no_do_livro_razao_diz_o_goal_que_o_guarda_nominal() -> None:
    """A arvore acha o caminho ate o no pelo `goal_id`: o Criterio e a Task de cada Goal, e o Goal e a Sessao sem ele."""
    canvas = CanvasWebController(_kernel_com_dois_goals_e_uma_sessao()).obter_canvas()

    assert {no.id: no.goal_id for no in canvas.nos} == {
        "proj": None, "goal-a": None, "crit-a": "goal-a", "task-a": "goal-a",
        "goal-b": None, "task-b": "goal-b", "sess": None, "ev": None,
    }
