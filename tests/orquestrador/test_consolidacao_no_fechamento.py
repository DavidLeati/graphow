"""T5g.2, T5g.3 e T5g.5: a consolidacao que a cacada propoe vira um aprendizado com `substitui`, o fechamento autonomo a promove e nada sai sem proposta valida."""

from pathlib import Path

from graphow.context.memoria import aprendizados_vigentes, substitutos_de
from graphow.context.pendencias_de_memoria import alcances_por_consolidar, vigentes_no_alcance
from graphow.core.types import TipoAresta
from graphow.orquestrador.contexto_do_laco import MotivoDaParada, OpcoesDoLaco
from graphow.orquestrador.aprendizados_do_goal import vigentes_que_alcancam
from graphow.orquestrador.consolidacao_do_projeto import consolidacao_do_projeto

from tests.orquestrador.apoio_das_propostas import (
    APR_1,
    AUTONOMO_COM_ORCAMENTO,
    PRIMEIRA,
    com,
    ids_dos_aprendizados,
    projeto_do_goal,
    proposta,
    semear_vigentes,
)
from tests.orquestrador.apoio_laco import Bancada, ate_o_portao_aprovado, montar_bancada, roteiro_completo

ABSORVIDOS: list[str] = ["apr-v01", "apr-v02", "apr-v03"]


def _consolidacao(*absorvidos: str, origem: str = PRIMEIRA) -> dict[str, object]:
    """A proposta que consolida os vigentes dados."""
    return {**proposta("Tudo o que os tres vigentes diziam, num so", origem), "substitui": list(absorvidos)}


def _vigentes_do_projeto(bancada: Bancada) -> list[str]:
    """Os ids dos aprendizados vigentes do Projeto do Goal, de agora."""
    return list(vigentes_no_alcance(projeto_do_goal(bancada), bancada.kernel.obter_view()))


def _arestas(bancada: Bancada, id_no: str, tipo: TipoAresta) -> set[str]:
    """Os destinos das arestas do tipo dado que saem do no."""
    return {a.destino_id for a in bancada.kernel.obter_view().obter_arestas_saida(id_no, tipo)}


def test_a_consolidacao_de_tres_vira_um_aprendizado_que_substitui_e_o_fechamento_autonomo_o_promove_nominal(tmp_path: Path) -> None:
    """T5g.2: o lote cria o aprendizado com `substitui` e as origens dos tres; depois do fechamento, de 13 vigentes sobram 11."""
    roteiro = roteiro_completo()
    roteiro["verificador"][0] = com(roteiro["verificador"][0], aprendizados=[_consolidacao(*ABSORVIDOS)])
    bancada = montar_bancada(tmp_path, roteiro)
    ids = semear_vigentes(bancada, 13)
    assert len(_vigentes_do_projeto(bancada)) == 13

    parada = bancada.orquestrador().rodar("goal-soma", AUTONOMO_COM_ORCAMENTO)

    assert parada.fechou, parada.mensagem
    assert _arestas(bancada, APR_1, TipoAresta.SUBSTITUI) == set(ABSORVIDOS)
    assert _arestas(bancada, APR_1, TipoAresta.DERIVA_DE) == {PRIMEIRA, *(f"dec-{id_}" for id_ in ABSORVIDOS)}
    vigentes = _vigentes_do_projeto(bancada)
    assert len(vigentes) == 11 and APR_1 in vigentes and not set(ABSORVIDOS) & set(vigentes)
    assert set(vigentes) == {*ids[3:], APR_1}
    alcancam = {no.id for no in vigentes_que_alcancam(bancada.kernel.obter_view(), "goal-soma")}
    assert alcancam == set(vigentes)
    assert alcances_por_consolidar(projeto_do_goal(bancada), bancada.kernel.obter_view()) == ()


def test_o_supervisionado_deixa_a_consolidacao_na_tela_e_os_absorvidos_seguem_vigentes_nominal(tmp_path: Path) -> None:
    """T5g.2 e D2 (a): sem promocao do dono o aprendizado fica pendente, e os absorvidos valem com a marca de substituto pendente."""
    roteiro = roteiro_completo()
    roteiro["verificador"][0] = com(roteiro["verificador"][0], aprendizados=[_consolidacao(*ABSORVIDOS)])
    bancada = montar_bancada(tmp_path, roteiro)
    semear_vigentes(bancada, 13, modo="")
    orquestrador = bancada.orquestrador()
    assert orquestrador.rodar("goal-soma", OpcoesDoLaco(orcamento_usd=10.0)).motivo == MotivoDaParada.AGUARDANDO_APROVACAO
    orquestrador.aprovar_plano("goal-soma", "david")

    pronto = orquestrador.rodar("goal-soma", OpcoesDoLaco(orcamento_usd=10.0))

    assert pronto.motivo == MotivoDaParada.PRONTO_PARA_INTEGRAR, pronto.mensagem
    assert _arestas(bancada, APR_1, TipoAresta.SUBSTITUI) == set(ABSORVIDOS)
    vigentes = _vigentes_do_projeto(bancada)
    assert len(vigentes) == 13 and set(ABSORVIDOS) <= set(vigentes) and APR_1 not in vigentes


def test_sem_proposta_nada_sai_e_o_projeto_segue_por_consolidar_nominal(tmp_path: Path) -> None:
    """T5g.5: o verificador que nao propoe nada deixa os 13 vigentes, sem `substitui`, e o projeto por consolidar."""
    bancada = montar_bancada(tmp_path, roteiro_completo())
    semear_vigentes(bancada, 13)
    antes = len(ids_dos_aprendizados(bancada))

    parada = bancada.orquestrador().rodar("goal-soma", AUTONOMO_COM_ORCAMENTO)

    assert parada.fechou, parada.mensagem
    view = bancada.kernel.obter_view()
    assert len(ids_dos_aprendizados(bancada)) == antes and len(_vigentes_do_projeto(bancada)) == 13
    assert not any(view.obter_arestas_saida(id_, TipoAresta.SUBSTITUI) for id_ in ids_dos_aprendizados(bancada))
    assert [lotado.id for lotado in alcances_por_consolidar(projeto_do_goal(bancada), view)] == [projeto_do_goal(bancada)]


def test_a_consolidacao_invalida_volta_a_sessao_e_sem_a_corrigir_nada_sai_edge_case(tmp_path: Path) -> None:
    """T5g.3 e T5g.5: absorver um global, o de outro Projeto ou um inventado e recusado antes do kernel; retirada a proposta, nada e gravado."""
    roteiro = roteiro_completo()
    ruim = com(roteiro["verificador"][0], aprendizados=[_consolidacao("apr-v01", "apr-o0", "apr-inventado")])
    roteiro["verificador"].insert(0, ruim)
    bancada = montar_bancada(tmp_path, roteiro)
    semear_vigentes(bancada, 13, outro_projeto=1)

    parada = bancada.orquestrador().rodar("goal-soma", AUTONOMO_COM_ORCAMENTO)

    assert parada.fechou, parada.mensagem
    cacadas = bancada.chamadas("verificador")
    assert len(cacadas) == 2 and "--resume" in cacadas[1]["argv"]
    assert "absorve 'apr-o0', que nao e um aprendizado vigente do Projeto" in cacadas[1]["stdin"]
    assert "absorve 'apr-inventado', que nao e um aprendizado vigente do Projeto" in cacadas[1]["stdin"]
    assert len(_vigentes_do_projeto(bancada)) == 13
    assert not any(bancada.kernel.obter_view().obter_arestas_saida(id_, TipoAresta.SUBSTITUI) for id_ in ids_dos_aprendizados(bancada))
    assert len(aprendizados_vigentes(bancada.kernel.obter_view(), "9999")) == 14


def test_a_consolidacao_que_a_conferencia_retira_deixa_o_projeto_por_consolidar_edge_case(tmp_path: Path) -> None:
    """T5g.5: retirada a consolidacao, o `substitui` gravado nao a faz esperar promocao; o Projeto segue por consolidar e pede de novo."""
    roteiro = roteiro_completo()
    roteiro["verificador"][0] = com(roteiro["verificador"][0], aprendizados=[_consolidacao(*ABSORVIDOS)])
    roteiro["verificador"][-1] = com(roteiro["verificador"][-1], retirados=[APR_1])
    bancada = montar_bancada(tmp_path, roteiro)
    semear_vigentes(bancada, 13)

    parada = bancada.orquestrador().rodar("goal-soma", AUTONOMO_COM_ORCAMENTO)

    assert parada.fechou, parada.mensagem
    view = bancada.kernel.obter_view()
    projeto = projeto_do_goal(bancada)
    assert len(_vigentes_do_projeto(bancada)) == 13
    assert [lotado.id for lotado in alcances_por_consolidar(projeto, view)] == [projeto]
    pedido = consolidacao_do_projeto(view, projeto)
    assert pedido.pedida and set(ABSORVIDOS) <= pedido.ids
    assert not any(substitutos_de(id_, view) for id_ in ABSORVIDOS)
