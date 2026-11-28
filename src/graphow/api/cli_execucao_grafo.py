"""Manipuladores dos subcomandos que operam sobre um grafo já aberto."""

import argparse
from collections.abc import Callable, Mapping
from dataclasses import dataclass
import os
from pathlib import Path
import sys

from graphow.api.cli import GraphowCLI
from graphow.api.console import EscritorConsole
from graphow.core.types import TipoNo
from graphow.harness.consumo_do_disparo import ler_disparo
from graphow.harness.entrada_hook import (
    MODELO_DESCONHECIDO,
    EntradaDeHook,
    ler_entrada_de_hook,
    preparar_fluxos_do_hook,
)
from graphow.harness.retomada import PedidoDeRetomada, montar_vista_de_retomada
from graphow.harness.servico_harness import FaseDoHarness, PedidoDeCicloDeVida, ServicoHarness
from graphow.kernel.write_kernel import WriteKernel
from graphow.projection.graph_view import GrafoView
from graphow.projection.projeto_do_repositorio import ProjetoInexistente, projeto_do_caminho
from graphow.storage.localizador_banco import LocalizacaoBanco
from graphow.storage.sqlite_store import SQLiteEventStore
from graphow.storage.telemetria_de_sessoes import RepositorioTelemetria

CODIGO_SUCESSO: int = 0
CODIGO_FALHA_DOMINIO: int = 1


@dataclass(frozen=True)
class DependenciasComandosGrafo:
    """Dependências já construídas que os subcomandos de grafo consomem."""

    cli: GraphowCLI
    kernel: WriteKernel
    console: EscritorConsole
    store: SQLiteEventStore | None = None


class ManipuladorComandosGrafo:
    """Executa subcomandos que exigem um kernel de escrita já construído."""

    def __init__(self, dependencias: DependenciasComandosGrafo) -> None:
        self._cli: GraphowCLI = dependencias.cli
        self._kernel: WriteKernel = dependencias.kernel
        self._console: EscritorConsole = dependencias.console
        self._store: SQLiteEventStore | None = dependencias.store

    def executar(self, argumentos: argparse.Namespace, localizacao: LocalizacaoBanco) -> int:
        """Encaminha para o manipulador correspondente ao subcomando informado."""
        manipuladores: Mapping[str, Callable[[argparse.Namespace], int]] = {
            "init": self._executar_init,
            "print": self._executar_print,
            "medir-escala": self._executar_medir_escala,
            "notas-gerar": self._executar_notas_gerar,
            "conhecimento-gerar": self._executar_conhecimento_gerar,
            "aprendizados-por-promover": self._executar_aprendizados_por_promover,
            "web": self._executar_web,
            "mcp": self._executar_mcp,
            "harness": self._executar_harness,
            "orquestrar": lambda argumentos: self._executar_orquestrar(argumentos, localizacao),
        }
        manipulador = manipuladores.get(argumentos.comando)
        if manipulador is None:
            self._console.escrever_linha(f"Comando desconhecido: {argumentos.comando}")
            return CODIGO_SUCESSO
        self._registrar_banco_em_uso(localizacao)
        return manipulador(argumentos)

    def _registrar_banco_em_uso(self, localizacao: LocalizacaoBanco) -> None:
        """Informa qual banco está sendo usado, evitando ambiguidade entre cópias."""
        self._console.escrever_linha(f"Banco: {localizacao.caminho_absoluto_texto}")

    def _executar_init(self, argumentos: argparse.Namespace) -> int:
        """Confirma a criação do esquema, já realizada na abertura do repositório."""
        self._console.escrever_linha("Banco de eventos inicializado.")
        return CODIGO_SUCESSO

    def _executar_print(self, argumentos: argparse.Namespace) -> int:
        """Imprime o sumário do grafo: os tipos da escrita por extenso e, do legado, a contagem."""
        self._console.escrever_linha(self._cli.montar_sumario_grafo(com_legado=bool(argumentos.legado)))
        return CODIGO_SUCESSO

    def _executar_medir_escala(self, argumentos: argparse.Namespace) -> int:
        """Mede o grafo real: peso do canvas, custo de navegar e custo de buscar."""
        from graphow.observability.escala import medir_escala

        for linha in medir_escala(self._kernel).formatar():
            self._console.escrever_linha(linha)
        return CODIGO_SUCESSO

    def _executar_orquestrar(self, argumentos: argparse.Namespace, localizacao: LocalizacaoBanco) -> int:
        """O laco do orquestrador sobre o banco aberto; a telemetria vai numa tabela do mesmo arquivo."""
        from graphow.api.cli_orquestrar import AmbienteDoOrquestrar, executar_orquestrar

        if self._store is None:
            self._console.escrever_linha("ERRO: orquestrar precisa do banco SQLite aberto")
            return CODIGO_FALHA_DOMINIO
        ambiente = AmbienteDoOrquestrar(
            self._kernel, self._store.conexao, self._console, localizacao.caminho.parent, trava=self._store.trava
        )
        return executar_orquestrar(argumentos, ambiente)

    def _executar_notas_gerar(self, argumentos: argparse.Namespace) -> int:
        """Projeta os aprendizados promovidos num diretorio de notas, ou confere a deriva.

        Mesmo principio de `docs-gerar`: o grafo e a fonte, o acervo e leitura
        regeneravel do zero, e uma nota escrita a mao no diretorio e deriva.
        """
        from graphow.notas import MontadorAcervoDeNotas

        destino = Path(argumentos.destino)
        montador = MontadorAcervoDeNotas(self._kernel.obter_view(argumentos.ramo), destino)
        if argumentos.conferir:
            return self._conferir_acervo(montador.conferir())
        resultado = montador.publicar()
        self._console.escrever_linha(f"{resultado.documentos_escritos} notas geradas em {destino.resolve()}")
        for removido in resultado.documentos_removidos:
            self._console.escrever_linha(f"Removida (aprendizado sem promocao ou nota escrita a mao): {removido}")
        return CODIGO_SUCESSO

    def _conferir_acervo(self, deriva: tuple[str, ...]) -> int:
        """Relata o que diverge do grafo, sem gravar nada."""
        if not deriva:
            self._console.escrever_linha("Acervo em dia com o grafo.")
            return CODIGO_SUCESSO
        self._console.escrever_linha("Acervo desatualizado. Rode 'graphow notas-gerar':")
        for caminho in deriva:
            self._console.escrever_linha(f"  {caminho}")
        return CODIGO_FALHA_DOMINIO

    def _executar_conhecimento_gerar(self, argumentos: argparse.Namespace) -> int:
        """Gera `docs/conhecimento.md` do Projeto do repositorio, ou confere se ele esta em dia."""
        from graphow.core.repositorio import localizar_raiz_do_repositorio
        from graphow.notas.arquivo_de_conhecimento import gravar_arquivo
        from graphow.notas.conhecimento import texto_do_conhecimento

        raiz = localizar_raiz_do_repositorio(Path(argumentos.repo) if argumentos.repo else Path.cwd())
        view = self._kernel.obter_view()
        id_projeto = self._projeto_do_conhecimento(raiz, view)
        if id_projeto is None:
            return CODIGO_FALHA_DOMINIO
        gerado = texto_do_conhecimento(view, id_projeto)
        if argumentos.conferir:
            return self._conferir_conhecimento(raiz, gerado)
        self._console.escrever_linha(f"Arquivo de conhecimento gravado em {gravar_arquivo(raiz, gerado)}")
        return CODIGO_SUCESSO

    def _projeto_do_conhecimento(self, raiz: Path, view: GrafoView) -> str | None:
        """O Projeto do repositorio, pela busca do orquestrador; sem ele nao ha o que gerar e nada e criado."""
        try:
            projeto = projeto_do_caminho(raiz, view)
        except ProjetoInexistente as erro:
            self._console.escrever_linha(f"ERRO: {erro.formatar_para_llm()}")
            return None
        if not projeto.existe:
            self._console.escrever_linha(f"ERRO: nenhum Projeto para o repositorio {raiz.as_posix()}")
            return None
        return projeto.id

    def _conferir_conhecimento(self, raiz: Path, gerado: str) -> int:
        """Relata a diferenca entre o arquivo gravado e o gerado, sem gravar nada."""
        from graphow.notas.arquivo_de_conhecimento import diferenca_do_arquivo, ler_arquivo

        deriva = diferenca_do_arquivo(ler_arquivo(raiz), gerado)
        if not deriva:
            self._console.escrever_linha("Arquivo de conhecimento em dia com o grafo.")
            return CODIGO_SUCESSO
        self._console.escrever_linha("Arquivo de conhecimento desatualizado. Rode 'graphow conhecimento-gerar':")
        for linha in deriva:
            self._console.escrever_linha(linha)
        return CODIGO_FALHA_DOMINIO

    def _executar_aprendizados_por_promover(self, argumentos: argparse.Namespace) -> int:
        """Lista o que espera promocao, por Projeto, so lendo o grafo."""
        from graphow.context.lista_por_promover import listar_por_promover, texto_da_lista

        view = self._kernel.obter_view()
        if argumentos.projeto and not self._eh_projeto(argumentos.projeto, view):
            self._console.escrever_linha(f"ERRO: nenhum Projeto com o id {argumentos.projeto}")
            return CODIGO_FALHA_DOMINIO
        for linha in texto_da_lista(listar_por_promover(view, argumentos.projeto)):
            self._console.escrever_linha(linha)
        return CODIGO_SUCESSO

    @staticmethod
    def _eh_projeto(id_projeto: str, view: GrafoView) -> bool:
        """O id nomeia um Projeto presente no grafo."""
        no = view.obter_no(id_projeto)
        return no is not None and no.tipo == TipoNo.PROJETO

    def _executar_web(self, argumentos: argparse.Namespace) -> int:
        """Inicia o servidor web bloqueante da interface visual."""
        self._cli.iniciar_servidor_web(porta=argumentos.port, host=argumentos.host)
        return CODIGO_SUCESSO

    def _executar_harness(self, argumentos: argparse.Namespace) -> int:
        """Registra o disparo do hook na telemetria e, no início, imprime a memória do Projeto.

        O hook não cria nó: a linha da sessão vai para `telemetria_de_sessoes`, e a
        Sessao do grafo, se já existe, só muda de status.
        """
        if self._store is None:
            self._console.escrever_linha("ERRO: harness precisa do banco SQLite aberto")
            return CODIGO_FALHA_DOMINIO
        pedido = self._montar_pedido_de_harness(argumentos, self._ler_payload(argumentos))
        if pedido is None:
            self._console.escrever_linha(
                "Harness sem id de sessao: o JSON do hook nao trouxe 'session_id'"
            )
            return CODIGO_FALHA_DOMINIO
        telemetria = RepositorioTelemetria(self._store.conexao, trava=self._store.trava)
        recibo = ServicoHarness(self._kernel, telemetria).registrar(pedido)
        self._console.escrever_linha(f"{recibo.mensagem} (repositorio {recibo.repositorio})")
        if pedido.fase == FaseDoHarness.INICIO:
            self._imprimir_vista_de_retomada(pedido)
        return CODIGO_SUCESSO if recibo.sucesso else CODIGO_FALHA_DOMINIO

    def _imprimir_vista_de_retomada(self, pedido: PedidoDeCicloDeVida) -> None:
        """No início, o que o hook imprime vira contexto do agente: a memória do Projeto do repositório.

        O Projeto é só lido (`projeto_do_caminho` nunca grava); sem Projeto, a vista
        diz o id da sessão e o protocolo. Ver harness/retomada.py.
        """
        view = self._kernel.obter_view(pedido.ramo_id)
        try:
            projeto = projeto_do_caminho(Path(pedido.diretorio_de_trabalho), view)
        except ProjetoInexistente as erro:
            self._console.escrever_linha(f"AVISO: {erro.formatar_para_llm()}")
            projeto = None
        id_projeto = projeto.id if projeto is not None and projeto.existe else ""
        retomada = PedidoDeRetomada(view=view, id_sessao=pedido.id_sessao, id_projeto=id_projeto)
        for linha in montar_vista_de_retomada(retomada):
            self._console.escrever_linha(linha)

    def _ler_payload(self, argumentos: argparse.Namespace) -> EntradaDeHook:
        """Consome a entrada padrão apenas quando o hook foi declarado como origem."""
        if not argumentos.entrada_hook:
            return EntradaDeHook()
        preparar_fluxos_do_hook()
        return ler_entrada_de_hook(sys.stdin)

    def _montar_pedido_de_harness(
        self,
        argumentos: argparse.Namespace,
        entrada: EntradaDeHook,
    ) -> PedidoDeCicloDeVida | None:
        """Funde argumento, payload e transcrição, recusando o disparo sem sessão identificada."""
        id_sessao = argumentos.sessao or entrada.id_sessao
        if not id_sessao:
            return None
        fase = FaseDoHarness(argumentos.fase)
        leitura = ler_disparo(fase, entrada)
        consumo = leitura.consumo
        lido = consumo.modelo_principal if consumo is not None else ""
        return PedidoDeCicloDeVida(
            fase=fase,
            id_sessao=id_sessao,
            modelo=self._resolver_modelo(argumentos.modelo, entrada.modelo, lido),
            resumo=argumentos.resumo,
            leitura=leitura,
            # O hook diz de onde rodou; fora de um hook, vale a pasta do processo.
            diretorio_de_trabalho=entrada.diretorio or os.getcwd(),
        )

    def _resolver_modelo(self, declarado: str, do_hook: str, lido: str) -> str:
        """A linha de comando vence; depois o payload; depois o modelo que a transcrição mostra.

        O payload do fim não traz o modelo, e o Run gravava "desconhecido" por
        cima do que o início tinha registrado.
        """
        for candidato in (declarado, do_hook, lido):
            if candidato and candidato != MODELO_DESCONHECIDO:
                return candidato
        return MODELO_DESCONHECIDO

    def _executar_mcp(self, argumentos: argparse.Namespace) -> int:
        """Inicia o servidor MCP com a identidade fixada no momento da abertura."""
        from graphow.mcp.identidade_sessao import IdentidadeSessaoMCP
        from graphow.mcp.stdio_server import iniciar_stdio_server

        identidade = IdentidadeSessaoMCP.criar(argumentos.autor, argumentos.papel)
        iniciar_stdio_server(self._kernel, identidade)
        return CODIGO_SUCESSO
