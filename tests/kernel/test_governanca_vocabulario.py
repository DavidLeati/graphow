"""Vocabulário da governança: o tipo Governanca é do humano, que o cria, o edita e o remove."""

import pytest

from graphow.core.governanca import ID_GOVERNANCA_GLOBAL
from graphow.core.ontologia import ASSINATURA_DECLARADA, VERSAO_ONTOLOGIA, calcular_assinatura_da_ontologia
from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.kernel.write_kernel import ResultadoSubmissao, WriteKernel


def _no(id_no: str, tipo: TipoNo, **propriedades: str) -> ItemPatch:
    """Operação de criação de nó com rótulo igual ao id."""
    valor: dict[str, object] = {"id": id_no, "tipo": tipo.value, "rotulo": id_no}
    if propriedades:
        valor["propriedades"] = propriedades
    return ItemPatch(op=OperacaoPatch.ADD, path=f"/nos/{id_no}", value=valor)


def _aresta(origem: str, destino: str, tipo: TipoAresta) -> ItemPatch:
    """Operação de criação de aresta com id derivado das pontas."""
    id_aresta = f"{tipo.value}-{origem}-{destino}"
    return ItemPatch(
        op=OperacaoPatch.ADD,
        path=f"/arestas/{id_aresta}",
        value={"id": id_aresta, "origem_id": origem, "destino_id": destino, "tipo": tipo.value},
    )


def _submeter(kernel: WriteKernel, papel: PapelAutor, *operacoes: ItemPatch) -> ResultadoSubmissao:
    """Submete o lote sob o papel pedido."""
    autor = "david" if papel == PapelAutor.HUMANO else f"{papel.value}-1"
    dados = DadosPropostaPatch(autor=autor, papel=papel, operacoes=operacoes, justificativa="teste")
    return kernel.submeter_patch(PropostaPatch.criar(dados))


def _kernel(nivel: str = "estrito", *, com_governanca: bool = True) -> WriteKernel:
    """Kernel com Projeto -> Setor -> Sessao e, por padrão, o Governanca global já criado pelo humano."""
    kernel = montar_kernel_em_memoria()
    governanca = [_no(ID_GOVERNANCA_GLOBAL, TipoNo.GOVERNANCA)] if com_governanca else []
    recibo = _submeter(
        kernel,
        PapelAutor.HUMANO,
        _no("proj", TipoNo.PROJETO, nivel_autonomia=nivel),
        _no("setor", TipoNo.SETOR),
        _aresta("proj", "setor", TipoAresta.CONTEM),
        _no("sess", TipoNo.SESSAO),
        _aresta("setor", "sess", TipoAresta.CONTEM),
        *governanca,
    )
    assert recibo.sucesso, recibo.mensagem
    return kernel


def test_versao_e_assinatura_da_ontologia_nominal() -> None:
    """A 1.7.0 mantém o tipo e o papel da 1.3.0, e a assinatura declarada os confere."""
    assert VERSAO_ONTOLOGIA == "1.7.0"
    assert calcular_assinatura_da_ontologia() == ASSINATURA_DECLARADA


def test_vocabulario_novo_nominal() -> None:
    """Governanca e o árbitro seguem no vocabulário da ontologia, que o replay lê."""
    assert TipoNo.GOVERNANCA.value == "Governanca"
    assert PapelAutor.ARBITRO.value == "arbitro"


def test_humano_cria_governanca_sem_aresta_de_contencao_nominal() -> None:
    """Governanca é raiz como o Projeto: nasce sem pai e o lote passa."""
    kernel = montar_kernel_em_memoria()
    recibo = _submeter(kernel, PapelAutor.HUMANO, _no(ID_GOVERNANCA_GLOBAL, TipoNo.GOVERNANCA))
    assert recibo.sucesso, recibo.mensagem


def test_humano_edita_e_remove_governanca_nominal() -> None:
    """O meta-portão é do humano: ele segue podendo editar e remover."""
    kernel = _kernel()
    editar = ItemPatch(op=OperacaoPatch.REPLACE, path="/nos/governanca-global/rotulo", value="outro")
    assert _submeter(kernel, PapelAutor.HUMANO, editar).sucesso
    assert _submeter(kernel, PapelAutor.HUMANO, ItemPatch(op=OperacaoPatch.REMOVE, path="/nos/governanca-global")).sucesso


@pytest.mark.parametrize("tipo", list(TipoAresta))
def test_nenhuma_aresta_toca_governanca_edge_case(tipo: TipoAresta) -> None:
    """Como origem ou destino, qualquer aresta em Governanca é recusada, até ao humano."""
    papel = PapelAutor.HUMANO
    kernel = _kernel("ilimitado")
    for origem, destino in ((ID_GOVERNANCA_GLOBAL, "sess"), ("proj", ID_GOVERNANCA_GLOBAL), ("sess", ID_GOVERNANCA_GLOBAL)):
        recibo = _submeter(kernel, papel, _aresta(origem, destino, tipo))
        assert not recibo.sucesso, (origem, destino)


def test_aresta_em_governanca_diz_o_motivo_edge_case() -> None:
    """A recusa do SchemaGate nomeia o Governanca em vez de um par genérico."""
    kernel = _kernel()
    recibo = _submeter(kernel, PapelAutor.HUMANO, _aresta("proj", ID_GOVERNANCA_GLOBAL, TipoAresta.CONTEM))
    assert not recibo.sucesso
    assert "Governanca" in recibo.mensagem
