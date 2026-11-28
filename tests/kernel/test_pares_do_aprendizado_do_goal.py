"""O Aprendizado pende do Goal por `contem` e deriva de um Achado (T5b.1, a tabela de pares)."""

from graphow.core.falhas import ModoFalhaMAST
from graphow.core.types import TipoAresta, TipoNo
from graphow.kernel.schema_gate import SchemaGate
from tests.kernel.lotes_sob_o_projeto import aresta, kernel_com, lote_do_goal_sob_o_projeto, no, submeter


def test_a_tabela_admite_o_aprendizado_sob_o_goal_e_derivado_do_achado_nominal() -> None:
    """Os dois pares novos entram, e os antigos da memoria seguem."""
    pares = SchemaGate.PARES_ARESTAS_PERMITIDOS

    assert (TipoNo.GOAL, TipoNo.APRENDIZADO) in pares[TipoAresta.CONTEM]
    assert (TipoNo.APRENDIZADO, TipoNo.ACHADO) in pares[TipoAresta.DERIVA_DE]
    assert (TipoNo.SESSAO, TipoNo.APRENDIZADO) in pares[TipoAresta.PRODUZ]
    assert (TipoNo.APRENDIZADO, TipoNo.ARTIFACT) in pares[TipoAresta.DERIVA_DE]


def test_aprendizado_sob_o_goal_derivado_de_uma_evidence_passa_pelos_portoes_nominal() -> None:
    """O Aprendizado pendurado no Goal e derivado de uma Evidence do Goal e gravado."""
    kernel = kernel_com(lote_do_goal_sob_o_projeto())
    lote = (
        no("evid", "Evidence", fonte="chamado 1", trecho="x"), aresta("goal", "evid", "contem"),
        no("apr", "Aprendizado", afirmacao="a", como_aplicar="b"), aresta("goal", "apr", "contem"),
        aresta("apr", "evid", "deriva_de"),
    )

    recibo = submeter(kernel, lote)

    assert recibo.sucesso, recibo.mensagem


def test_aprendizado_solto_diz_que_pende_de_uma_sessao_ou_de_um_goal_edge_case() -> None:
    """Caso de borda: a recusa do no sem pai cita as duas formas de pendurar o Aprendizado."""
    kernel = kernel_com(lote_do_goal_sob_o_projeto())

    recibo = submeter(kernel, (no("apr", "Aprendizado"), aresta("apr", "dec", "deriva_de")))

    assert recibo.modo_de_falha == ModoFalhaMAST.NO_FORA_DA_HIERARQUIA.value
    assert "'produz' vinda de uma Sessao ou 'contem' vinda de um Goal" in recibo.mensagem
