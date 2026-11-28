"""O que cada passo do laço recebe: o Goal, a configuração, as sessões, o orçamento e onde gravar.

As opções vêm da linha de comando; as dependências (kernel, executor de
sessão, telemetria e a pasta de estado) vêm de quem monta o laço, a CLI ou a
bancada. A parada diz por que o laço parou e o que falta para seguir.
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
import time

from graphow.core import aceite as a
from graphow.core.exceptions import GraphowError
from graphow.kernel.write_kernel import WriteKernel
from graphow.orquestrador import modelo_do_goal as m
from graphow.orquestrador.commit_do_pedido import commitar_so
from graphow.orquestrador.fora_do_codigo import fora_do_codigo
from graphow.orquestrador.git_do_goal import AreaDoGoal, GitDoGoal, commitar, sincronizar_ramo
from graphow.orquestrador.janela_do_humano import JanelaDoHumano
from graphow.orquestrador.leitura_do_goal import EstadoDoGoal, ler_estado
from graphow.orquestrador.livro_razao import LivroRazaoDoGoal
from graphow.orquestrador.sessoes_de_papel import MODO_DE_PERMISSAO_PADRAO, SessoesDePapel
from graphow.orquestrador.suite import TEMPO_LIMITE_DA_SUITE_S
from graphow.projection.projeto_do_repositorio import VARIAVEL_DO_PROJETO
from graphow.sessoes.pedido import TEMPO_LIMITE_PADRAO_S
from graphow.sessoes.sessao_claude import ExecutorDeSessao
from graphow.storage.telemetria_de_sessoes import RepositorioTelemetria

# Quantas falhas a fatia admite: a segunda a torna pendência. Dúvida não é falha.
MAXIMO_DE_FALHAS: int = 2
MAXIMO_DE_CICLOS_DE_CORRECAO: int = m.MAXIMO_DE_CICLOS_DE_CORRECAO
ORCAMENTO_PADRAO_USD: float = 30.0


class GoalInexistente(GraphowError):
    """O Goal pedido não está no livro-razão."""


class MotivoDaParada(str, Enum):
    """Por que o laço devolveu a palavra."""

    FECHADO = "fechado"
    CANCELADO = "cancelado"
    AGUARDANDO_APROVACAO = "aguardando_aprovacao"
    AGUARDANDO_RESPOSTA = "aguardando_resposta"
    PENDENCIA = "pendencia"
    ORCAMENTO = "orcamento"
    PRONTO_PARA_INTEGRAR = "pronto_para_integrar"
    CONFLITO_COM_A_BASE = "conflito_com_a_base"
    BLOQUEANTES_RESTANTES = "bloqueantes_restantes"
    LIMITE_DE_USO = "limite_de_uso"
    OCUPADO = "ocupado"
    SOMENTE_LEITURA = "somente_leitura"
    FALHA = "falha"


@dataclass(frozen=True)
class Parada:
    """O laço parou: em que Goal, por quê e o que fazer para seguir."""

    id_goal: str
    motivo: MotivoDaParada
    mensagem: str

    @property
    def fechou(self) -> bool:
        """O Goal fechou."""
        return self.motivo == MotivoDaParada.FECHADO


@dataclass(frozen=True)
class OpcoesDoLaco:
    """O que a chamada pede; None quer dizer "o que já está gravado no Goal, ou o padrão"."""

    modo: str | None = None
    ramo: str = ""
    base: str = ""
    orcamento_usd: float | None = None
    area: Path | None = None
    tempo_limite_da_suite_s: float = TEMPO_LIMITE_DA_SUITE_S
    adotar_ramo: bool = False
    ciclos_de_correcao: int | None = None
    projeto: str = ""

    @property
    def ambiente_do_projeto(self) -> Mapping[str, str] | None:
        """O ambiente que declara o Projeto do Goal, ou None para o que o processo tem.

        A bancada roda várias execuções em threads do mesmo processo: o id vai
        por argumento, porque `os.environ` seria uma corrida entre elas.
        """
        return {VARIAVEL_DO_PROJETO: self.projeto} if self.projeto else None

    def __post_init__(self) -> None:
        """Ciclos de correção negativos tirariam ciclos que o humano deu; zero é o mínimo."""
        if self.ciclos_de_correcao is not None and self.ciclos_de_correcao < 0:
            raise ValueError(f"ciclos_de_correcao nao pode ser negativo: {self.ciclos_de_correcao}")


def _nao_escrever(_linha: str) -> None:
    """O padrão de quem não mostra a linha do modo: a bancada e os testes."""


@dataclass(frozen=True)
class DependenciasDoLaco:
    """O que o laço usa e não decide: o grafo, as sessões, a telemetria e onde guardar o estado de cada Goal."""

    kernel: WriteKernel
    executor: ExecutorDeSessao
    telemetria: RepositorioTelemetria
    pasta_de_estado: Path
    modelos: Mapping[str, str] = field(default_factory=dict)
    modo_de_permissao: str = MODO_DE_PERMISSAO_PADRAO
    tempo_limite_da_sessao_s: float = TEMPO_LIMITE_PADRAO_S
    esperar: Callable[[float], None] = time.sleep
    escrever_linha: Callable[[str], None] = _nao_escrever


@dataclass(frozen=True)
class ContextoDoGoal:
    """Um Goal sendo conduzido: o livro-razão, a configuração gravada e as sessões dele."""

    livro: LivroRazaoDoGoal
    configuracao: m.ConfiguracaoDoGoal
    sessoes: SessoesDePapel
    telemetria: RepositorioTelemetria
    pasta: Path
    opcoes: OpcoesDoLaco

    @property
    def id_goal(self) -> str:
        """O Goal."""
        return self.livro.id_goal

    @property
    def area(self) -> Path:
        """O clone do Goal, onde as sessões trabalham."""
        return Path(self.configuracao.area)

    @property
    def area_do_goal(self) -> AreaDoGoal:
        """O clone, o repositório do humano, a branch e a base, juntos."""
        configuracao = self.configuracao
        return AreaDoGoal(Path(configuracao.repositorio), self.area, configuracao.ramo, configuracao.base)

    @property
    def janela(self) -> JanelaDoHumano:
        """A janela da foto do repositório do humano (orquestrador/janela_do_humano.py)."""
        return self.sessoes.janela

    def commitar(self, mensagem: str, *, vazio_permitido: bool = False, caminhos: Sequence[str] = ()) -> str:
        """O commit do orquestrador no clone (com `caminhos`, só deles), já levado à branch do Goal no repositório do humano.

        A janela da foto fecha antes: o orquestrador não mexe no repositório do humano com ela aberta."""
        self.janela.fechar()
        commit = (commitar_so(self.area, mensagem, caminhos, vazio_permitido=vazio_permitido) if caminhos
                  else commitar(self.area, mensagem, vazio_permitido=vazio_permitido))
        sincronizar_ramo(self.area_do_goal)
        self.registrar_ponta()
        return commit

    def commit_do_codigo(self) -> str:
        """O commit do código da área: o último que mudou algo além do documento do Goal e do arquivo de conhecimento."""
        return self.git.commit_do_codigo(*fora_do_codigo(self.configuracao.slug))

    def registrar_ponta(self) -> None:
        """A ponta da branch do Goal no livro-razão, quando o git andou desde a última gravada.

        É dela que o kernel lê se a verificação final vale para o commit atual.
        Os commits equivalentes que o rebase gravou (`equivalente_a`) ficam
        enquanto o commit do código for o mesmo.
        """
        ponta: dict[str, object] = {m.CAMPO_COMMIT: self.git.head(), m.CAMPO_COMMIT_DO_CODIGO: self.commit_do_codigo()}
        goal = self.livro.view().obter_no(self.id_goal)
        gravada = goal.obter_propriedade(m.CAMPO_PONTA_DO_RAMO) if goal is not None else None
        mesmo_codigo = isinstance(gravada, Mapping) and gravada.get(m.CAMPO_COMMIT_DO_CODIGO) == ponta[m.CAMPO_COMMIT_DO_CODIGO]
        if mesmo_codigo and isinstance(gravada, Mapping) and gravada.get(a.CAMPO_EQUIVALENTE_A):
            ponta[a.CAMPO_EQUIVALENTE_A] = gravada[a.CAMPO_EQUIVALENTE_A]
        if goal is not None and gravada != ponta:
            self.livro.gravar_ponta(ponta)

    @property
    def git(self) -> GitDoGoal:
        """O git da área."""
        return GitDoGoal(self.area)

    @property
    def banco_descartavel(self) -> Path:
        """O banco que a suíte e os hooks das sessões recebem, para não escreverem no do usuário."""
        return self.pasta / "descartavel.db"

    def estado(self) -> EstadoDoGoal:
        """O estado do Goal relido do livro-razão."""
        estado = ler_estado(self.livro.view(), self.id_goal)
        if estado is None:
            raise GoalInexistente("Goal nao encontrado no livro-razao", {"id_goal": self.id_goal})
        return estado

    def patch(self, nome: str) -> Path:
        """Onde guardar o que uma tentativa deixou fora de commit."""
        return self.pasta / "patches" / f"{nome}.patch"

    def gasto(self) -> float:
        """O custo conhecido das sessões do Goal até agora."""
        return self.telemetria.totais(self.id_goal).custo_usd

    def restante(self) -> float:
        """O que sobra do orçamento."""
        return self.configuracao.orcamento_usd - self.gasto()

    def sem_orcamento(self) -> Parada | None:
        """A parada por orçamento, quando ele acabou; None quando ainda dá para abrir sessão."""
        gasto = self.gasto()
        if gasto < self.configuracao.orcamento_usd:
            return None
        return Parada(
            self.id_goal,
            MotivoDaParada.ORCAMENTO,
            f"Orcamento do Goal esgotado: US$ {gasto:.2f} de US$ {self.configuracao.orcamento_usd:.2f}. "
            f"Para seguir, rode de novo com --orcamento-usd maior.",
        )
