"""O nó Governanca, que guarda a política antiga, existe no grafo e fica fora do canvas, da busca e do estado histórico."""

from collections.abc import Iterator
from contextlib import contextmanager
import json
import socket
import time
from typing import Any
import urllib.request

from graphow.kernel.write_kernel import WriteKernel
from graphow.storage.in_memory_store import InMemoryEventStore
from graphow.web.server import EnderecoServidor, GraphowWebServer
from tests.web.legado_da_web import gravar, no_rotulado


def _obter_porta_livre() -> int:
    """Encontra uma porta TCP livre no localhost."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@contextmanager
def _servidor() -> Iterator[tuple[str, WriteKernel]]:
    """Sobe o servidor sobre um kernel com um Projeto e o nó `governanca-global` gravado como o banco antigo o guarda."""
    kernel = WriteKernel(InMemoryEventStore())
    gravar(
        kernel,
        no_rotulado("proj-http", "Projeto", "Projeto HTTP"),
        no_rotulado("governanca-global", "Governanca", "Governanca global", preset="arbitragem_maxima"),
    )
    porta = _obter_porta_livre()
    servidor = GraphowWebServer(kernel, EnderecoServidor(porta=porta))
    servidor.iniciar(bloqueante=False)
    time.sleep(0.05)
    try:
        yield f"http://127.0.0.1:{porta}", kernel
    finally:
        servidor.parar()


def _ler(url: str) -> dict[str, Any]:
    """O GET da rota como JSON."""
    with urllib.request.urlopen(url) as resposta:
        return dict(json.loads(resposta.read().decode("utf-8")))


def test_o_no_governanca_nao_aparece_no_canvas_na_busca_nem_no_replay_nominal() -> None:
    """O nó existe no grafo e não sai no canvas, na busca (nem quando o tipo é pedido) nem no estado histórico."""
    with _servidor() as (base_url, kernel):
        canvas = _ler(f"{base_url}/api/canvas")
        busca = _ler(f"{base_url}/api/busca?termo=governanca")
        so_governanca = _ler(f"{base_url}/api/busca?termo=governanca&tipos=Governanca")
        historico = _ler(f"{base_url}/api/timeline/state?versao={kernel.obter_estado().versao_log}")

    assert "governanca-global" in kernel.obter_estado().nos
    assert "Governanca" not in {no["tipo"] for no in canvas["nos"]}
    assert canvas["total_nos"] == 1
    assert busca["resultados"] == [] and busca["total"] == 0
    assert so_governanca["resultados"] == [] and so_governanca["total"] == 0
    assert "Governanca" not in {no["tipo"] for no in historico["nos"]}
