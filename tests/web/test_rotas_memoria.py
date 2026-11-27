"""Testes das rotas HTTP da memória: registrar, promover e ler o painel pelo servidor real."""

import json
import socket
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from graphow.kernel.write_kernel import WriteKernel
from graphow.storage.in_memory_store import InMemoryEventStore
from graphow.web.server import EnderecoServidor, GraphowWebServer
from tests.web.cliente_http import cabecalhos_de_escrita
from tests.web.legado_da_web import andaime_antigo


def _obter_porta_livre() -> int:
    """Encontra uma porta TCP livre no localhost."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@contextmanager
def _servidor(kernel: WriteKernel | None = None) -> Iterator[str]:
    """Sobe o servidor sobre o kernel dado (ou um em memória) e devolve a URL base."""
    porta = _obter_porta_livre()
    servidor = GraphowWebServer(kernel or WriteKernel(InMemoryEventStore()), EnderecoServidor(porta=porta))
    servidor.iniciar(bloqueante=False)
    time.sleep(0.05)
    try:
        yield f"http://127.0.0.1:{porta}"
    finally:
        servidor.parar()


def _postar(url: str, corpo: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    """POST com JSON, devolvendo status e corpo mesmo nas recusas."""
    req = urllib.request.Request(url, data=json.dumps(corpo).encode("utf-8"), headers=cabecalhos_de_escrita(url))
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as erro:
        return erro.code, json.loads(erro.read().decode("utf-8"))


def _pendurar_decisao(base_url: str) -> None:
    """Projeto, Sessão sob ele e uma Decision produzida pela sessão."""
    nos = (
        {"tipo": "Projeto", "rotulo": "Projeto HTTP", "id_no": "p-http"},
        {"tipo": "Sessao", "rotulo": "Sessao HTTP", "id_no": "sess-http", "contido_em": "p-http"},
        {"tipo": "Decision", "rotulo": "Decisao HTTP", "id_no": "dec-http", "sessao_id": "sess-http"},
    )
    for corpo in nos:
        status, recibo = _postar(f"{base_url}/api/nodes", corpo)
        assert status == 201 and recibo["sucesso"] is True, recibo


def _pendurar_decisao_da_sessao_antiga(base_url: str) -> None:
    """A Decision produzida pela Sessao que o andaime antigo já gravou."""
    corpo = {"tipo": "Decision", "rotulo": "Decisao HTTP", "id_no": "dec-http", "sessao_id": "sess-http"}
    status, recibo = _postar(f"{base_url}/api/nodes", corpo)
    assert status == 201 and recibo["sucesso"] is True, recibo


def test_registrar_promover_e_ler_a_memoria_pelo_servidor_nominal() -> None:
    """O painel chega ao mesmo grafo por três rotas: registro, promoção e leitura."""
    with _servidor() as base_url:
        _pendurar_decisao(base_url)

        status, recibo = _postar(
            f"{base_url}/api/memoria/aprendizados",
            {"afirmacao": "Contencao no mesmo lote", "id_sessao": "sess-http", "origens": ["dec-http"], "id_aprendizado": "apr-http"},
        )
        assert status == 201 and recibo["sucesso"] is True, recibo

        status, recibo = _postar(f"{base_url}/api/memoria/promocoes", {"id_aprendizado": "apr-http", "global": True})
        assert status == 200 and recibo["sucesso"] is True, recibo

        with urllib.request.urlopen(f"{base_url}/api/memoria?ramo=main") as resp:
            assert resp.status == 200
            memoria = json.loads(resp.read().decode("utf-8"))

    assert memoria["sucesso"] is True
    assert [item["id"] for item in memoria["aprendizados"]] == ["apr-http"]
    assert memoria["aprendizados"][0]["alcances"] == ["global"]
    assert memoria["aprendizados"][0]["origens"][0]["id"] == "dec-http"
    assert [sessao["id"] for sessao in memoria["sessoes"]] == ["sess-http"]


def test_rotas_da_memoria_recusam_identidade_declarada_no_corpo_edge_case() -> None:
    """Caso de borda: a mesma recusa das outras escritas, para o painel não crer que `papel` surte efeito."""
    with _servidor() as base_url:
        _pendurar_decisao(base_url)

        status, recibo = _postar(
            f"{base_url}/api/memoria/aprendizados",
            {"afirmacao": "x", "id_sessao": "sess-http", "origens": ["dec-http"], "papel": "executor"},
        )
        assert status == 400
        assert recibo["sucesso"] is False

        status, _ = _postar(f"{base_url}/api/memoria/promocoes", {"id_aprendizado": "apr-x", "global": True, "autor": "alguem"})
        assert status == 400


def test_registro_sem_origem_volta_como_recusa_e_nao_como_erro_do_servidor_edge_case() -> None:
    """Caso de borda: o pedido incompleto volta com 400 e mensagem, não com traceback."""
    with _servidor() as base_url:
        _pendurar_decisao(base_url)

        status, recibo = _postar(f"{base_url}/api/memoria/aprendizados", {"afirmacao": "x", "id_sessao": "sess-http"})

    assert status == 400
    assert recibo["sucesso"] is False
    assert "origem" in recibo["mensagem"]


# --- T4o4: o Projeto e as sessões só com telemetria pela rota ----------------------------


def _obter(url: str) -> tuple[int, dict[str, Any]]:
    """GET com JSON, devolvendo status e corpo mesmo nas recusas."""
    try:
        with urllib.request.urlopen(url) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as erro:
        return erro.code, json.loads(erro.read().decode("utf-8"))


def _pendurar_dois_projetos(base_url: str) -> None:
    """Dois Projetos, cada um com uma sessão que produz uma Decision, e uma sessão vazia no primeiro."""
    nos = (
        {"tipo": "Projeto", "rotulo": "Projeto A", "id_no": "p-a"},
        {"tipo": "Projeto", "rotulo": "Projeto B", "id_no": "p-b"},
        {"tipo": "Sessao", "rotulo": "Sessao A", "id_no": "s-a", "contido_em": "p-a"},
        {"tipo": "Sessao", "rotulo": "Sessao vazia", "id_no": "s-vazia", "contido_em": "p-a"},
        {"tipo": "Sessao", "rotulo": "Sessao B", "id_no": "s-b", "contido_em": "p-b"},
        {"tipo": "Decision", "rotulo": "Decisao A", "id_no": "dec-a", "sessao_id": "s-a"},
        {"tipo": "Decision", "rotulo": "Decisao B", "id_no": "dec-b", "sessao_id": "s-b"},
    )
    for corpo in nos:
        status, recibo = _postar(f"{base_url}/api/nodes", corpo)
        assert status == 201 and recibo["sucesso"] is True, recibo
    registros = (("apr-a", "s-a", "dec-a"), ("apr-b", "s-b", "dec-b"))
    for id_apr, sessao, origem in registros:
        corpo = {"afirmacao": id_apr, "id_sessao": sessao, "origens": [origem], "id_aprendizado": id_apr}
        status, recibo = _postar(f"{base_url}/api/memoria/aprendizados", corpo)
        assert status == 201 and recibo["sucesso"] is True, recibo


def test_get_memoria_com_projeto_id_devolve_so_o_que_e_dele_nominal() -> None:
    """T4o4.1 pela rota: `projeto_id` filtra, e a resposta traz o Projeto e as pendências."""
    with _servidor() as base_url:
        _pendurar_dois_projetos(base_url)

        status, do_a = _obter(f"{base_url}/api/memoria?projeto_id=p-a")
        _, tudo = _obter(f"{base_url}/api/memoria")

    assert status == 200 and do_a["projeto_id"] == "p-a"
    assert [item["id"] for item in do_a["aprendizados"]] == ["apr-a"]
    assert [sessao["id"] for sessao in do_a["sessoes"]] == ["s-a"]
    assert do_a["pendencias"]["aprendizados_por_promover"] == ["apr-a"]
    assert {item["id"] for item in tudo["aprendizados"]} == {"apr-a", "apr-b"}


def test_get_memoria_so_traz_a_sessao_vazia_quando_pedida_nominal() -> None:
    """T4o4.3 pela rota: `sessoes=todas` é o parâmetro que pede as sessões só com telemetria."""
    with _servidor() as base_url:
        _pendurar_dois_projetos(base_url)

        _, padrao = _obter(f"{base_url}/api/memoria?projeto_id=p-a")
        _, pedida = _obter(f"{base_url}/api/memoria?projeto_id=p-a&sessoes=todas")

    assert [sessao["id"] for sessao in padrao["sessoes"]] == ["s-a"]
    assert padrao["sessoes_so_com_telemetria"] == 1
    assert {sessao["id"] for sessao in pedida["sessoes"]} == {"s-a", "s-vazia"}


def test_get_memoria_de_projeto_que_nao_existe_volta_400_edge_case() -> None:
    """Caso de borda: o Projeto desconhecido é recusa com mensagem, não a memória inteira."""
    with _servidor() as base_url:
        _pendurar_dois_projetos(base_url)

        status, corpo = _obter(f"{base_url}/api/memoria?projeto_id=p-fantasma")

    assert status == 400 and corpo["sucesso"] is False
    assert "p-fantasma" in corpo["mensagem"]


def test_promover_a_um_setor_pela_rota_diz_o_projeto_a_usar_edge_case() -> None:
    """T4o4.5 pela rota: o Setor é recusado com o id do Projeto, e o Projeto e o global são aceitos."""
    kernel = WriteKernel(InMemoryEventStore())
    andaime_antigo(kernel, projeto="p-http", setor="s-http", sessao="sess-http")  # o Setor só existe como legado
    with _servidor(kernel) as base_url:
        _pendurar_decisao_da_sessao_antiga(base_url)
        corpo = {"afirmacao": "x", "id_sessao": "sess-http", "origens": ["dec-http"], "id_aprendizado": "apr-http"}
        assert _postar(f"{base_url}/api/memoria/aprendizados", corpo)[0] == 201

        no_setor, recusa = _postar(f"{base_url}/api/memoria/promocoes", {"id_aprendizado": "apr-http", "id_alvo": "s-http"})
        no_projeto, _ = _postar(f"{base_url}/api/memoria/promocoes", {"id_aprendizado": "apr-http", "id_alvo": "p-http"})
        global_, _ = _postar(f"{base_url}/api/memoria/promocoes", {"id_aprendizado": "apr-http", "global": True})

    assert no_setor == 400 and "'p-http'" in recusa["mensagem"]
    assert no_projeto == 200 and global_ == 200
