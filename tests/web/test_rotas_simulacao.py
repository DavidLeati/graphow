"""T4k3.3: a simulação da vista é "este nó, este orçamento", sem papel: o pedido com `papel` é recusado."""

from collections.abc import Iterator
from contextlib import contextmanager
import json
import socket
import time
from typing import Any
import urllib.error
import urllib.request

from graphow.kernel.write_kernel import WriteKernel
from graphow.storage.in_memory_store import InMemoryEventStore
from graphow.web.dto import RequisicaoNovoNo
from graphow.web.rest_canvas_controller import CanvasWebController
from graphow.web.server import EnderecoServidor, GraphowWebServer
from tests.web.cliente_http import cabecalhos_de_escrita

Resposta = tuple[int, dict[str, Any]]


@contextmanager
def _servidor_com_task() -> Iterator[tuple[str, WriteKernel]]:
    """Sobe o servidor sobre um kernel em memória com Projeto, Goal e Task."""
    kernel = WriteKernel(InMemoryEventStore())
    controlador = CanvasWebController(kernel)
    requisicoes = (
        RequisicaoNovoNo(tipo="Projeto", rotulo="Projeto", id_no="proj"),
        RequisicaoNovoNo(tipo="Goal", rotulo="Goal", id_no="goal", contido_em="proj"),
        RequisicaoNovoNo(tipo="Task", rotulo="Tarefa da vista", id_no="task", contido_em="goal"),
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
        yield f"http://127.0.0.1:{porta}", kernel
    finally:
        servidor.parar()


def _simular(base_url: str, corpo: dict[str, Any]) -> Resposta:
    """POST em `/api/simulation/view`, devolvendo status e corpo mesmo nas recusas."""
    url = f"{base_url}/api/simulation/view"
    requisicao = urllib.request.Request(
        url, data=json.dumps(corpo).encode("utf-8"), headers=cabecalhos_de_escrita(url), method="POST"
    )
    try:
        with urllib.request.urlopen(requisicao) as resposta:
            return resposta.status, json.loads(resposta.read().decode("utf-8"))
    except urllib.error.HTTPError as erro:
        return erro.code, json.loads(erro.read().decode("utf-8"))


def test_o_pedido_sem_papel_devolve_a_vista_do_humano_nominal() -> None:
    """Sem `papel` a rota materializa o nó com o orçamento pedido e não promete papel de agente."""
    with _servidor_com_task() as (base_url, _):
        status, corpo = _simular(base_url, {"id_alvo": "task", "orcamento_tokens": 800})

    assert status == 200 and corpo["sucesso"] is True, corpo
    assert corpo["orcamento_tokens"] == 800 and corpo["tokens_estimados"] > 0
    assert "Tarefa da vista" in corpo["conteudo_markdown"]
    assert "papel" not in corpo


def test_o_pedido_com_papel_e_recusado_sem_gravar_edge_case() -> None:
    """Caso de borda: `papel` (e `autor`) no corpo dão 400 com a razão, e o log não anda."""
    with _servidor_com_task() as (base_url, kernel):
        versao = kernel.obter_estado().versao_log
        com_papel, recusa = _simular(base_url, {"id_alvo": "task", "papel": "executor"})
        com_autor, _ = _simular(base_url, {"id_alvo": "task", "autor": "alguem"})

    assert (com_papel, com_autor) == (400, 400)
    assert "papel" in recusa["mensagem"]
    assert kernel.obter_estado().versao_log == versao
