"""O vale_para do Aprendizado do Goal ao Projeto dele vale só no lote que fecha o Goal autônomo (T5b.3, T5b.4 e T5b.6)."""

import pytest

from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.kernel.patch_models import ItemPatch
from graphow.kernel.write_kernel import ResultadoSubmissao, WriteKernel
from tests.kernel.apoio_da_memoria_do_goal import (
    COMMIT,
    aprendizado,
    aresta,
    contido,
    contrato,
    kernel_da_memoria_do_goal,
    propriedade,
    recusado,
    submeter,
)

PROMOVE = aresta("apr", "proj", TipoAresta.VALE_PARA)
PROVENIENCIA = [propriedade("apr", "promovido_por", "graphow-orquestrar"), propriedade("apr", "promovido_por_papel", "orquestrador"),
                propriedade("apr", "promovido_no_goal", "goal")]
FECHA = [propriedade("goal", "integrado_em", "f" * 40), propriedade("goal", "status", "concluido")]


def _pronto_para_fechar(modo: str = "autonomo") -> WriteKernel:
    """O Goal com o aprendizado `apr`, a ponta da branch, o critério e a verificação final limpa: só falta o lote que fecha."""
    kernel = kernel_da_memoria_do_goal(modo)
    assert submeter(kernel, aprendizado()).sucesso
    verificacao = {"acao": "verificacao_do_goal", "numero": 2, "final": True, "veredito": "aprovado", "commit_do_codigo": "abc123", "commit": COMMIT,
                   "pareceres": [{"id": "C1", "no": "goal-crit", "veredito": "atende", "prova": "aceite verde"}]}
    prova = [propriedade("goal", "ponta_do_ramo", {"commit": "abc123", "commit_do_codigo": "abc123"}),
             *contido("goal-crit", TipoNo.CRITERIO, {"codigo": "C1", "texto": "c", "verificacao": "teste"}), aresta("goal-crit", "goal", TipoAresta.ESCOPA),
             *contido("ver-final", TipoNo.EVIDENCE, verificacao), aresta("ver-final", "goal", TipoAresta.DERIVA_DE)]
    recibo = submeter(kernel, prova)
    assert recibo.sucesso, recibo.mensagem
    return kernel


def _fechar_promovendo(kernel: WriteKernel) -> ResultadoSubmissao:
    """Submete o lote que fecha o Goal e promove."""
    return submeter(kernel, [*FECHA, PROMOVE, *PROVENIENCIA])


def test_lote_que_fecha_o_goal_autonomo_promove_o_aprendizado_ao_projeto_nominal() -> None:
    """T5b.3: o vale_para do Aprendizado do Goal para o Projeto dele, com a proveniência, é aceito ao fechar."""
    kernel = _pronto_para_fechar()

    recibo = submeter(kernel, [*FECHA, PROMOVE, *PROVENIENCIA])

    assert recibo.sucesso, recibo.mensagem
    view = kernel.obter_view()
    assert view.obter_no("goal").obter_propriedade("status") == "concluido"
    assert [a.destino_id for a in view.obter_arestas_saida("apr", TipoAresta.VALE_PARA)] == ["proj"]
    assert view.obter_no("apr").obter_propriedade("promovido_no_goal") == "goal"
    assert view.obter_no("apr").obter_propriedade("alcance") is None


@pytest.mark.parametrize(
    ("operacoes", "trecho"),
    [
        pytest.param([PROMOVE], "promove memoria", id="lote-que-nao-fecha"),
        pytest.param([propriedade("goal", "status", "concluido"), PROMOVE], "promove memoria", id="fecha-sem-integrado-em"),
        pytest.param([propriedade("goal", "integrado_em", "f" * 40), PROMOVE], "promove memoria", id="integra-sem-concluir"),
        pytest.param([*FECHA, aresta("apr", "outro", TipoAresta.VALE_PARA)], "promove memoria", id="para-outro-projeto"),
        pytest.param([*FECHA, aresta("apr-h", "proj", TipoAresta.VALE_PARA)], "promove memoria", id="aprendizado-de-sessao-do-humano"),
        pytest.param([*FECHA, aresta("apr", "goal", TipoAresta.VALE_PARA)], "promove memoria", id="para-o-goal"),
        pytest.param([*FECHA, aresta("apr", "proj", TipoAresta.VALE_PARA), propriedade("apr", "alcance", "global")], "'alcance' num Aprendizado", id="com-alcance-global"),
    ],
)
def test_vale_para_fora_da_porta_segue_recusado_edge_case(operacoes: list[ItemPatch], trecho: str) -> None:
    """T5b.3, caso de borda: lote que não fecha, outro Projeto, aprendizado alheio ou o alcance global ficam com o humano."""
    kernel = _pronto_para_fechar()

    recusado(contrato(kernel, operacoes), trecho)


def test_goal_supervisionado_nao_promove_no_fechamento_edge_case() -> None:
    """T5b.3, caso de borda: no supervisionado a promoção é do dono (D2, leitura a); o mesmo lote é recusado."""
    kernel = _pronto_para_fechar("supervisionado")

    recusado(contrato(kernel, [*FECHA, PROMOVE]), "promove memoria")
    assert not _fechar_promovendo(kernel).sucesso


def test_aprendizado_de_outro_goal_nao_sobe_pelo_fechamento_deste_edge_case() -> None:
    """T5b.3, caso de borda: o Aprendizado do `goal-b` não é do Goal que fecha."""
    kernel = _pronto_para_fechar()
    assert submeter(kernel, aprendizado("apr-b", "goal-b-art", "goal-b-ev", goal="goal-b"), goal="goal-b").sucesso

    recusado(contrato(kernel, [*FECHA, aresta("apr-b", "proj", TipoAresta.VALE_PARA)]), "promove memoria")


def test_humano_promove_como_antes_e_nenhum_agente_escreve_o_alcance_nominal() -> None:
    """T5b.6: o humano promove ao Projeto e à marca global, e o orquestrador continua sem escrever `alcance`."""
    kernel = _pronto_para_fechar()

    promocao = submeter(kernel, [aresta("apr", "outro", TipoAresta.VALE_PARA), propriedade("apr", "alcance", "global")], PapelAutor.HUMANO)

    assert promocao.sucesso, promocao.mensagem
    recusado(contrato(kernel, [propriedade("apr", "alcance", "global")]), "'alcance' num Aprendizado e do humano")
