"""Servidor HTTP integrado e despachante de rotas REST, SSE e Assets da interface do Graphow."""

from collections.abc import Callable, Mapping
from contextlib import suppress
from dataclasses import dataclass
from http import HTTPStatus
from http.server import ThreadingHTTPServer
import sys
import threading
from typing import Any
import urllib.parse

from graphow.kernel.write_kernel import WriteKernel
from graphow.web.conversao_requisicoes import (
    converter_busca, converter_criar_fork, converter_edicao_no, converter_exclusao_lote, converter_exclusao_projeto,
    converter_nova_aresta, converter_novo_no, converter_opcoes_de_recorte, converter_salvar_layout, converter_simular_vista, serializar_canvas,
)
from graphow.web.identidade_web import IdentidadeSessaoWeb, detectar_identidade_declarada, montar_recusa_de_identidade
from graphow.web.ontologia_publica import montar_ontologia_publica
from graphow.web.rest_busca_controller import BuscaWebController
from graphow.web.rest_canvas_controller import CanvasWebController
from graphow.web.rest_fork_controller import ForkWebController
from graphow.web.rest_governanca_controller import GovernancaWebController
from graphow.web.rest_lineage_controller import LineageWebController
from graphow.web.rest_escopo_controller import EscopoWebController
from graphow.web.rest_memoria_controller import MemoriaWebController
from graphow.web.rest_propostas_controller import PropostasWebController
from graphow.web.rest_simulation_controller import SimulationWebController
from graphow.web.rest_timeline_controller import TimelineWebController
from graphow.web.rotas_governanca import tratar_get_governanca, tratar_post_governanca, tratar_put_governanca
from graphow.web.rotas_escopo import tratar_get_escopo, tratar_post_escopo
from graphow.web.rotas_memoria import tratar_get_memoria, tratar_post_aprendizado, tratar_post_promocao
from graphow.web.rotas_propostas import tratar_get_propostas, tratar_post_decisao_de_proposta
from graphow.web.rotas_rastro import RastroWebController, tratar_get_rastro
from graphow.reactive.engine import MotorReativo
from graphow.web.composicao import montar_tempo_real, montar_vigia_do_log
from graphow.web.desconexao_cliente import eh_desconexao_do_cliente
from graphow.web.guarda_http import GuardaHTTP
from graphow.web.manipulador_base import ManipuladorProtegido
from graphow.web.sse_controller import SSEWebController
from graphow.web.vigia_do_log import VigiaDoLogExterno
from graphow.web.static_assets_provider import StaticAssetsProvider


LIMITE_CORPO_DESCARTADO: int = 65536
TEMPO_DRENAGEM_CORPO: float = 0.5


class GraphowHTTPHandler(ManipuladorProtegido):
    """Manipulador de requisições HTTP REST, SSE e arquivos estáticos."""

    server: "GraphowThreadingServer"

    def parse_request(self) -> bool:
        """Lê a requisição e drena o corpo descartado quando a guarda recusa."""
        if super().parse_request():
            return True
        self._drenar_corpo_descartado()
        return False

    def _drenar_corpo_descartado(self) -> None:
        """Consome corpo pendente limitado antes de fechar o socket, evitando TCP RST no Windows."""
        bruto = str(self.headers.get("Content-Length", "")).strip() if getattr(self, "headers", None) else ""
        if not bruto.isdigit() or int(bruto) <= 0:
            return
        total = int(bruto)
        if total > LIMITE_CORPO_DESCARTADO:
            self.close_connection = True
        conexao = getattr(self, "connection", None)
        if conexao is None or not hasattr(conexao, "settimeout"):
            return
        anterior = conexao.gettimeout()
        try:
            with suppress(OSError):
                conexao.settimeout(TEMPO_DRENAGEM_CORPO)
                self.rfile.read(min(total, LIMITE_CORPO_DESCARTADO))
        finally:
            with suppress(OSError):
                conexao.settimeout(anterior)

    def do_GET(self) -> None:
        """Despacha requisições GET para os controladores específicos."""
        url_parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(url_parsed.query)
        if not self._despachar_api_get(url_parsed.path, params):
            self._tratar_static_asset(url_parsed.path)

    def _despachar_api_get(self, caminho: str, params: Mapping[str, list[str]]) -> bool:
        """Despacha endpoints REST da API Graphow."""
        if caminho == "/api/sse":
            self._tratar_sse()
            return True
        rotas = {
            "/api/canvas": lambda: self._tratar_get_canvas(params),
            "/api/timeline": lambda: self._tratar_get_timeline(params),
            "/api/timeline/state": lambda: self._tratar_get_timeline_state(params),
            "/api/lineage": lambda: self._tratar_get_lineage(params),
            "/api/diff": lambda: self._tratar_get_diff(params),
            "/api/branches": lambda: self._responder_json({"ramos": self.server.fork_ctrl.listar_ramos()}, HTTPStatus.OK),
            "/api/simulation/expand": lambda: self._tratar_get_simulation_expand(params),
            "/api/identity": self._tratar_get_identity,
            "/api/busca": lambda: self._responder_json(self.server.busca_ctrl.buscar(converter_busca(params)), HTTPStatus.OK),
            "/api/ontologia": lambda: self._responder_json(montar_ontologia_publica(), HTTPStatus.OK),
            "/api/memoria": lambda: tratar_get_memoria(self, params),
            "/api/propostas": lambda: tratar_get_propostas(self, params),
            "/api/escopo": lambda: tratar_get_escopo(self, params),
            "/api/rastro": lambda: tratar_get_rastro(self, params),
        }
        handler = rotas.get(caminho)
        if handler:
            handler()
            return True
        return tratar_get_governanca(self, caminho, params)

    def do_POST(self) -> None:
        """Despacha requisições POST para controladores de mutação, simulação e memória."""
        caminho = urllib.parse.urlparse(self.path).path
        if tratar_post_governanca(self, caminho) or tratar_post_escopo(self, caminho):
            return
        rotas: Mapping[str, Callable[[Mapping[str, Any]], None]] = {
            "/api/nodes": self._tratar_post_node,
            "/api/edges": self._tratar_post_edge,
            "/api/forks": self._tratar_post_fork,
            "/api/simulation/view": self._tratar_post_simulation_view,
            "/api/memoria/aprendizados": lambda payload: tratar_post_aprendizado(self, payload),
            "/api/memoria/promocoes": lambda payload: tratar_post_promocao(self, payload),
            "/api/propostas/decisoes": lambda payload: tratar_post_decisao_de_proposta(self, payload),
        }
        handler = rotas.get(caminho)
        if handler is None:
            self._responder_rota_desconhecida("POST")
            return
        handler(self._ler_payload_json())

    def do_PUT(self) -> None:
        """Despacha requisições PUT para edição de nós e persistência de layout."""
        url_parsed = urllib.parse.urlparse(self.path)
        if tratar_put_governanca(self, url_parsed.path):
            return
        if url_parsed.path in ("/api/layout", "/api/nodes"):
            tratar = self._tratar_put_layout if url_parsed.path == "/api/layout" else self._tratar_put_node
            tratar(self._ler_payload_json())
            return
        self._responder_rota_desconhecida("PUT")

    def _responder_rota_desconhecida(self, metodo: str) -> None:
        """Drena eventual corpo descartado e devolve 404 para rota desconhecida."""
        self._drenar_corpo_descartado()
        self._responder_json({"erro": f"Rota {metodo} desconhecida"}, HTTPStatus.NOT_FOUND)

    def _tratar_put_node(self, payload: Mapping[str, Any]) -> None:
        """Aplica a edição de um nó sob a identidade fixada no servidor."""
        if self._recusar_identidade_declarada(payload):
            return
        recibo = self.server.canvas_ctrl.editar_no(converter_edicao_no(payload))
        self._responder_json(recibo.__dict__, HTTPStatus.OK if recibo.sucesso else HTTPStatus.BAD_REQUEST)

    def _recusar_identidade_declarada(self, payload: Mapping[str, Any]) -> bool:
        """Recusa o corpo que tenta declarar autor ou papel, e diz por quê.

        É a mesma recusa observável do servidor MCP: aceitar o campo em
        silêncio faria a interface crer que ele surte efeito.
        """
        campos = detectar_identidade_declarada(payload)
        if not campos:
            return False
        recusa = montar_recusa_de_identidade(campos, self.server.identidade)
        self._responder_json(recusa, HTTPStatus.BAD_REQUEST)
        return True

    def _tratar_put_layout(self, payload: Mapping[str, Any]) -> None:
        """Persiste no grafo as coordenadas informadas pelo canvas."""
        if self._recusar_identidade_declarada(payload):
            return
        recibo = self.server.canvas_ctrl.salvar_layout(converter_salvar_layout(payload))
        self._responder_json(recibo.__dict__, HTTPStatus.OK if recibo.sucesso else HTTPStatus.BAD_REQUEST)

    def do_DELETE(self) -> None:
        """Despacha requisições DELETE para remoção de nós ou arestas."""
        caminho = urllib.parse.urlparse(self.path).path
        rotas: Mapping[str, Callable[[Mapping[str, Any]], None]] = {
            "/api/elements": self._tratar_delete_element,
            "/api/elements/batch": self._tratar_delete_batch,
            "/api/batch": self._tratar_delete_batch,
            "/api/projects": self._tratar_delete_project,
        }
        handler = rotas.get(caminho)
        if handler is None:
            self._responder_rota_desconhecida("DELETE")
            return
        handler(self._ler_payload_json())

    def _tratar_delete_element(self, payload: Mapping[str, Any]) -> None:
        """Processa exclusão individual de elemento."""
        tipo = str(payload.get("tipo", "nos"))
        id_elem = str(payload.get("id", ""))
        ramo = str(payload.get("ramo_id", "main"))
        recibo = self.server.canvas_ctrl.remover_elemento(tipo, id_elem, ramo)
        self._responder_json(recibo.__dict__, HTTPStatus.OK if recibo.sucesso else HTTPStatus.BAD_REQUEST)

    def _tratar_delete_batch(self, payload: Mapping[str, Any]) -> None:
        """Processa exclusão em lote de nós e arestas."""
        recibo = self.server.canvas_ctrl.remover_lote(converter_exclusao_lote(payload))
        self._responder_json(recibo.__dict__, HTTPStatus.OK if recibo.sucesso else HTTPStatus.BAD_REQUEST)

    def _tratar_delete_project(self, payload: Mapping[str, Any]) -> None:
        """Processa exclusão em cascata de projeto inteiro."""
        recibo = self.server.canvas_ctrl.remover_projeto_completo(converter_exclusao_projeto(payload))
        self._responder_json(recibo.__dict__, HTTPStatus.OK if recibo.sucesso else HTTPStatus.BAD_REQUEST)

    def _tratar_get_canvas(self, params: Mapping[str, list[str]]) -> None:
        """Processa consulta do estado do Canvas, com o recorte que a tela pediu."""
        ramo = params.get("ramo", ["main"])[0]
        sessao = params.get("sessao", [None])[0]
        projeto = params.get("projeto", [None])[0]
        setor = params.get("setor", [None])[0]
        ambito = params.get("ambito", [None])[0]
        opcoes = converter_opcoes_de_recorte(params)
        dados = self.server.canvas_ctrl.obter_canvas(ramo, sessao, projeto, opcoes=opcoes, setor_id=setor, ambito=ambito)
        self._responder_json(serializar_canvas(dados), HTTPStatus.OK)

    def _tratar_get_timeline(self, params: Mapping[str, list[str]]) -> None:
        """Processa consulta da timeline de eventos."""
        ramo = params.get("ramo", ["main"])[0]
        autor = params.get("autor", [None])[0]
        papel = params.get("papel", [None])[0]
        eventos = self.server.timeline_ctrl.obter_eventos(ramo, autor, papel)
        self._responder_json({"eventos": eventos}, HTTPStatus.OK)

    def _tratar_get_timeline_state(self, params: Mapping[str, list[str]]) -> None:
        """Processa reconstrução de estado histórico para time-travel."""
        versao = int(params.get("versao", [0])[0])
        ramo = params.get("ramo", ["main"])[0]
        dados = self.server.timeline_ctrl.obter_estado_na_versao(versao, ramo)
        self._responder_json(serializar_canvas(dados), HTTPStatus.OK)

    def _tratar_get_lineage(self, params: Mapping[str, list[str]]) -> None:
        """Processa consulta de linhagem causal reversa."""
        id_no = params.get("id", [""])[0]
        ramo = params.get("ramo", ["main"])[0]
        linhagem = self.server.lineage_ctrl.obter_linhagem(id_no, ramo)
        self._responder_json(linhagem, HTTPStatus.OK)

    def _tratar_get_diff(self, params: Mapping[str, list[str]]) -> None:
        """Processa consulta de diff entre ramos."""
        ramo_a = params.get("ramo_a", ["main"])[0]
        ramo_b = params.get("ramo_b", ["main"])[0]
        diff = self.server.fork_ctrl.calcular_diff_ramos(ramo_a, ramo_b)
        self._responder_json(diff, HTTPStatus.OK)

    def _tratar_get_identity(self) -> None:
        """Publica a identidade sob a qual esta sessão web escreve, e o token que a escrita exige."""
        identidade = self.server.identidade
        self._responder_json({"autor": identidade.autor, "papel": identidade.papel_textual, "token": self.server.guarda.token}, HTTPStatus.OK)

    def _tratar_get_simulation_expand(self, params: Mapping[str, list[str]]) -> None:
        """Processa expansão de nó sob demanda."""
        id_no = params.get("id", [""])[0]
        ramo = params.get("ramo", ["main"])[0]
        resultado = self.server.sim_ctrl.expandir_no(id_no, ramo)
        self._responder_json(resultado, HTTPStatus.OK if resultado["sucesso"] else HTTPStatus.NOT_FOUND)

    def _tratar_post_node(self, payload: Mapping[str, Any]) -> None:
        """Processa criação de novo nó."""
        if self._recusar_identidade_declarada(payload):
            return
        recibo = self.server.canvas_ctrl.criar_no(converter_novo_no(payload))
        self._responder_json(recibo.__dict__, HTTPStatus.CREATED if recibo.sucesso else HTTPStatus.BAD_REQUEST)

    def _tratar_post_edge(self, payload: Mapping[str, Any]) -> None:
        """Processa criação de nova aresta."""
        if self._recusar_identidade_declarada(payload):
            return
        recibo = self.server.canvas_ctrl.criar_aresta(converter_nova_aresta(payload))
        self._responder_json(recibo.__dict__, HTTPStatus.CREATED if recibo.sucesso else HTTPStatus.BAD_REQUEST)

    def _tratar_post_fork(self, payload: Mapping[str, Any]) -> None:
        """Processa criação de nova ramificação fork."""
        if self._recusar_identidade_declarada(payload):
            return
        recibo = self.server.fork_ctrl.criar_fork(converter_criar_fork(payload))
        self._responder_json(recibo.__dict__, HTTPStatus.CREATED if recibo.sucesso else HTTPStatus.BAD_REQUEST)

    def _tratar_post_simulation_view(self, payload: Mapping[str, Any]) -> None:
        """Processa simulação de vista de contexto."""
        resultado = self.server.sim_ctrl.simular_vista(converter_simular_vista(payload))
        self._responder_json(resultado, HTTPStatus.OK if resultado["sucesso"] else HTTPStatus.BAD_REQUEST)

    def _tratar_sse(self) -> None:
        """Mantém a conexão de streaming aberta enquanto o assinante existir.

        O `keep-alive` do cabeçalho deixa `close_connection` falso: sem fechar no
        fim, o servidor esperaria outra requisição no mesmo socket e o navegador
        esperaria eventos que não viriam. Fechar é o que faz o cliente reconectar.
        """
        fila = self.server.sse_ctrl.registrar_assinante()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.end_headers()
        try:
            for mensagem in self.server.sse_ctrl.gerar_stream_para_fila(fila, timeout_segundos=2.0):
                self.wfile.write(mensagem.encode("utf-8"))
                self.wfile.flush()
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
            pass
        finally:
            self.server.sse_ctrl.remover_assinante(fila)
            self.close_connection = True

    def _tratar_static_asset(self, caminho: str) -> None:
        """Serve arquivo HTML/CSS/JS estático através do provider seguro."""
        recurso = self.server.assets_provider.obter_recurso(caminho)
        self.send_response(recurso.status_code)
        self.send_header("Content-Type", recurso.tipo_conteudo)
        self.send_header("Content-Length", str(len(recurso.conteudo)))
        self.end_headers()
        self.wfile.write(recurso.conteudo)


class GraphowThreadingServer(ThreadingHTTPServer):
    """Servidor HTTP multithread contendo instâncias injetadas dos controladores."""

    def handle_error(self, request: Any, client_address: Any) -> None:
        """Descarta o ruído da desconexão e deixa passar todo o resto.

        Um navegador que recarrega derruba o socket no meio de uma escrita, e o
        SSE vive disso: cada F5 rendia um traceback completo. Ruído constante é o
        que faz uma falha real passar batido, então o filtro é estreito — só o
        cliente sumindo. Qualquer outra exceção continua indo para o tratamento
        padrão, com o traceback inteiro.
        """
        if eh_desconexao_do_cliente(sys.exc_info()[1]):
            return
        super().handle_error(request, client_address)

    def server_close(self) -> None:
        """Encerra a varredura do log antes de fechar os sockets."""
        self.vigia_do_log.parar()
        super().server_close()

    def __init__(self, endereco: tuple[str, int], kernel: WriteKernel, identidade: IdentidadeSessaoWeb | None = None) -> None:
        self.identidade: IdentidadeSessaoWeb = identidade or IdentidadeSessaoWeb.do_usuario_local()
        self.guarda: GuardaHTTP = GuardaHTTP.para_o_host(endereco[0])
        self.canvas_ctrl: CanvasWebController = CanvasWebController(kernel, self.identidade)
        self.busca_ctrl: BuscaWebController = BuscaWebController(kernel)
        self.timeline_ctrl: TimelineWebController = TimelineWebController(kernel.repositorio)
        self.lineage_ctrl: LineageWebController = LineageWebController(kernel)
        self.fork_ctrl: ForkWebController = ForkWebController(kernel, self.identidade)
        self.sim_ctrl: SimulationWebController = SimulationWebController(kernel)
        self.memoria_ctrl: MemoriaWebController = MemoriaWebController(kernel, self.identidade)
        self.propostas_ctrl: PropostasWebController = PropostasWebController(kernel, self.identidade)
        self.escopo_ctrl: EscopoWebController = EscopoWebController(kernel, self.identidade)
        self.governanca_ctrl: GovernancaWebController = GovernancaWebController(kernel, self.identidade)
        self.rastro_ctrl: RastroWebController = RastroWebController(kernel, self.canvas_ctrl.memoria_da_conferencia)
        self.sse_ctrl: SSEWebController = SSEWebController()
        self.assets_provider: StaticAssetsProvider = StaticAssetsProvider()
        self.motor_reativo: MotorReativo = montar_tempo_real(kernel, self.sse_ctrl)
        # O gancho pós-commit só vê o que este processo escreveu; o vigia traz
        # para o canvas o que o agente MCP escreveu de outro processo.
        self.vigia_do_log: VigiaDoLogExterno = montar_vigia_do_log(kernel, self.sse_ctrl)
        super().__init__(endereco, GraphowHTTPHandler)
        self.vigia_do_log.iniciar()


@dataclass(frozen=True)
class EnderecoServidor:
    """Host e porta em que a interface do canvas fica disponível."""

    host: str = "127.0.0.1"
    porta: int = 8000


class GraphowWebServer:
    """Gerenciador de alto nível para inicialização e desligamento do servidor web."""

    def __init__(self, kernel: WriteKernel, endereco: EnderecoServidor | None = None, identidade: IdentidadeSessaoWeb | None = None) -> None:
        self._kernel: WriteKernel = kernel
        self._endereco: EnderecoServidor = endereco or EnderecoServidor()
        self._identidade: IdentidadeSessaoWeb = identidade or IdentidadeSessaoWeb.do_usuario_local()
        self._server: GraphowThreadingServer | None = None
        self._thread: threading.Thread | None = None

    def iniciar(self, bloqueante: bool = False) -> None:
        """Inicializa o servidor HTTP na porta configurada."""
        self._server = GraphowThreadingServer((self._endereco.host, self._endereco.porta), self._kernel, self._identidade)
        if bloqueante:
            self._server.serve_forever()
            return
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    def parar(self) -> None:
        """Encerra o servidor e fecha os sockets."""
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None
