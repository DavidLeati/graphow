"""Interface de Linha de Comando (CLI) para operação do Graphow."""

import argparse
from collections.abc import Sequence
import sys

from graphow.api.console import EscritorConsole, EscritorConsolePadrao, saida_em_utf8
from graphow.context.legado import contar_legado, descrever_legado, e_legado
from graphow.core.models import ArestaGrafo, NoGrafo
from graphow.kernel.write_kernel import WriteKernel
from graphow.lineage.lineage_tracer import LineageTracer
from graphow.projection.graph_view import GrafoView
from graphow.storage.localizador_banco import LocalizacaoBanco


class GraphowCLI:
    """Implementação dos comandos de terminal da CLI Graphow."""

    def __init__(self, kernel: WriteKernel, console: EscritorConsole | None = None) -> None:
        self._kernel: WriteKernel = kernel
        self._console: EscritorConsole = console or EscritorConsolePadrao()

    def montar_sumario_grafo(self, ramo_id: str = "main", *, com_legado: bool = False) -> str:
        """Retorna sumário textual legível do estado do grafo.

        Sem `com_legado`, lista por extenso os nós dos tipos da escrita e as
        arestas entre eles, e dos tipos legados (Setor, Note, Constraint, Run e
        Governanca) só conta quantos há. Com `com_legado`, lista tudo.
        """
        view = self._kernel.obter_view(ramo_id)
        cabecalho = f"=== GRAFO GRAPHOW (Ramo: {ramo_id} | Versao Log: {view.versao_log}) ==="
        nos = view.listar_todos_os_nos()
        arestas = view.listar_todas_as_arestas()
        if not com_legado:
            return "\n".join((cabecalho, *self._sumario_sem_legado(view, nos, arestas)))
        linhas = [cabecalho, f"Nos ({view.total_nos}):", *self._formatar_linhas_de_nos(nos)]
        linhas.append(f"\nArestas ({view.total_arestas}):")
        linhas.extend(self._formatar_linhas_de_arestas(arestas))
        return "\n".join(linhas)

    def _sumario_sem_legado(
        self,
        view: GrafoView,
        nos: tuple[NoGrafo, ...],
        arestas: tuple[ArestaGrafo, ...],
    ) -> tuple[str, ...]:
        """Os nós da escrita e as arestas entre eles, e uma contagem por tipo legado."""
        legados = {no.id for no in nos if e_legado(no)}
        contagem = descrever_legado(contar_legado(nos))
        visiveis = tuple(aresta for aresta in arestas if aresta.origem_id not in legados and aresta.destino_id not in legados)
        return (
            f"Nos ({view.total_nos}):",
            *self._formatar_linhas_de_nos(tuple(no for no in nos if no.id not in legados)),
            f"  Legado, nao listado (use --legado): {contagem or 'nenhum'}",
            f"\nArestas ({view.total_arestas}):",
            *self._formatar_linhas_de_arestas(visiveis),
            f"  Legado, nao listadas (use --legado): {len(arestas) - len(visiveis)} arestas tocam um no legado",
        )

    def _formatar_linhas_de_nos(self, nos: tuple[NoGrafo, ...]) -> tuple[str, ...]:
        """Formata cada nó em uma linha legível."""
        return tuple(f"  - [{no.tipo.value}] {no.rotulo} (id: {no.id})" for no in nos)

    def _formatar_linhas_de_arestas(self, arestas: tuple[ArestaGrafo, ...]) -> tuple[str, ...]:
        """Formata cada aresta em uma linha legível."""
        return tuple(f"  - ({aresta.origem_id}) --[{aresta.tipo.value}]--> ({aresta.destino_id})" for aresta in arestas)

    def rastrear_linhagem(self, id_no: str, ramo_id: str = "main") -> tuple[str, ...]:
        """Rastreia os passos causais do nó até o Goal raiz."""
        view = self._kernel.obter_view(ramo_id)
        caminho = LineageTracer().rastrear_linhagem(id_no, view)
        return tuple(caminho.passos)

    def iniciar_servidor_web(self, porta: int = 8000, host: str = "127.0.0.1") -> None:
        """Inicia o servidor web da interface visual interativa."""
        from graphow.web.server import EnderecoServidor, GraphowWebServer

        servidor = GraphowWebServer(self._kernel, EnderecoServidor(host=host, porta=porta))
        self._console.escrever_linha(f"Servidor Web Graphow iniciado em http://{host}:{porta}")
        self._console.escrever_linha("Pressione Ctrl+C para encerrar.")
        try:
            servidor.iniciar(bloqueante=True)
        except KeyboardInterrupt:
            self._console.escrever_linha("Encerrando servidor Web...")
            servidor.parar()


def main(argumentos: Sequence[str] | None = None) -> int:
    """Ponto de entrada principal da linha de comando; a saída que não é console sai em UTF-8."""
    from graphow.api.cli_execucao import ExecutorLinhaDeComando
    from graphow.api.cli_parser import construir_parser

    saida_em_utf8()
    parser: argparse.ArgumentParser = construir_parser()
    parsed = parser.parse_args(list(argumentos if argumentos is not None else sys.argv[1:]))
    if parsed.comando is None:
        parser.print_help()
        return 0
    return ExecutorLinhaDeComando().executar(parsed)


def descrever_localizacao_banco(localizacao: LocalizacaoBanco) -> tuple[str, ...]:
    """Monta as linhas de diagnóstico sobre onde o banco de eventos reside."""
    linhas = [
        f"Banco de eventos: {localizacao.caminho_absoluto_texto}",
        f"Origem do caminho: {localizacao.origem.value}",
    ]
    if localizacao.esta_em_pasta_sincronizada:
        linhas.append(
            "AVISO: este caminho esta em uma pasta sincronizada por nuvem. "
            "O arquivo -wal pode dessincronizar do .db e causar perda de eventos. "
            "Use 'graphow migrar-banco --origem <caminho>' para mover o banco."
        )
    return tuple(linhas)


if __name__ == "__main__":
    sys.exit(main())
