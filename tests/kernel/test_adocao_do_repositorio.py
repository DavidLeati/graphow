"""O orquestrador grava a raiz do repositório no Projeto do hook (papel `sistema`) que ainda não a diz, uma vez, e em mais nenhum."""

from collections.abc import Sequence
from typing import Any

from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.kernel.papel_do_orquestrador import sessao_do_goal
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.kernel.write_kernel import ResultadoSubmissao, WriteKernel

SESSAO: str = sessao_do_goal("goal")


def _no(id_no: str, tipo: TipoNo, propriedades: dict[str, Any] | None = None) -> ItemPatch:
    """Cria um nó com as propriedades dadas."""
    valor = {"id": id_no, "tipo": tipo.value, "rotulo": id_no, "propriedades": propriedades or {}}
    return ItemPatch(OperacaoPatch.ADD, f"/nos/{id_no}", valor)


def _aresta(origem: str, destino: str, tipo: TipoAresta) -> ItemPatch:
    """Cria a aresta tipada entre os dois nós."""
    id_aresta = f"{tipo.value}-{origem}-{destino}"
    valor = {"id": id_aresta, "origem_id": origem, "destino_id": destino, "tipo": tipo.value}
    return ItemPatch(OperacaoPatch.ADD, f"/arestas/{id_aresta}", valor)


def _repositorio(id_projeto: str, texto: str) -> ItemPatch:
    """Escreve a propriedade `repositorio` do Projeto."""
    return ItemPatch(OperacaoPatch.REPLACE, f"/nos/{id_projeto}/propriedades/repositorio", texto)


def _submeter(kernel: WriteKernel, operacoes: Sequence[ItemPatch], papel: PapelAutor = PapelAutor.ORQUESTRADOR) -> ResultadoSubmissao:
    """Um lote sob o papel dado; o do orquestrador diz o Goal que conduz."""
    conduzido = "goal" if papel == PapelAutor.ORQUESTRADOR else None
    dados = DadosPropostaPatch(autor="quem", papel=papel, operacoes=tuple(operacoes), justificativa="teste", goal_conduzido=conduzido)
    return kernel.submeter_patch(PropostaPatch.criar(dados))


def _kernel_com_ambiente_do_hook(*projetos: str) -> WriteKernel:
    """Os Projetos dados, criados pelo hook (papel `sistema`), cada um sem `repositorio`."""
    kernel = montar_kernel_em_memoria()
    assert _submeter(kernel, [_no(id_projeto, TipoNo.PROJETO) for id_projeto in projetos], PapelAutor.SISTEMA).sucesso
    return kernel


def _goal_no_projeto(id_projeto: str, *extras: ItemPatch) -> list[ItemPatch]:
    """O Goal conduzido, a Sessao dele e o Setor, pendurados no Projeto, mais o que o lote acrescenta."""
    return [
        _no("setor", TipoNo.SETOR), _aresta(id_projeto, "setor", TipoAresta.CONTEM),
        _no(SESSAO, TipoNo.SESSAO, {"status": "ativa"}), _aresta("setor", SESSAO, TipoAresta.CONTEM),
        _no("goal", TipoNo.GOAL, {"orquestracao": {"modo": "autonomo"}}), _aresta(SESSAO, "goal", TipoAresta.PRODUZ),
        *extras,
    ]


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
    assert _submeter(kernel, [_no("proj-app", TipoNo.PROJETO)], PapelAutor.HUMANO).sucesso

    recibo = _submeter(kernel, _goal_no_projeto("proj-app", _repositorio("proj-app", "C:/dev/app")))

    assert not recibo.sucesso and "proj-app" in recibo.mensagem
    assert kernel.obter_view().obter_no("proj-app").obter_propriedade("repositorio") is None
