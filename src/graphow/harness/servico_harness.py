"""Serviço que liga os hooks do ambiente à telemetria e, se ela existir, à Sessao do grafo.

O hook não cria nó. O SessionStart abre a linha da sessão do humano na telemetria
e o SessionEnd a fecha com o consumo lido da transcrição; a Sessao do grafo, que
nasce na primeira escrita de memória, só muda de status, e só se já existe: o
`concluida` no fim e a volta a `ativa` no início de uma sessão retomada. Sem a
Sessao no grafo, o disparo não grava evento algum.
"""

from dataclasses import dataclass, field
from enum import Enum
import os
from pathlib import Path

from graphow.core.repositorio import localizar_raiz_do_repositorio, texto_da_raiz
from graphow.core.models import NoGrafo
from graphow.core.types import StatusSessao, TipoNo
from graphow.harness.entrada_hook import MODELO_DESCONHECIDO
from graphow.harness.hook_adapter import HookHarnessAdapter
from graphow.harness.identidade_harness import IdentidadeHarness
from graphow.harness.interfaces import AdaptadorDeHarness
from graphow.harness.telemetria_do_humano import SessaoDoHook, abrir_linha, fechar_linha
from graphow.harness.transcricao import LeituraDaTranscricao
from graphow.kernel.write_kernel import WriteKernel
from graphow.storage.telemetria_de_sessoes import RepositorioTelemetria


class FaseDoHarness(str, Enum):
    """Os dois momentos do ciclo de vida que o ambiente comunica: o SessionStart e o SessionEnd."""

    INICIO = "inicio"
    FIM = "fim"


@dataclass(frozen=True)
class PedidoDeCicloDeVida:
    """O que o hook informa em cada disparo.

    `diretorio_de_trabalho` é de onde o hook rodou: a raiz do repositório dele vai
    para a telemetria. `leitura` é a transcrição, lida só no fim. `resumo` é o que
    alguém declara sobre a sessão e vai para a Sessao do grafo, se ela existe.
    """

    fase: FaseDoHarness
    id_sessao: str
    modelo: str = MODELO_DESCONHECIDO
    resumo: str = ""
    ramo_id: str = "main"
    diretorio_de_trabalho: str = ""
    leitura: LeituraDaTranscricao = field(default_factory=LeituraDaTranscricao)


@dataclass(frozen=True)
class ResultadoCicloDeVida:
    """Recibo do que o serviço fez: se deu certo, a raiz do repositório e se havia Sessao no grafo."""

    sucesso: bool
    mensagem: str
    repositorio: str = ""
    sessao_no_grafo: bool = False


class ServicoHarness:
    """Traduz cada disparo do hook em telemetria e, quando a Sessao já existe, em troca de status."""

    def __init__(
        self,
        kernel: WriteKernel,
        telemetria: RepositorioTelemetria,
        *,
        identidade: IdentidadeHarness | None = None,
        adaptador: AdaptadorDeHarness | None = None,
    ) -> None:
        self._kernel: WriteKernel = kernel
        self._telemetria: RepositorioTelemetria = telemetria
        self._adaptador: AdaptadorDeHarness = adaptador or HookHarnessAdapter(kernel, identidade)

    def registrar(self, pedido: PedidoDeCicloDeVida) -> ResultadoCicloDeVida:
        """Abre ou fecha a linha da telemetria e acerta o status da Sessao, se ela existe."""
        diretorio = Path(pedido.diretorio_de_trabalho) if pedido.diretorio_de_trabalho.strip() else Path(os.getcwd())
        sessao = SessaoDoHook(
            id=pedido.id_sessao,
            repositorio=texto_da_raiz(localizar_raiz_do_repositorio(diretorio)),
            modelo=pedido.modelo,
        )
        existe = self._sessao_do_grafo(pedido) is not None
        if pedido.fase == FaseDoHarness.INICIO:
            abrir_linha(self._telemetria, sessao)
            sucesso = self._reabrir_se_encerrada(pedido) if existe else True
        else:
            fechar_linha(self._telemetria, sessao, pedido.leitura)
            sucesso = self._concluir_se_aberta(pedido) if existe else True
        mensagem = f"sessao {pedido.id_sessao}: telemetria {'aberta' if pedido.fase == FaseDoHarness.INICIO else 'fechada'}"
        return ResultadoCicloDeVida(sucesso, mensagem, sessao.repositorio, sessao_no_grafo=existe)

    def _reabrir_se_encerrada(self, pedido: PedidoDeCicloDeVida) -> bool:
        """O ambiente retoma sessões que o hook de fim já encerrou; o status volta a dizer a verdade.

        Sem isto a sessão retomada seguia `concluida` enquanto o agente
        trabalhava nela, e o painel a mostrava fechada com o fechamento parado.
        """
        if self._status_da_sessao(pedido) != StatusSessao.CONCLUIDA.value:
            return True
        return self._adaptador.registrar_reabertura_sessao(pedido.id_sessao)

    def _concluir_se_aberta(self, pedido: PedidoDeCicloDeVida) -> bool:
        """Conclui a Sessao que não está concluída; a que já está só recebe o resumo, se alguém o declarou."""
        if self._status_da_sessao(pedido) == StatusSessao.CONCLUIDA.value and not pedido.resumo:
            return True
        return self._adaptador.registrar_fim_sessao(pedido.id_sessao, pedido.resumo)

    def _sessao_do_grafo(self, pedido: PedidoDeCicloDeVida) -> NoGrafo | None:
        """A Sessao que a sessão do hook já gravou no grafo; None se ainda não gravou."""
        no = self._kernel.obter_view(pedido.ramo_id).obter_no(pedido.id_sessao)
        return no if no is not None and no.tipo == TipoNo.SESSAO else None

    def _status_da_sessao(self, pedido: PedidoDeCicloDeVida) -> str:
        """O status que a Sessao do grafo tem hoje."""
        sessao = self._sessao_do_grafo(pedido)
        return "" if sessao is None else str(sessao.obter_propriedade("status", StatusSessao.ATIVA.value))
