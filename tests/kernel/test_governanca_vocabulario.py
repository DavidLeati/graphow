"""O tipo Governanca é legado desde a ontologia 2.0.0: a escrita não o cria, e o que está gravado segue lido, editado e removido."""

import pytest

from graphow.core.ontologia import ASSINATURA_DECLARADA, VERSAO_ONTOLOGIA, calcular_assinatura_da_ontologia
from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.kernel.patch_models import ItemPatch, OperacaoPatch
from tests.apoio_do_livro import aresta, gravar_legado, kernel_com, kernel_com_sessao, no, submeter

ID_GOVERNANCA_GLOBAL: str = "governanca-global"


def _kernel_com_governanca_antiga():  # type: ignore[no-untyped-def]
    """Um kernel com o Projeto e a Sessao da forma nova e o nó Governanca que o banco antigo guarda."""
    kernel = kernel_com_sessao()
    gravar_legado(kernel, (no(ID_GOVERNANCA_GLOBAL, "Governanca", preset="herdar"),))
    return kernel


def test_versao_e_assinatura_da_ontologia_nominal() -> None:
    """A 2.0.0 não tira termo dos enums, e a assinatura declarada os confere."""
    assert VERSAO_ONTOLOGIA == "2.0.0"
    assert calcular_assinatura_da_ontologia() == ASSINATURA_DECLARADA


def test_vocabulario_que_o_replay_le_segue_nos_enums_nominal() -> None:
    """Governanca e o árbitro seguem no vocabulário da ontologia, que o replay lê."""
    assert TipoNo.GOVERNANCA.value == "Governanca"
    assert PapelAutor.ARBITRO.value == "arbitro"


def test_o_humano_nao_cria_governanca_edge_case() -> None:
    """Governanca é legado: nem o humano a cria, e a recusa manda para o `modo` do Projeto."""
    recibo = submeter(kernel_com(()), (no(ID_GOVERNANCA_GLOBAL, "Governanca"),))

    assert not recibo.sucesso
    assert "tipo legado 'Governanca'" in recibo.mensagem and "modo" in recibo.mensagem


def test_humano_edita_e_remove_governanca_gravada_nominal() -> None:
    """O humano segue podendo editar e remover o nó que o banco antigo guarda."""
    kernel = _kernel_com_governanca_antiga()
    editar = ItemPatch(op=OperacaoPatch.REPLACE, path=f"/nos/{ID_GOVERNANCA_GLOBAL}/rotulo", value="outro")

    assert submeter(kernel, (editar,)).sucesso
    assert submeter(kernel, (ItemPatch(op=OperacaoPatch.REMOVE, path=f"/nos/{ID_GOVERNANCA_GLOBAL}"),)).sucesso
    assert ID_GOVERNANCA_GLOBAL not in kernel.obter_estado().nos


@pytest.mark.parametrize("tipo", list(TipoAresta))
def test_nenhuma_aresta_toca_governanca_edge_case(tipo: TipoAresta) -> None:
    """Como origem ou destino, qualquer aresta em Governanca é recusada, até ao humano."""
    kernel = _kernel_com_governanca_antiga()
    for origem, destino in ((ID_GOVERNANCA_GLOBAL, "sess"), ("proj", ID_GOVERNANCA_GLOBAL), ("sess", ID_GOVERNANCA_GLOBAL)):
        recibo = submeter(kernel, (aresta(origem, destino, tipo.value),))
        assert not recibo.sucesso, (origem, destino)


def test_aresta_em_governanca_diz_o_tipo_edge_case() -> None:
    """A recusa do SchemaGate nomeia o Governanca no par que recusou."""
    recibo = submeter(_kernel_com_governanca_antiga(), (aresta("proj", ID_GOVERNANCA_GLOBAL, "contem"),))

    assert not recibo.sucesso
    assert "Governanca" in recibo.mensagem
