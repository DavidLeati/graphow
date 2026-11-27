"""Testes de quem criou o Projeto: o papel `sistema` marca o que nasceu do hook."""

from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.kernel.write_kernel import WriteKernel
from tests.apoio_do_livro import gravar_legado
from graphow.projection.ambito import eh_ambiente_do_hook, nasceu_do_hook


def _no(id_no: str, tipo: TipoNo, rotulo: str) -> ItemPatch:
    """Operação de criação de nó."""
    return ItemPatch(op=OperacaoPatch.ADD, path=f"/nos/{id_no}", value={"id": id_no, "tipo": tipo.value, "rotulo": rotulo})


def _contem(origem: str, destino: str) -> ItemPatch:
    """Operação de criação da aresta de contenção."""
    id_aresta = f"contem-{origem}-{destino}"
    return ItemPatch(
        op=OperacaoPatch.ADD,
        path=f"/arestas/{id_aresta}",
        value={"id": id_aresta, "origem_id": origem, "destino_id": destino, "tipo": TipoAresta.CONTEM.value},
    )


def _submeter(kernel: WriteKernel, papel: PapelAutor, operacoes: list[ItemPatch]) -> None:
    """Grava o lote sob o papel dado, exigindo que o portão o aceite."""
    autor = "harness" if papel == PapelAutor.SISTEMA else "david"
    dados = DadosPropostaPatch(autor=autor, papel=papel, operacoes=operacoes, justificativa="teste")
    assert kernel.submeter_patch(PropostaPatch.criar(dados)).sucesso


def _grafo_com_o_projeto_do_humano_e_o_do_hook() -> WriteKernel:
    """Um Projeto de trabalho do humano e o ambiente que o hook criou para o repositório."""
    kernel = montar_kernel_em_memoria()
    _submeter(kernel, PapelAutor.HUMANO, [_no("proj-trabalho", TipoNo.PROJETO, "Trabalho"), _no("goal-eng", TipoNo.GOAL, "Engenharia"), _contem("proj-trabalho", "goal-eng")])
    gravar_legado(
        kernel,
        [_no("proj-repo", TipoNo.PROJETO, "repo"), _no("setor-repo-memoria", TipoNo.SETOR, "Memoria"), _contem("proj-repo", "setor-repo-memoria")],
        PapelAutor.SISTEMA,
        autor="harness",
    )
    return kernel


def test_o_projeto_que_o_hook_criou_e_ambiente_e_o_do_humano_e_trabalho_nominal() -> None:
    """A proveniência separa os dois: só o harness escreve como `sistema`."""
    view = _grafo_com_o_projeto_do_humano_e_o_do_hook().obter_view()

    assert eh_ambiente_do_hook(view.obter_no("proj-repo")) is True
    assert eh_ambiente_do_hook(view.obter_no("proj-trabalho")) is False


def test_setor_do_hook_nasceu_do_hook_mas_nao_e_ambiente_edge_case() -> None:
    """Caso de borda: o ambiente é o Projeto; o Setor `Memoria` nasceu do hook sem ser raiz."""
    setor = _grafo_com_o_projeto_do_humano_e_o_do_hook().obter_view().obter_no("setor-repo-memoria")

    assert nasceu_do_hook(setor) is True
    assert eh_ambiente_do_hook(setor) is False
