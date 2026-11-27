"""Testes unitários para o transporte e o despacho JSON-RPC do servidor MCP stdio."""

import json
import re

from graphow.core.types import PapelAutor
from graphow.kernel.patch_models import DadosPropostaPatch, PropostaPatch
from graphow.kernel.planejamento_governanca import planejar_configuracao
from graphow.kernel.write_kernel import WriteKernel
from graphow.mcp.identidade_sessao import IdentidadeSessaoMCP
from graphow.mcp.server import GraphowMCPServer
from graphow.mcp.stdio_protocolo import (
    CODIGO_METODO_NAO_ENCONTRADO,
    CanalJsonRpcEmMemoria,
    DespachanteJsonRpc,
)
from graphow.mcp.stdio_server import executar_loop_stdio
from graphow.storage.in_memory_store import InMemoryEventStore
from tests.mcp.apoio_as_doze import AS_DOZE


def _montar_servidor(papel: str = "humano") -> GraphowMCPServer:
    """Cria um servidor MCP sobre um kernel em memória com o papel informado."""
    return _montar_servidor_com_kernel(papel)[0]


def _montar_servidor_com_kernel(papel: str = "humano") -> tuple[GraphowMCPServer, WriteKernel]:
    """O servidor e o kernel que ele escreve, para o teste gravar a política como o humano."""
    kernel = WriteKernel(InMemoryEventStore())
    return GraphowMCPServer(kernel, IdentidadeSessaoMCP.criar("agente", papel)), kernel


def _montar_despachante(papel: str = "humano") -> tuple[DespachanteJsonRpc, CanalJsonRpcEmMemoria]:
    """Cria um despachante ligado a um canal de memória inspecionável."""
    canal = CanalJsonRpcEmMemoria()
    return DespachanteJsonRpc(_montar_servidor(papel), canal), canal


def test_initialize_anuncia_papel_da_sessao_nominal() -> None:
    """O aperto de mão declara o papel fixado, para o cliente não supor outro."""
    despachante, canal = _montar_despachante("humano")
    despachante.despachar({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    resultado = canal.mensagens[0]["result"]
    assert resultado["serverInfo"]["papelDaSessao"] == "humano"
    assert resultado["protocolVersion"] == "2024-11-05"


def test_tools_list_devolve_as_ferramentas_nominal() -> None:
    """A listagem de ferramentas atravessa o protocolo sem alteração."""
    despachante, canal = _montar_despachante()
    despachante.despachar({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    nomes = {ferramenta["name"] for ferramenta in canal.mensagens[0]["result"]["tools"]}
    assert nomes == set(AS_DOZE)


def test_tools_call_encapsula_resultado_como_texto_nominal() -> None:
    """A resposta de uma ferramenta chega ao cliente como conteúdo textual JSON."""
    despachante, canal = _montar_despachante("humano")
    despachante.despachar(
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "buscar", "arguments": {"termo": "Projeto"}},
        }
    )
    conteudo = json.loads(canal.mensagens[0]["result"]["content"][0]["text"])
    assert conteudo["sucesso"] is True
    assert conteudo["total"] == 0


def test_metodo_desconhecido_retorna_erro_de_protocolo_edge_case() -> None:
    """Caso de borda: método fora do protocolo devolve o código JSON-RPC correto."""
    despachante, canal = _montar_despachante()
    despachante.despachar({"jsonrpc": "2.0", "id": 4, "method": "metodo/inventado"})
    erro = canal.mensagens[0]["error"]
    assert erro["code"] == CODIGO_METODO_NAO_ENCONTRADO
    assert "metodo/inventado" in erro["message"]


def test_notificacoes_nao_geram_resposta_edge_case() -> None:
    """Caso de borda: notificações e mensagens sem id não produzem resposta."""
    despachante, canal = _montar_despachante()
    despachante.despachar({"jsonrpc": "2.0", "method": "notifications/initialized"})
    despachante.despachar({"jsonrpc": "2.0", "method": "tools/list"})
    assert canal.mensagens == ()


def test_loop_ignora_linhas_vazias_e_registra_json_invalido_edge_case() -> None:
    """Caso de borda: linha em branco é ignorada e JSON quebrado vira falha registrada."""
    canal_de_entrada = CanalJsonRpcEmMemoria(
        linhas_de_entrada=("", "   ", "{isso nao e json}", '{"jsonrpc":"2.0","id":9,"method":"ping"}')
    )
    executar_loop_stdio(DespachanteJsonRpc(_montar_servidor(), canal_de_entrada), canal_de_entrada)
    assert len(canal_de_entrada.falhas) == 1
    assert "malformada" in canal_de_entrada.falhas[0]
    erro_de_parse, pong = canal_de_entrada.mensagens
    assert erro_de_parse["id"] is None
    assert erro_de_parse["error"]["code"] == -32700
    assert pong["id"] == 9


def test_requisicao_que_nao_e_objeto_e_registrada_edge_case() -> None:
    """Caso de borda: um array JSON válido não é uma requisição e é recusado."""
    canal_de_entrada = CanalJsonRpcEmMemoria(linhas_de_entrada=("[1, 2, 3]",))
    executar_loop_stdio(DespachanteJsonRpc(_montar_servidor(), canal_de_entrada), canal_de_entrada)
    assert canal_de_entrada.falhas == ("Requisicao JSON-RPC deve ser um objeto",)
    assert canal_de_entrada.mensagens[0]["error"]["code"] == -32600


def test_requisicao_sem_metodo_recebe_requisicao_invalida_edge_case() -> None:
    """Caso de borda: sem 'method', a resposta é -32600, não 'método não suportado'."""
    despachante, canal = _montar_despachante()
    despachante.despachar({"jsonrpc": "2.0", "id": 8})
    assert canal.mensagens[0]["error"]["code"] == -32600


def test_argumento_de_tipo_errado_nao_derruba_o_servidor_edge_case() -> None:
    """Caso de borda: argumento de tipo errado dava TypeError e matava o processo MCP inteiro."""
    chamada = {
        "jsonrpc": "2.0",
        "id": 5,
        "method": "tools/call",
        "params": {"name": "buscar", "arguments": {"termo": ["nao-texto"]}},
    }
    canal_de_entrada = CanalJsonRpcEmMemoria(
        linhas_de_entrada=(json.dumps(chamada), '{"jsonrpc":"2.0","id":6,"method":"ping"}')
    )
    executar_loop_stdio(DespachanteJsonRpc(_montar_servidor(), canal_de_entrada), canal_de_entrada)
    falha, pong = canal_de_entrada.mensagens
    assert falha["result"]["isError"] is True
    assert pong["id"] == 6


def test_ferramenta_bem_sucedida_nao_marca_erro_nominal() -> None:
    """A marca isError só vai quando a ferramenta falhou."""
    despachante, canal = _montar_despachante()
    despachante.despachar(
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "buscar", "arguments": {"termo": "x"}}}
    )
    assert canal.mensagens[0]["result"]["isError"] is False


def test_initialize_declara_o_protocolo_da_memoria_em_instructions_nominal() -> None:
    """Quem nunca leu a skill recebe o protocolo no aperto de mão, com o papel da conexão."""
    despachante, canal = _montar_despachante("humano")
    despachante.despachar({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    instrucoes = canal.mensagens[0]["result"]["instructions"]
    assert "`registrar_aprendizado`" in instrucoes
    assert "`ler_vista`" in instrucoes


def _gravar_politica_global(kernel: WriteKernel, preset: str) -> None:
    """O humano grava o preset global, como a tela de Governança faz."""
    plano = planejar_configuracao("global", {"escopo": "global", "preset": preset}, kernel.obter_estado("main"))
    dados = DadosPropostaPatch(autor="david", papel=PapelAutor.HUMANO, operacoes=plano, justificativa="governanca")
    assert kernel.submeter_patch(PropostaPatch.criar(dados)).sucesso


def test_initialize_diz_a_governanca_global_vigente_nominal() -> None:
    """O aperto de mão lê a política global do grafo: com o árbitro, não diz que promover é do humano."""
    servidor, kernel = _montar_servidor_com_kernel()
    canal = CanalJsonRpcEmMemoria()
    despachante = DespachanteJsonRpc(servidor, canal)
    _gravar_politica_global(kernel, "arbitragem_maxima")

    despachante.despachar({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    instrucoes = canal.mensagens[0]["result"]["instructions"]

    assert "Governanca arbitragem_maxima" in instrucoes
    assert "Promover aprendizado e encerrar a sessao sao gestos humanos" not in instrucoes
    assert "promocao global" in instrucoes


def test_initialize_sem_politica_configurada_mantem_o_texto_de_sempre_edge_case() -> None:
    """Caso de borda: sem o nó global vale a governança máxima e o texto de antes."""
    despachante, canal = _montar_despachante("humano")
    despachante.despachar({"jsonrpc": "2.0", "id": 1, "method": "initialize"})

    instrucoes = canal.mensagens[0]["result"]["instructions"]

    assert "Promover aprendizado e encerrar a sessao sao gestos humanos" in instrucoes


def test_toda_ferramenta_citada_nas_instrucoes_do_servidor_existe_edge_case() -> None:
    """T4g2.4: o nome entre crases nas `instructions` e uma das doze, e cada uma das doze esta na listagem."""
    despachante, canal = _montar_despachante("humano")
    despachante.despachar({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    despachante.despachar({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})

    instrucoes = canal.mensagens[0]["result"]["instructions"]
    listadas = {ferramenta["name"] for ferramenta in canal.mensagens[1]["result"]["tools"]}
    citadas = set(re.findall(r"`([^`]+)`", instrucoes)) - {"graphow"}

    assert citadas and citadas <= listadas == set(AS_DOZE), citadas - listadas
