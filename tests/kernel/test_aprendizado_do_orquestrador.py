"""O orquestrador cria o Aprendizado no Goal que conduz, derivado de nós do Goal, e nunca o alcance (T5b.1 e T5b.2)."""

import pytest

from graphow.core.falhas import ModoFalhaMAST
from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.kernel.patch_models import ItemPatch
from tests.kernel.apoio_da_memoria_do_goal import (
    aprendizado,
    aresta,
    contido,
    contrato,
    kernel_da_memoria_do_goal,
    no,
    propriedade,
    recusado,
    submeter,
)


def test_lote_cria_o_aprendizado_no_goal_derivado_de_achado_artifact_e_evidence_nominal() -> None:
    """T5b.1: contem do Goal, deriva_de um Achado, um Artifact e uma Evidence do Goal."""
    kernel = kernel_da_memoria_do_goal()

    recibo = submeter(kernel, aprendizado())

    assert recibo.sucesso, recibo.mensagem
    view = kernel.obter_view()
    assert view.obter_no("apr").proveniencia.papel == PapelAutor.ORQUESTRADOR.value
    assert [a.origem_id for a in view.obter_arestas_entrada("apr", TipoAresta.CONTEM)] == ["goal"]
    assert {a.destino_id for a in view.obter_arestas_saida("apr", TipoAresta.DERIVA_DE)} == {"achado-1", "goal-art", "goal-ev"}


def test_aprendizado_aceita_as_propriedades_de_proveniencia_da_promocao_nominal() -> None:
    """T5b.3 (preparo): promovido_por, promovido_por_papel e promovido_no_goal valem no Aprendizado do Goal."""
    kernel = kernel_da_memoria_do_goal()
    assert submeter(kernel, aprendizado()).sucesso

    recibo = submeter(kernel, [propriedade("apr", "promovido_por", "graphow-orquestrar"), propriedade("apr", "promovido_por_papel", "orquestrador"),
                               propriedade("apr", "promovido_no_goal", "goal")])

    assert recibo.sucesso, recibo.mensagem


def test_aprendizado_sem_deriva_de_e_recusado_com_a_aresta_no_motivo_edge_case() -> None:
    """T5b.2, caso de borda: sem origem o InvariantGate recusa e diz 'deriva_de'."""
    kernel = kernel_da_memoria_do_goal()

    recibo = submeter(kernel, contido("apr", TipoNo.APRENDIZADO, {"afirmacao": "a", "como_aplicar": "b"}))

    assert not recibo.sucesso
    assert recibo.modo_de_falha == ModoFalhaMAST.APRENDIZADO_SEM_ORIGEM.value
    assert "deriva_de" in recibo.mensagem


@pytest.mark.parametrize(
    ("operacoes", "trecho"),
    [
        pytest.param([*contido("apr", TipoNo.APRENDIZADO), aresta("apr", "goal-b-ev", TipoAresta.DERIVA_DE)], "'goal-b-ev' esta fora do Goal", id="deriva-de-no-de-outro-goal"),
        pytest.param([*contido("apr", TipoNo.APRENDIZADO), aresta("apr", "dec-h", TipoAresta.DERIVA_DE)], "'dec-h' esta fora do Goal", id="deriva-de-decision-do-humano"),
        pytest.param([no("apr", TipoNo.APRENDIZADO), aresta("goal-b", "apr", TipoAresta.CONTEM)], "'apr' nasce fora do Goal que o lote conduz", id="contem-vindo-de-outro-goal"),
        pytest.param([aresta("goal-b", "goal-art", TipoAresta.CONTEM)], "'goal-b' esta fora do Goal", id="contem-de-outro-goal-no-no-do-goal"),
        pytest.param(contido("apr", TipoNo.APRENDIZADO, {"alcance": "global"}), "'alcance' num Aprendizado e do humano", id="alcance-na-criacao"),
        pytest.param([propriedade("apr-h", "alcance", "global")], "esta fora do Goal", id="alcance-do-aprendizado-do-humano"),
    ],
)
def test_aprendizado_fora_do_contrato_e_recusado_com_o_motivo_edge_case(operacoes: list[ItemPatch], trecho: str) -> None:
    """T5b.2, caso de borda: origem fora do Goal, contenção de outro Goal e o alcance são recusados."""
    kernel = kernel_da_memoria_do_goal()

    recusado(contrato(kernel, operacoes), trecho)


def test_alcance_depois_da_criacao_e_recusado_edge_case() -> None:
    """T5b.2, caso de borda: o orquestrador não escreve `alcance` nem no Aprendizado que criou."""
    kernel = kernel_da_memoria_do_goal()
    assert submeter(kernel, aprendizado()).sucesso

    recusado(contrato(kernel, [propriedade("apr", "alcance", "global")]), "'alcance' num Aprendizado e do humano")


def test_a_sessao_continua_fora_do_contrato_do_orquestrador_edge_case() -> None:
    """Caso de borda: o laço grava Aprendizado, mas a Sessao da memória não é dele."""
    kernel = kernel_da_memoria_do_goal()

    recusado(contrato(kernel, contido("sess-2", TipoNo.SESSAO)), "o orquestrador nao cria no do tipo 'Sessao'")
