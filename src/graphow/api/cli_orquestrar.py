"""O subcomando `graphow orquestrar`: rodar um Goal de uma spec ou do gerente, aprovar o plano e ver o status.

`--spec <arquivo.md> --repo <pasta>` cria o Goal da spec e roda; `--goal <id>`
roda ou retoma um Goal que já existe (o do gerente pede `--repo` na primeira
vez). `--aprovar-plano` é o portão do modo supervisionado: o humano grava a
aprovação no próprio Goal (o portão é do orquestrador, e não do escopo
governado) e o laço segue. `--status` e `--rastro` (o rastro de cada
critério, orquestrador/rastro.py) só leem. O estado de cada Goal (área de trabalho, streams das sessões, patches e a trava do git)
fica em `<pasta do banco>/orquestrar/<goal>/`, com a trava que deixa uma só
execução conduzir o Goal (`orquestrador/trava_do_goal.py`); o `--status` e o
`--rastro` não a pedem.

Sai com 0 quando o Goal fecha (ou no status), com 3 quando o laço para num
portão que espera o humano ou o orçamento, quando outra execução conduz o
Goal (parada `ocupado`) ou quando o Goal foi conduzido antes da ontologia 2.0
(só leitura: a mensagem diz que `--status` e `--rastro` seguem valendo, e nada
é gravado), e com 1 na falha.
"""

import argparse
from collections.abc import Callable
from dataclasses import dataclass
import getpass
from pathlib import Path
import sqlite3
import threading

from graphow.api.console import EscritorConsole
from graphow.kernel.write_kernel import WriteKernel
from graphow.orquestrador.conferencia_na_leitura import LeituraPorGoal
from graphow.orquestrador.contexto_do_laco import DependenciasDoLaco, MotivoDaParada, OpcoesDoLaco, Parada
from graphow.orquestrador.esquemas import PAPEIS
from graphow.orquestrador.laco import Orquestrador, PedidoInvalido
from graphow.orquestrador.leitura_do_goal import ler_estado
from graphow.orquestrador.modelo_da_fatia import CHAVE_DO_MODELO_DA_CORRECAO
from graphow.orquestrador.modelo_do_goal import MODOS
from graphow.orquestrador.nos_do_goal import e_de_antes_da_ontologia, mensagem_do_goal_de_antes
from graphow.orquestrador.rastro import formatar_rastro, ler_rastro
from graphow.orquestrador.pedidos_do_humano import (
    PEDIDO_CANCELAR,
    PEDIDO_DESCARTAR_ACHADO,
    PEDIDO_MAIS_CICLOS,
    PEDIDO_RECUSAR_PLANO,
    PEDIDO_REFAZER_ACEITE,
    PEDIDO_RETIRAR_CRITERIO,
    NovoPedido,
    PedidoRecusado,
)
from graphow.orquestrador.sessoes_de_papel import MODO_DE_PERMISSAO_PADRAO, modelo_padrao
from graphow.orquestrador.status import formatar_status
from graphow.orquestrador.trava_do_goal import GoalOcupado
from graphow.sessoes.sessao_claude import ExecutorDeSessao
from graphow.storage.telemetria_de_sessoes import RepositorioTelemetria

CODIGO_FECHADO: int = 0
CODIGO_FALHA: int = 1
CODIGO_PARADO: int = 3
SEGUNDOS_POR_MINUTO: float = 60.0
PASTA_DO_ESTADO: str = "orquestrar"
AJUDA_DO_PROJETO: str = (
    "Projeto: o Goal novo mora no Projeto do repositorio (a raiz do git de --repo, com o worktree no repositorio "
    "principal). Acha o Projeto cuja propriedade `repositorio` e a raiz; senao o ambiente que o hook criou para a "
    "pasta, que a primeira escrita adota gravando `repositorio`; senao nasce `proj-<pasta>`. A variavel de ambiente "
    "GRAPHOW_PROJETO=<id> declara um Projeto que ja existe e vence a busca; um id que nao existe para com erro."
)


def registrar_comando_de_orquestrar(
    subparsers: argparse._SubParsersAction,
    parser_base: argparse.ArgumentParser,
) -> None:
    """Registra `graphow orquestrar` e as opções dele."""
    parser = subparsers.add_parser(
        "orquestrar",
        parents=[parser_base],
        help="Planeja, executa, verifica e fecha um Goal num laco em codigo, com sessoes claude -p por papel",
    )
    alvo = parser.add_mutually_exclusive_group(required=True)
    alvo.add_argument("--spec", help="Spec em Markdown (pedido, perguntas e respostas): cria o Goal e roda")
    alvo.add_argument("--goal", help="ID de um Goal que ja existe (do gerente ou de uma chamada anterior): roda ou retoma")
    acao = parser.add_mutually_exclusive_group()
    acao.add_argument("--status", action="store_true", help="So mostra onde o Goal esta e quanto as sessoes custaram")
    acao.add_argument("--rastro", action="store_true",
                      help="So mostra, por criterio, os testes, as fatias, a verificacao que o atestou e os achados")
    acao.add_argument("--aprovar-plano", action="store_true", help="Aprova o plano do Goal (portao do humano) e segue")
    _registrar_pedidos_do_humano(acao, parser)
    _registrar_opcoes_do_git(parser)
    parser.add_argument("--modo", choices=MODOS, default=None, help="supervisionado ou autonomo; fica gravado no Goal (sem ele, vale o modo do Projeto, a conversao da governanca antiga ou supervisionado)")
    parser.add_argument("--orcamento-usd", type=float, default=None, help="Teto de custo do Goal em dolares (padrao: 30)")
    parser.add_argument("--ciclos-de-correcao", type=_inteiro_de_no_minimo(0), default=None,
                        help="Ciclos de correcao por marco (padrao: 2); fica gravado no Goal")
    _registrar_modelos(parser)
    parser.add_argument("--permissao", default=MODO_DE_PERMISSAO_PADRAO, help="Modo de permissao das sessoes (padrao: bypassPermissions)")
    parser.add_argument("--tempo-limite", type=float, default=60.0, help="Minutos por sessao de agente (padrao: 60)")
    parser.add_argument("--tempo-limite-suite", type=float, default=30.0, help="Minutos para a suite do projeto (padrao: 30)")
    parser.add_argument("--autor", default="", help="Quem aprova o plano (padrao: o usuario do sistema)")


def _registrar_pedidos_do_humano(acao: argparse._MutuallyExclusiveGroup, parser: argparse.ArgumentParser) -> None:
    """As saidas do humano do Goal parado, cada uma com o motivo dele (orquestrador/pedidos_do_humano.py)."""
    acao.add_argument("--descartar-achado", metavar="ID", default="", help="O humano aceita o Achado bloqueante (pede --motivo) e segue")
    acao.add_argument("--mais-ciclos", metavar="N", type=_inteiro_de_no_minimo(1), default=0, help="Da N ciclos de correcao ao marco atual (pede --motivo)")
    acao.add_argument("--cancelar", action="store_true", help="Cancela o Goal (pede --motivo); o laco nao o conduz mais")
    acao.add_argument("--recusar-plano", action="store_true", help="Recusa o plano antes de qualquer fatia (pede --motivo): o planejador o refaz")
    acao.add_argument("--refazer-aceite", metavar="CRITERIO", default="", help="O autor de aceite refaz os testes do criterio (pede --motivo)")
    acao.add_argument("--retirar-criterio", metavar="CRITERIO", default="",
                      help="Tira o criterio da conta do fechamento (pede --motivo): a unica saida para fechar com ele reprovado")
    parser.add_argument("--motivo", default="", help="Por que o humano pede (obrigatorio nos pedidos: descartar, ciclos, cancelar, recusar, refazer, retirar)")


def _registrar_opcoes_do_git(parser: argparse.ArgumentParser) -> None:
    """Onde o Goal trabalha: o repositório, a branch, a base e a área; o rodapé da ajuda diz a que Projeto ele pertence."""
    parser.epilog = AJUDA_DO_PROJETO
    parser.add_argument("--repo", default="", help="Repositorio git do trabalho (padrao: o diretorio atual)")
    parser.add_argument("--ramo", default="", help="Branch do Goal (padrao: graphow/<slug>)")
    parser.add_argument("--base", default="", help="Branch base (padrao: a branch atual do repositorio)")
    parser.add_argument("--area", default="", help="Pasta do clone do Goal (padrao: na pasta de estado do Goal)")
    parser.add_argument(
        "--adotar-ramo", action="store_true",
        help="Aceita a branch do Goal que ja existe mesmo com commits que nao sao do Goal (sem isso, recusa)",
    )


@dataclass(frozen=True)
class AmbienteDoOrquestrar:
    """O que a CLI já abriu: o kernel, a conexão do banco e a trava dela, o console e onde o banco mora."""

    kernel: WriteKernel
    conexao: sqlite3.Connection
    console: EscritorConsole
    pasta_do_banco: Path
    executor: ExecutorDeSessao | None = None
    trava: "threading.RLock | None" = None


def executar_orquestrar(argumentos: argparse.Namespace, ambiente: AmbienteDoOrquestrar) -> int:
    """Executa a ação pedida e devolve o código de saída."""
    telemetria = RepositorioTelemetria(ambiente.conexao, trava=ambiente.trava)
    if argumentos.status or argumentos.rastro:
        return _status(argumentos, ambiente, telemetria)
    if argumentos.goal and e_de_antes_da_ontologia(ambiente.kernel.obter_view(), argumentos.goal):
        ambiente.console.escrever_linha(mensagem_do_goal_de_antes(argumentos.goal))
        return CODIGO_PARADO
    orquestrador = Orquestrador(_dependencias(argumentos, ambiente, telemetria))
    opcoes = _opcoes(argumentos)
    repositorio = Path(argumentos.repo).expanduser() if argumentos.repo else Path.cwd()
    try:
        if argumentos.aprovar_plano:
            _exigir_goal(argumentos)
            ambiente.console.escrever_linha(orquestrador.aprovar_plano(argumentos.goal, argumentos.autor or getpass.getuser()))
        pedido = _pedido_do_humano(argumentos)
        if pedido is not None:
            _exigir_goal(argumentos)
            ambiente.console.escrever_linha(orquestrador.pedir(argumentos.goal, pedido))
        if argumentos.spec:
            parada = orquestrador.iniciar_da_spec(Path(argumentos.spec).expanduser(), repositorio, opcoes)
        else:
            parada = orquestrador.rodar(argumentos.goal, opcoes, repositorio if argumentos.repo else None)
    except (PedidoInvalido, PedidoRecusado) as erro:
        ambiente.console.escrever_linha(erro.formatar_para_llm())
        return CODIGO_FALHA
    except GoalOcupado as ocupado:
        parada = Parada(argumentos.goal, MotivoDaParada.OCUPADO, ocupado.mensagem)
    return _relatar(parada, ambiente, telemetria)


def _registrar_modelos(parser: argparse.ArgumentParser) -> None:
    """Um `--modelo-<papel>` por papel e o `--modelo-correcao` da fatia que corrige um bloqueante."""
    for papel in PAPEIS:
        parser.add_argument(f"--modelo-{papel}", default=modelo_padrao(papel), help=f"Modelo do {papel} (padrao: {modelo_padrao(papel)})")
    chave = CHAVE_DO_MODELO_DA_CORRECAO
    parser.add_argument(f"--modelo-{chave}", default=modelo_padrao(chave),
                        help=f"Modelo da fatia que corrige um bloqueante (padrao: {modelo_padrao(chave)})")


def modelos_da_chamada(argumentos: argparse.Namespace) -> dict[str, str]:
    """Os modelos das opções `--modelo-*`: um por papel e o da fatia de correção."""
    return {chave: getattr(argumentos, f"modelo_{chave}") for chave in (*PAPEIS, CHAVE_DO_MODELO_DA_CORRECAO)}


def _dependencias(argumentos: argparse.Namespace, ambiente: AmbienteDoOrquestrar, telemetria: RepositorioTelemetria) -> DependenciasDoLaco:
    """As dependências do laço a partir das opções da chamada."""
    return DependenciasDoLaco(
        kernel=ambiente.kernel,
        executor=ambiente.executor or ExecutorDeSessao(),
        telemetria=telemetria,
        pasta_de_estado=ambiente.pasta_do_banco / PASTA_DO_ESTADO,
        modelos=modelos_da_chamada(argumentos),
        modo_de_permissao=argumentos.permissao,
        tempo_limite_da_sessao_s=argumentos.tempo_limite * SEGUNDOS_POR_MINUTO,
        escrever_linha=ambiente.console.escrever_linha,
    )


def _inteiro_de_no_minimo(minimo: int) -> Callable[[str], int]:
    """O tipo do argparse para um inteiro de pelo menos `minimo` (os ciclos negativos tirariam ciclos do marco)."""
    def converter(texto: str) -> int:
        try:
            valor = int(texto)
        except ValueError as erro:
            raise argparse.ArgumentTypeError(f"'{texto}' nao e um inteiro") from erro
        if valor < minimo:
            raise argparse.ArgumentTypeError(f"precisa ser {minimo} ou mais, e veio {valor}")
        return valor
    return converter


def _opcoes(argumentos: argparse.Namespace) -> OpcoesDoLaco:
    """O que a chamada pede para o laço."""
    return OpcoesDoLaco(
        modo=argumentos.modo,
        ramo=argumentos.ramo,
        base=argumentos.base,
        orcamento_usd=argumentos.orcamento_usd,
        area=Path(argumentos.area).expanduser() if argumentos.area else None,
        tempo_limite_da_suite_s=argumentos.tempo_limite_suite * SEGUNDOS_POR_MINUTO,
        adotar_ramo=argumentos.adotar_ramo,
        ciclos_de_correcao=argumentos.ciclos_de_correcao,
    )


def _pedido_do_humano(argumentos: argparse.Namespace) -> NovoPedido | None:
    """O pedido do humano que a chamada faz, quando faz."""
    por = argumentos.autor or getpass.getuser()
    if argumentos.descartar_achado:
        return NovoPedido(PEDIDO_DESCARTAR_ACHADO, argumentos.motivo, por, alvo=argumentos.descartar_achado)
    if argumentos.mais_ciclos:
        return NovoPedido(PEDIDO_MAIS_CICLOS, argumentos.motivo, por, ciclos=argumentos.mais_ciclos)
    if argumentos.refazer_aceite:
        return NovoPedido(PEDIDO_REFAZER_ACEITE, argumentos.motivo, por, alvo=argumentos.refazer_aceite.upper())
    if argumentos.recusar_plano:
        return NovoPedido(PEDIDO_RECUSAR_PLANO, argumentos.motivo, por)
    if argumentos.retirar_criterio:
        return NovoPedido(PEDIDO_RETIRAR_CRITERIO, argumentos.motivo, por, alvo=argumentos.retirar_criterio.upper())
    return NovoPedido(PEDIDO_CANCELAR, argumentos.motivo, por) if argumentos.cancelar else None


def _exigir_goal(argumentos: argparse.Namespace) -> None:
    """`--status` e `--aprovar-plano` falam de um Goal que já existe."""
    if not argumentos.goal:
        raise PedidoInvalido("esta acao pede --goal <id>", {})


def _status(argumentos: argparse.Namespace, ambiente: AmbienteDoOrquestrar, telemetria: RepositorioTelemetria) -> int:
    """Imprime o status do Goal, ou o rastro de cada critério com `--rastro`."""
    acao = "--rastro" if argumentos.rastro else "--status"
    if not argumentos.goal:
        ambiente.console.escrever_linha(f"ERRO: {acao} pede --goal <id>")
        return CODIGO_FALHA
    view = ambiente.kernel.obter_view()
    estado = ler_estado(view, argumentos.goal)
    if estado is None:
        ambiente.console.escrever_linha(f"ERRO: Goal '{argumentos.goal}' nao encontrado")
        return CODIGO_FALHA
    linhas = (formatar_rastro(ler_rastro(view, estado, LeituraPorGoal(view))) if argumentos.rastro
              else formatar_status(estado, telemetria.listar(argumentos.goal), view))
    for linha in linhas:
        ambiente.console.escrever_linha(linha)
    return CODIGO_FECHADO


def _relatar(parada: Parada, ambiente: AmbienteDoOrquestrar, telemetria: RepositorioTelemetria) -> int:
    """A parada e o status do Goal; o código diz se fechou, parou num portão ou falhou."""
    ambiente.console.escrever_linha(f"Parada: {parada.motivo.value}")
    ambiente.console.escrever_linha(parada.mensagem)
    view = ambiente.kernel.obter_view()
    estado = ler_estado(view, parada.id_goal)
    if estado is not None:
        for linha in formatar_status(estado, telemetria.listar(parada.id_goal), view):
            ambiente.console.escrever_linha(linha)
    if parada.fechou:
        return CODIGO_FECHADO
    return CODIGO_FALHA if parada.motivo == MotivoDaParada.FALHA else CODIGO_PARADO
