"""Testes das rotas HTTP do modo, pelo servidor real: a leitura de todos os Projetos e a escrita de um."""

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
from graphow.web.server import EnderecoServidor, GraphowWebServer
from tests.web.cliente_http import cabecalhos_de_escrita
from tests.web.legado_da_web import gravar, no_rotulado

Resposta = tuple[int, dict[str, Any]]


def _obter_porta_livre() -> int:
    """Encontra uma porta TCP livre no localhost."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@contextmanager
def _servidor() -> Iterator[tuple[str, WriteKernel]]:
    """Sobe o servidor sobre um kernel em memória com um Projeto, e devolve a URL base e o kernel."""
    kernel = WriteKernel(InMemoryEventStore())
    gravar(kernel, no_rotulado("proj-http", "Projeto", "Projeto HTTP"))
    porta = _obter_porta_livre()
    servidor = GraphowWebServer(kernel, EnderecoServidor(porta=porta))
    servidor.iniciar(bloqueante=False)
    time.sleep(0.05)
    try:
        yield f"http://127.0.0.1:{porta}", kernel
    finally:
        servidor.parar()


def _chamar(metodo: str, url: str, corpo: dict[str, Any] | None = None, *, com_token: bool = True) -> Resposta:
    """Chama a rota com JSON, devolvendo status e corpo mesmo nas recusas."""
    cabecalhos = cabecalhos_de_escrita(url) if com_token else {"Content-Type": "application/json"}
    dados = json.dumps(corpo if corpo is not None else {}).encode("utf-8") if metodo != "GET" else None
    requisicao = urllib.request.Request(url, data=dados, headers=cabecalhos, method=metodo)
    try:
        with urllib.request.urlopen(requisicao) as resposta:
            return resposta.status, json.loads(resposta.read().decode("utf-8"))
    except urllib.error.HTTPError as erro:
        texto = erro.read().decode("utf-8")
        return erro.code, json.loads(texto) if texto.startswith("{") else {"texto": texto}


def test_get_devolve_para_cada_projeto_o_modo_e_a_origem_nominal() -> None:
    """T4j2.1: o GET lista o Projeto com `supervisionado` e a origem `padrao`."""
    with _servidor() as (base_url, _):
        status, corpo = _chamar("GET", f"{base_url}/api/modos")

    assert status == 200 and corpo["sucesso"] is True
    assert [(p["id_projeto"], p["modo"], p["origem"]) for p in corpo["projetos"]] == [("proj-http", "supervisionado", "padrao")]


def test_put_com_autonomo_grava_o_modo_do_projeto_como_humano_nominal() -> None:
    """T4j2.1: o PUT grava `Projeto.modo` como humano e o GET seguinte o devolve com a origem do Projeto."""
    with _servidor() as (base_url, kernel):
        status, recibo = _chamar("PUT", f"{base_url}/api/projetos/proj-http/modo", {"modo": "autonomo"})
        _, lido = _chamar("GET", f"{base_url}/api/modos")
        evento = kernel.repositorio.ler_eventos("main")[-1]

    assert status == 200 and recibo["sucesso"] is True, recibo
    assert kernel.obter_estado().nos["proj-http"].propriedades["modo"] == "autonomo"
    assert evento.papel.value == "humano"
    assert (lido["projetos"][0]["modo"], lido["projetos"][0]["origem"]) == ("autonomo", "modo do Projeto proj-http")


def test_put_recusa_corpo_ruim_identidade_declarada_e_falta_de_token_edge_case() -> None:
    """Caso de borda: modo inválido, campo desconhecido e papel no corpo dão 400; sem token a escrita não passa."""
    with _servidor() as (base_url, kernel):
        versao = kernel.obter_estado().versao_log
        url = f"{base_url}/api/projetos/proj-http/modo"
        invalido, _ = _chamar("PUT", url, {"modo": "livre"})
        desconhecido, campo = _chamar("PUT", url, {"modo": "autonomo", "x": 1})
        identidade, recusa = _chamar("PUT", url, {"modo": "autonomo", "papel": "arbitro"})
        sem_token, _ = _chamar("PUT", url, {"modo": "autonomo"}, com_token=False)
        inexistente, _ = _chamar("PUT", f"{base_url}/api/projetos/nao-existe/modo", {"modo": "autonomo"})

    assert (invalido, desconhecido, identidade) == (400, 400, 400)
    assert "x" in campo["problemas"][0] and "papel" in recusa["mensagem"]
    assert sem_token in (401, 403) and inexistente == 404
    assert kernel.obter_estado().versao_log == versao


def test_as_rotas_da_governanca_antiga_e_de_liberar_posse_respondem_404_edge_case() -> None:
    """T4j2.2: a governança, a auditoria do árbitro, a do Projeto e a posse saíram da web."""
    with _servidor() as (base_url, _):
        leituras = [
            _chamar("GET", f"{base_url}{caminho}")[0]
            for caminho in ("/api/governanca", "/api/governanca/auditoria", "/api/projetos/proj-http/governanca")
        ]
        escritas = [
            _chamar("PUT", f"{base_url}{caminho}", {"preset": "arbitragem_maxima"})[0]
            for caminho in ("/api/governanca/global", "/api/projetos/proj-http/governanca")
        ]
        posse, _ = _chamar("POST", f"{base_url}/api/tarefas/task-1/liberar-posse", {})

    assert leituras == [404, 404, 404] and escritas == [404, 404] and posse == 404
