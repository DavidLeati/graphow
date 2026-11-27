"""O orquestrador grava a raiz do repositório no Projeto do hook (papel `sistema`) que ainda não a diz, uma vez, e em mais nenhum."""

from collections.abc import Sequence

from graphow.core.types import PapelAutor
from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.kernel.patch_models import ItemPatch, OperacaoPatch
from graphow.kernel.write_kernel import ResultadoSubmissao, WriteKernel
from tests.apoio_do_livro import CONDUCAO, gravar_legado, lote_do_goal, lote_do_projeto, submeter as submeter_lote


def _repositorio(id_projeto: str, texto: str) -> ItemPatch:
    """Escreve a propriedade `repositorio` do Projeto."""
    return ItemPatch(OperacaoPatch.REPLACE, f"/nos/{id_projeto}/propriedades/repositorio", texto)


def _submeter(kernel: WriteKernel, operacoes: Sequence[ItemPatch], papel: PapelAutor = PapelAutor.ORQUESTRADOR) -> ResultadoSubmissao:
    """Um lote sob o papel dado; o do orquestrador diz o Goal que conduz."""
    return submeter_lote(kernel, operacoes, papel)


def _kernel_com_ambiente_do_hook(*projetos: str) -> WriteKernel:
    """Os Projetos dados, criados pelo hook (papel `sistema`), cada um sem `repositorio`.

    O hook já não cria nó: o Projeto dele entra como evento, do jeito que o banco do dono o guarda.
    """
    kernel = montar_kernel_em_memoria()
    gravar_legado(kernel, [item for id_projeto in projetos for item in lote_do_projeto(id_projeto)], PapelAutor.SISTEMA)
    return kernel


def _goal_no_projeto(id_projeto: str, *extras: ItemPatch) -> list[ItemPatch]:
    """O Goal conduzido, pendurado no Projeto por `contem`, mais o que o lote acrescenta."""
    return [*lote_do_goal(projeto=id_projeto, **CONDUCAO), *extras]


def test_orquestrador_grava_o_repositorio_no_projeto_do_hook_que_contem_o_goal_nominal() -> None:
    """A primeira escrita no repositório adota o ambiente do hook: a propriedade vai no mesmo lote do Goal."""
    kernel = _kernel_com_ambiente_do_hook("proj-app")

    recibo = _submeter(kernel, _goal_no_projeto("proj-app", _repositorio("proj-app", "C:/dev/app")))

    assert recibo.sucesso, recibo.mensagem
    assert kernel.obter_view().obter_no("proj-app").obter_propriedade("repositorio") == "C:/dev/app"


def test_orquestrador_nao_troca_o_repositorio_que_o_projeto_ja_diz_edge_case() -> None:
    """Caso de borda: com `repositorio` gravado, a propriedade é de quem a gravou, e o laço não a reescreve."""
    kernel = _kernel_com_ambiente_do_hook("proj-app")
    assert _submeter(kernel, [_repositorio("proj-app", "C:/dev/app")], PapelAutor.HUMANO).sucesso

    recibo = _submeter(kernel, _goal_no_projeto("proj-app", _repositorio("proj-app", "C:/dev/outro")))

    assert not recibo.sucesso and "proj-app" in recibo.mensagem


def test_orquestrador_nao_grava_o_repositorio_de_projeto_fora_do_goal_edge_case() -> None:
    """Caso de borda: o Projeto de outro repositório, que não contém o Goal do lote, fica como está."""
    kernel = _kernel_com_ambiente_do_hook("proj-app", "proj-outro")

    recibo = _submeter(kernel, _goal_no_projeto("proj-app", _repositorio("proj-outro", "C:/dev/outro")))

    assert not recibo.sucesso and "proj-outro" in recibo.mensagem


def test_orquestrador_nao_grava_o_repositorio_no_projeto_do_humano_edge_case() -> None:
    """Caso de borda: o Projeto do humano, mesmo sem `repositorio` e com o Goal dentro, não ganha a raiz; só o do hook (`sistema`) a ganha."""
    kernel = montar_kernel_em_memoria()
    assert _submeter(kernel, list(lote_do_projeto("proj-app")), PapelAutor.HUMANO).sucesso

    recibo = _submeter(kernel, _goal_no_projeto("proj-app", _repositorio("proj-app", "C:/dev/app")))

    assert not recibo.sucesso and "proj-app" in recibo.mensagem
    assert kernel.obter_view().obter_no("proj-app").obter_propriedade("repositorio") is None
