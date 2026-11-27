"""T4k3.2: o nó que `/api/canvas` entrega não traz mais `lock_ativo`, nem outro campo de posse."""

from collections.abc import Iterator
from contextlib import contextmanager
import json
import socket
import time
import urllib.request

from graphow.kernel.write_kernel import WriteKernel
from graphow.storage.in_memory_store import InMemoryEventStore
from graphow.web.dto import RequisicaoNovoNo
from graphow.web.rest_canvas_controller import CanvasWebController
from graphow.web.server import EnderecoServidor, GraphowWebServer


@contextmanager
def _servidor_com_task() -> Iterator[str]:
    """Sobe o servidor sobre um kernel em memória com Projeto, Goal e Task, e devolve a URL base."""
    kernel = WriteKernel(InMemoryEventStore())
    controlador = CanvasWebController(kernel)
    requisicoes = (
        RequisicaoNovoNo(tipo="Projeto", rotulo="Projeto", id_no="proj"),
        RequisicaoNovoNo(tipo="Goal", rotulo="Goal", id_no="goal", contido_em="proj"),
        RequisicaoNovoNo(tipo="Task", rotulo="Tarefa", id_no="task", contido_em="goal"),
    )
    for requisicao in requisicoes:
        assert controlador.criar_no(requisicao).sucesso is True
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as soquete:
        soquete.bind(("127.0.0.1", 0))
        porta = int(soquete.getsockname()[1])
    servidor = GraphowWebServer(kernel, EnderecoServidor(porta=porta))
    servidor.iniciar(bloqueante=False)
    time.sleep(0.05)
    try:
        yield f"http://127.0.0.1:{porta}"
    finally:
        servidor.parar()


def test_o_no_do_canvas_nao_traz_lock_ativo_nem_campo_de_posse() -> None:
    """Nenhum nó de `/api/canvas` tem chave de posse; a Task continua lá, com o status gravado."""
    with _servidor_com_task() as base_url:
        with urllib.request.urlopen(f"{base_url}/api/canvas") as resposta:
            canvas = json.loads(resposta.read().decode("utf-8"))

    nos = {no["id"]: no for no in canvas["nos"]}
    assert "task" in nos
    chaves = {chave for no in nos.values() for chave in no}
    assert "lock_ativo" not in chaves
    assert not {chave for chave in chaves if "lock" in chave or "posse" in chave}
