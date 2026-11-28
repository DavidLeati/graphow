"""Construção do analisador de argumentos da linha de comando do Graphow."""

import argparse

from graphow.api.cli_bancada import registrar_comando_de_bancada
from graphow.api.cli_orquestrar import registrar_comando_de_orquestrar
from graphow.api.cli_setup import registrar_comando_de_setup
from graphow.core.types import PapelAutor
from graphow.documentacao.skill import DIRETORIO_DE_SKILLS_PADRAO
from graphow.harness.servico_harness import FaseDoHarness

DESCRICAO_PROGRAMA: str = "Graphow - Substrato de Grafo Agentico Bilateral"
# So o servidor da sessao do humano: os agentes do graphow orquestrar rodam sem
# MCP do graphow e devolvem JSON, e os servidores por papel dos subagentes sairam.
PAPEIS_ACEITOS_NO_MCP: tuple[str, ...] = (PapelAutor.HUMANO.value,)
FASES_ACEITAS_NO_HARNESS: tuple[str, ...] = tuple(fase.value for fase in FaseDoHarness)


def _construir_parser_base() -> argparse.ArgumentParser:
    """Cria o parser com as opções herdadas por todos os subcomandos.

    O padrão é SUPPRESS porque subparsers criados com `parents` reaplicam os
    defaults e sobrescreveriam com None um --db informado antes do subcomando.
    """
    parser_base = argparse.ArgumentParser(add_help=False)
    parser_base.add_argument(
        "--db",
        default=argparse.SUPPRESS,
        help="Caminho do arquivo SQLite. Padrao: diretorio de dados do usuario",
    )
    parser_base.add_argument(
        "--spans",
        default=argparse.SUPPRESS,
        help="Arquivo NDJSON onde gravar os spans GenAI do kernel. Padrao: nao gravar",
    )
    return parser_base


def _registrar_comandos_de_leitura(
    subparsers: argparse._SubParsersAction,
    parser_base: argparse.ArgumentParser,
) -> None:
    """Registra os subcomandos que apenas consultam o estado do grafo."""
    parser_print = subparsers.add_parser("print", parents=[parser_base], help="Imprime o resumo do grafo")
    parser_print.add_argument(
        "--legado",
        action="store_true",
        help="Lista tambem os nos e as arestas dos tipos legados (Setor, Note, Constraint, Run, Governanca)",
    )
    subparsers.add_parser("banco-info", parents=[parser_base], help="Mostra o caminho resolvido do banco")
    subparsers.add_parser(
        "medir-escala",
        parents=[parser_base],
        help="Mede o peso do canvas e o custo de navegar o grafo que esta no banco",
    )


def _registrar_comandos_de_mutacao(
    subparsers: argparse._SubParsersAction,
    parser_base: argparse.ArgumentParser,
) -> None:
    """Registra os subcomandos que alteram o estado persistido."""
    subparsers.add_parser("init", parents=[parser_base], help="Inicializa o banco de dados")


def _registrar_comandos_de_manutencao(
    subparsers: argparse._SubParsersAction,
    parser_base: argparse.ArgumentParser,
) -> None:
    """Registra os subcomandos que cuidam do banco e da documentação gerada."""
    subparsers.add_parser(
        "reparar-sequencias",
        parents=[parser_base],
        help="Deduplica e renumera sequencias repetidas no log",
    )

    parser_migracao = subparsers.add_parser(
        "migrar-banco",
        parents=[parser_base],
        help="Copia um banco antigo para o diretorio de dados do usuario",
    )
    parser_migracao.add_argument("--origem", required=True, help="Caminho do banco de origem")

    parser_docs = subparsers.add_parser(
        "docs-gerar",
        parents=[parser_base],
        help="Regenera docs/INDEX.md e os dossies a partir do codigo",
    )
    parser_docs.add_argument(
        "--conferir",
        action="store_true",
        help="Nao grava: apenas informa se os documentos estao em dia",
    )


def _registrar_comando_de_notas(
    subparsers: argparse._SubParsersAction,
    parser_base: argparse.ArgumentParser,
) -> None:
    """Registra a projeção dos aprendizados promovidos num diretório de notas.

    Vive à parte da manutenção porque lê o grafo do banco, e não o código: é o
    `docs-gerar` da memória de longo prazo.
    """
    parser_notas = subparsers.add_parser(
        "notas-gerar",
        parents=[parser_base],
        help="Renderiza o acervo de notas em Markdown a partir dos aprendizados promovidos",
    )
    parser_notas.add_argument("--destino", default="notas", help="Diretorio do acervo (padrao: ./notas)")
    parser_notas.add_argument("--ramo", default="main", help="Ramo do grafo lido (padrao: main)")
    parser_notas.add_argument(
        "--conferir",
        action="store_true",
        help="Nao grava: apenas informa se o acervo esta em dia com o grafo",
    )


def _registrar_comando_de_conhecimento(
    subparsers: argparse._SubParsersAction,
    parser_base: argparse.ArgumentParser,
) -> None:
    """Registra a projeção dos vigentes de um Projeto no arquivo de conhecimento do repositório.

    É o irmão do `notas-gerar` para um repositório só: um arquivo versionado,
    com limite de tamanho, em vez do diretório com tudo que foi promovido.
    """
    parser_conhecimento = subparsers.add_parser(
        "conhecimento-gerar",
        parents=[parser_base],
        help="Gera docs/conhecimento.md do repositorio com os aprendizados vigentes promovidos ao Projeto dele",
    )
    parser_conhecimento.add_argument("--repo", default="", help="Repositorio git (padrao: o diretorio atual)")
    parser_conhecimento.add_argument(
        "--conferir",
        action="store_true",
        help="Nao grava: apenas informa se o arquivo esta em dia com o grafo",
    )


def _registrar_comando_de_promocao_pendente(
    subparsers: argparse._SubParsersAction,
    parser_base: argparse.ArgumentParser,
) -> None:
    """Registra a lista do que espera promoção, por Projeto: só lê, e diz como promover.

    Usa a mesma noção de "por promover" da tela de Memória, para o dono ver no
    terminal o que a tela mostra.
    """
    parser_promocao = subparsers.add_parser(
        "aprendizados-por-promover",
        parents=[parser_base],
        help="Lista, por Projeto, os aprendizados que esperam promocao, sem gravar nada",
    )
    parser_promocao.add_argument("--projeto", default="", help="Id do Projeto (padrao: todos os que tem pendencia)")


def _registrar_comando_de_skill(
    subparsers: argparse._SubParsersAction,
    parser_base: argparse.ArgumentParser,
) -> None:
    """Registra a instalação das skills do agente no diretório de skills do ambiente.

    Vive à parte da manutenção porque não toca o banco nem `docs/`: copia as
    skills do repositório para onde todo projeto as vê, e rodar de novo atualiza.
    """
    parser_skill = subparsers.add_parser(
        "skill-instalar",
        parents=[parser_base],
        help="Instala ou atualiza as skills graphow-mcp e graphow-gerente no diretorio de skills do ambiente",
    )
    parser_skill.add_argument(
        "--destino",
        default=DIRETORIO_DE_SKILLS_PADRAO,
        help=f"Diretorio de skills (padrao: {DIRETORIO_DE_SKILLS_PADRAO})",
    )
    parser_skill.add_argument(
        "--origem",
        default="",
        help="Pasta das skills a copiar (padrao: .agents/skills do repositorio em que o pacote foi instalado)",
    )


def _registrar_comandos_de_servidor(
    subparsers: argparse._SubParsersAction,
    parser_base: argparse.ArgumentParser,
) -> None:
    """Registra os subcomandos que iniciam processos de longa duração."""
    parser_web = subparsers.add_parser("web", parents=[parser_base], help="Inicia o servidor Web")
    parser_web.add_argument("--port", type=int, default=8000, help="Porta HTTP (padrao: 8000)")
    parser_web.add_argument("--host", default="127.0.0.1", help="Host HTTP (padrao: 127.0.0.1)")

    _registrar_comando_harness(subparsers, parser_base)
    _registrar_comando_mcp(subparsers, parser_base)


def _registrar_comando_mcp(
    subparsers: argparse._SubParsersAction,
    parser_base: argparse.ArgumentParser,
) -> None:
    """Registra o servidor MCP stdio, com a identidade fixada na linha de comando."""
    parser_mcp = subparsers.add_parser("mcp", parents=[parser_base], help="Inicia o servidor MCP stdio")
    parser_mcp.add_argument(
        "--papel",
        required=True,
        choices=PAPEIS_ACEITOS_NO_MCP,
        help="Papel atribuido a esta sessao MCP (so humano). Nao pode ser alterado pela sessao",
    )
    parser_mcp.add_argument(
        "--autor",
        default="agente-mcp",
        help="Identificador do autor registrado no log para esta sessao",
    )


def _registrar_comando_harness(
    subparsers: argparse._SubParsersAction,
    parser_base: argparse.ArgumentParser,
) -> None:
    """Registra a porta pela qual os hooks do ambiente escrevem no grafo.

    É um comando curto e não interativo de propósito: ele roda dentro de um hook
    de início e de fim de sessão, e qualquer espera ali atrasaria o agente.
    """
    parser_harness = subparsers.add_parser(
        "harness",
        parents=[parser_base],
        help="Registra o inicio ou o fim de uma sessao do agente na telemetria; no inicio, imprime a memoria do Projeto",
    )
    parser_harness.add_argument(
        "--fase",
        required=True,
        choices=FASES_ACEITAS_NO_HARNESS,
        help="Momento do ciclo de vida comunicado pelo hook",
    )
    _registrar_origem_da_sessao(parser_harness)
    parser_harness.add_argument("--modelo", default="desconhecido", help="Modelo em execucao")
    parser_harness.add_argument(
        "--resumo", default="", help="Resumo do que a sessao produziu; vai para a Sessao do grafo, se ela ja existe"
    )


def _registrar_origem_da_sessao(parser_harness: argparse.ArgumentParser) -> None:
    """Exige que a sessao venha do argumento ou do payload, nunca de lugar nenhum.

    O arquivo de hooks passava `$CLAUDE_SESSION_ID`, variavel que o ambiente nao
    define: `--sessao ""` chegava ao kernel e estourava em vez de recusar. O
    grupo obrigatorio move a recusa para o analisador.
    """
    origem = parser_harness.add_mutually_exclusive_group(required=True)
    origem.add_argument(
        "--sessao",
        type=_identificador_nao_vazio,
        help="ID da Sessao no grafo",
    )
    origem.add_argument(
        "--entrada-hook",
        action="store_true",
        help="Le 'session_id' e 'model' do JSON que o hook envia na entrada padrao",
    )


def _identificador_nao_vazio(valor: str) -> str:
    """Recusa um identificador em branco antes que ele vire um caminho vazio."""
    limpo = valor.strip()
    if not limpo:
        raise argparse.ArgumentTypeError("identificador vazio; informe um ID de sessao")
    return limpo


def construir_parser() -> argparse.ArgumentParser:
    """Monta o analisador completo com todos os subcomandos registrados."""
    parser_base = _construir_parser_base()
    parser = argparse.ArgumentParser(parents=[parser_base], description=DESCRICAO_PROGRAMA)
    subparsers = parser.add_subparsers(dest="comando")
    _registrar_comandos_de_leitura(subparsers, parser_base)
    _registrar_comandos_de_mutacao(subparsers, parser_base)
    _registrar_comandos_de_manutencao(subparsers, parser_base)
    registrar_comando_de_bancada(subparsers, parser_base)
    registrar_comando_de_orquestrar(subparsers, parser_base)
    _registrar_comando_de_skill(subparsers, parser_base)
    registrar_comando_de_setup(subparsers, parser_base)
    _registrar_comando_de_notas(subparsers, parser_base)
    _registrar_comando_de_conhecimento(subparsers, parser_base)
    _registrar_comando_de_promocao_pendente(subparsers, parser_base)
    _registrar_comandos_de_servidor(subparsers, parser_base)
    return parser
