"""T5d: o lote que fecha o Goal autonomo promove as propostas ao Projeto; o supervisionado lista e deixa ao dono."""

from pathlib import Path

import pytest

from graphow.context.pendencias_de_memoria import aprendizados_por_promover
from graphow.core.types import TipoAresta, TipoNo
from graphow.kernel.patch_models import ItemPatch, PropostaPatch
from graphow.orquestrador import verificacao_do_goal
from graphow.orquestrador.aprendizados_do_goal import vigentes_que_alcancam
from graphow.orquestrador.contexto_do_laco import ContextoDoGoal, MotivoDaParada, OpcoesDoLaco, Parada
from graphow.orquestrador.pedidos_do_humano import PEDIDO_CANCELAR, NovoPedido
from graphow.orquestrador.refs_do_humano import integrar_por_fast_forward

from tests.orquestrador.apoio_das_propostas import (
    APR_1,
    APR_2,
    AUTONOMO,
    COMMIT,
    PRIMEIRA,
    com,
    ids_dos_aprendizados,
    projeto_do_goal,
    promovidos_ao_projeto,
    proposta,
)
from tests.orquestrador.apoio_git import git
from tests.orquestrador.apoio_laco import Bancada, Queda, ate_o_portao_aprovado, montar_bancada, roteiro_completo
from tests.orquestrador.test_base_que_andou import RAMO, _roteiro_limpo
from tests.orquestrador.test_integracao_verificada import _commit_no_ramo

PROPOSTAS: list[dict[str, str]] = [proposta("A suite roda com verificar.py", COMMIT), proposta("O README precisa de exemplo", PRIMEIRA)]
CANCELAR: NovoPedido = NovoPedido(PEDIDO_CANCELAR, "desisti", "david")


def _roteiro_com_propostas() -> dict[str, list[dict[str, object]]]:
    """A verificacao final limpa de primeira, com duas propostas."""
    roteiro = _roteiro_limpo()
    roteiro["verificador"][0] = com(roteiro["verificador"][0], aprendizados=PROPOSTAS)
    return roteiro


def _espiar_os_lotes(bancada: Bancada) -> list[PropostaPatch]:
    """Guarda cada lote que o kernel da bancada recebe, na ordem."""
    lotes: list[PropostaPatch] = []
    submeter = bancada.kernel.submeter_patch

    def espiar(lote: PropostaPatch):  # type: ignore[no-untyped-def]
        lotes.append(lote)
        return submeter(lote)

    bancada.kernel.submeter_patch = espiar  # type: ignore[method-assign]
    return lotes


def _promocoes(lote: PropostaPatch) -> list[ItemPatch]:
    """As operacoes `vale_para` do lote."""
    return [item for item in lote.operacoes if isinstance(item.value, dict) and item.value.get("tipo") == "vale_para"]


def test_o_goal_autonomo_fecha_e_as_propostas_ficam_vigentes_no_projeto_no_mesmo_lote_nominal(tmp_path: Path) -> None:
    """T5d.1: o lote do fechamento leva o `vale_para` e a proveniencia, e so ele."""
    bancada = montar_bancada(tmp_path, _roteiro_com_propostas())
    lotes = _espiar_os_lotes(bancada)

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    view = bancada.kernel.obter_view()
    assert promovidos_ao_projeto(bancada) == [APR_1, APR_2]
    assert {no.id for no in vigentes_que_alcancam(view, "goal-soma")} == {APR_1, APR_2}
    no = view.obter_no(APR_1)
    assert no is not None and no.obter_propriedade("promovido_por") == "graphow-orquestrar"
    assert no.obter_propriedade("promovido_por_papel") == "orquestrador" and no.obter_propriedade("promovido_no_goal") == "goal-soma"
    com_promocao = [lote for lote in lotes if _promocoes(lote)]
    assert len(com_promocao) == 1
    assert any(item.path == "/nos/goal-soma/propriedades/integrado_em" for item in com_promocao[0].operacoes)
    assert {item.value["origem_id"] for item in _promocoes(com_promocao[0])} == {APR_1, APR_2}  # type: ignore[index]
    assert {item.value["destino_id"] for item in _promocoes(com_promocao[0])} == {projeto_do_goal(bancada)}  # type: ignore[index]


def test_nenhum_evento_do_laco_grava_alcance_nominal(tmp_path: Path) -> None:
    """T5d.6: varre as operacoes de todos os lotes do laco: nenhuma escreve `alcance`, e os aprendizados nao o tem."""
    bancada = montar_bancada(tmp_path, _roteiro_com_propostas())
    lotes = _espiar_os_lotes(bancada)

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    operacoes = [item for lote in lotes for item in lote.operacoes]
    escreve_alcance = [i for i in operacoes if i.path.endswith("/alcance") or (isinstance(i.value, dict) and "alcance" in i.value.get("propriedades", {}))]
    assert operacoes and not escreve_alcance
    nos = bancada.kernel.obter_view().listar_nos_por_tipo(TipoNo.APRENDIZADO)
    assert len(nos) == 2 and all(no.obter_propriedade("alcance") is None for no in nos)


def test_o_supervisionado_lista_as_propostas_na_parada_e_fecha_sem_promover_nominal(tmp_path: Path) -> None:
    """T5d.2: a parada traz id e afirmacao e diz que a promocao e do dono; depois do merge o Goal fecha sem `vale_para`."""
    bancada = montar_bancada(tmp_path, _roteiro_com_propostas())
    orquestrador = ate_o_portao_aprovado(bancada)

    pronto = orquestrador.rodar("goal-soma", OpcoesDoLaco())

    assert pronto.motivo == MotivoDaParada.PRONTO_PARA_INTEGRAR, pronto.mensagem
    assert f"{APR_1}: {PROPOSTAS[0]['afirmacao']}" in pronto.mensagem and f"{APR_2}: {PROPOSTAS[1]['afirmacao']}" in pronto.mensagem
    assert "tela de Memoria" in pronto.mensagem and "dono" in pronto.mensagem
    git(bancada.repositorio, "merge", "-q", "--ff-only", RAMO)
    fechado = orquestrador.rodar("goal-soma", OpcoesDoLaco())
    assert fechado.motivo == MotivoDaParada.FECHADO, fechado.mensagem
    view = bancada.kernel.obter_view()
    assert promovidos_ao_projeto(bancada) == [] and not any(view.obter_arestas_saida(i, TipoAresta.VALE_PARA) for i in ids_dos_aprendizados(bancada))
    assert {no.id for no in aprendizados_por_promover(projeto_do_goal(bancada), view)} == {APR_1, APR_2}


def test_a_parada_do_supervisionado_sem_proposta_nao_fala_de_promocao_nominal(tmp_path: Path) -> None:
    """T5d.2, contraprova: sem proposta, a mensagem da parada segue como antes."""
    bancada = montar_bancada(tmp_path, _roteiro_limpo())

    pronto = ate_o_portao_aprovado(bancada).rodar("goal-soma", OpcoesDoLaco())

    assert pronto.motivo == MotivoDaParada.PRONTO_PARA_INTEGRAR and "Memoria" not in pronto.mensagem


def test_o_goal_cancelado_antes_da_integracao_nao_promove_edge_case(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """T5d.3: o cancelamento que chega antes do fast-forward deixa os aprendizados a espera de promocao."""
    bancada = montar_bancada(tmp_path, _roteiro_com_propostas())
    orquestrador = bancada.orquestrador()
    original = verificacao_do_goal._cancelado_depois_da_leitura

    def cancelar_e_reler(contexto: ContextoDoGoal) -> Parada | None:
        orquestrador.pedir("goal-soma", CANCELAR)
        return original(contexto)

    monkeypatch.setattr(verificacao_do_goal, "_cancelado_depois_da_leitura", cancelar_e_reler)

    parada = orquestrador.iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.motivo == MotivoDaParada.CANCELADO, parada.mensagem
    assert promovidos_ao_projeto(bancada) == []
    assert {no.id for no in aprendizados_por_promover(projeto_do_goal(bancada), bancada.kernel.obter_view())} == {APR_1, APR_2}


def test_o_goal_parado_em_falha_nao_promove_edge_case(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """T5d.3: a branch que o humano mexeu depois da verificacao para o laco em falha, sem promover."""
    bancada = montar_bancada(tmp_path, _roteiro_com_propostas())
    original, feitos = verificacao_do_goal._cancelado_depois_da_leitura, []

    def humano_na_branch(contexto: ContextoDoGoal) -> Parada | None:
        if not feitos:
            feitos.append(_commit_no_ramo(bancada.repositorio, RAMO, "NAO_VERIFICADO.txt", b"ninguem verificou\n"))
        return original(contexto)

    monkeypatch.setattr(verificacao_do_goal, "_cancelado_depois_da_leitura", humano_na_branch)

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.motivo == MotivoDaParada.FALHA and feitos, parada.mensagem
    assert promovidos_ao_projeto(bancada) == [] and len(ids_dos_aprendizados(bancada)) == 2


def test_a_queda_entre_o_fast_forward_e_o_fechamento_fecha_e_promove_uma_vez_so_edge_case(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """T5d.4: o fast-forward acontece e o processo cai; a retomada fecha o Goal e promove cada proposta uma vez."""
    bancada = montar_bancada(tmp_path, _roteiro_com_propostas())

    def integrar_e_cair(repositorio: Path, ramo: str, base: str, **verificada: str) -> str:
        integrar_por_fast_forward(repositorio, ramo, base, **verificada)
        raise Queda()

    monkeypatch.setattr(verificacao_do_goal, "integrar_por_fast_forward", integrar_e_cair)
    with pytest.raises(Queda):
        bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)
    monkeypatch.undo()
    assert promovidos_ao_projeto(bancada) == []

    lotes = _espiar_os_lotes(bancada)
    parada = bancada.orquestrador().rodar("goal-soma", AUTONOMO)
    de_novo = bancada.orquestrador().rodar("goal-soma", AUTONOMO)

    assert parada.fechou, parada.mensagem
    assert promovidos_ao_projeto(bancada) == [APR_1, APR_2]
    assert sum(len(_promocoes(lote)) for lote in lotes) == 2
    assert de_novo.fechou and git(bancada.repositorio, "rev-parse", "main").strip() == git(bancada.repositorio, "rev-parse", RAMO).strip()


def test_goal_sem_proposta_fecha_como_antes_nominal(tmp_path: Path) -> None:
    """T5d.1, contraprova: sem Aprendizado o lote do fechamento nao leva `vale_para`."""
    bancada = montar_bancada(tmp_path, roteiro_completo())
    lotes = _espiar_os_lotes(bancada)

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    assert ids_dos_aprendizados(bancada) == [] and not any(_promocoes(lote) for lote in lotes)
