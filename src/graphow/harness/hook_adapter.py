"""Adaptador de ciclo de vida via hooks de harness (ex: Claude Code / IDE)."""

from graphow.core.types import StatusSessao
from graphow.harness.identidade_harness import IdentidadeHarness
from graphow.harness.interfaces import AdaptadorDeHarness
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.kernel.write_kernel import WriteKernel


class HookHarnessAdapter(AdaptadorDeHarness):
    """Traduz o início e o fim de uma sessão em duas escritas de status, sobre a Sessao que já existe."""

    def __init__(self, kernel: WriteKernel, identidade: IdentidadeHarness | None = None) -> None:
        self._kernel: WriteKernel = kernel
        self._identidade: IdentidadeHarness = identidade or IdentidadeHarness()

    def registrar_fim_sessao(self, id_sessao: str, resumo: str = "") -> bool:
        """Conclui a sessão e, só quando alguém o declarou, grava o resumo.

        O hook de fim não traz resumo algum: gravar o vazio apagava o que o
        humano tinha escrito no painel, e gravar o `reason` do payload deixou
        dezesseis sessões resumidas como `other`.
        """
        operacoes = [_trocar_status(id_sessao, StatusSessao.CONCLUIDA)]
        if resumo:
            operacoes.append(
                ItemPatch(op=OperacaoPatch.REPLACE, path=f"/nos/{id_sessao}/propriedades/resumo", value=resumo)
            )
        return self._submeter(tuple(operacoes), "Fechamento de sessão via Hook")

    def registrar_reabertura_sessao(self, id_sessao: str) -> bool:
        """Devolve a sessão a `ativa`: o ambiente retoma sessões que o fim já encerrou."""
        return self._submeter((_trocar_status(id_sessao, StatusSessao.ATIVA),), "Retomada de sessão via Hook")

    def _submeter(self, operacoes: tuple[ItemPatch, ...], justificativa: str) -> bool:
        """Submete o lote sob a identidade fixada na configuração do harness."""
        dados = DadosPropostaPatch(
            autor=self._identidade.autor,
            papel=self._identidade.papel,
            operacoes=operacoes,
            justificativa=justificativa,
        )
        return self._kernel.submeter_patch(PropostaPatch.criar(dados)).sucesso


def _trocar_status(id_sessao: str, status: StatusSessao) -> ItemPatch:
    """A escrita do status da Sessao."""
    return ItemPatch(op=OperacaoPatch.REPLACE, path=f"/nos/{id_sessao}/propriedades/status", value=status.value)
