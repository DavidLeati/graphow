"""T5d.5: o `--status` e o `--rastro` mostram os aprendizados do Goal e o estado de cada um."""

from pathlib import Path

from graphow.orquestrador.conferencia_na_leitura import LeituraPorGoal
from graphow.orquestrador.contexto_do_laco import MotivoDaParada, OpcoesDoLaco
from graphow.orquestrador.rastro import formatar_rastro, ler_rastro
from graphow.orquestrador.status import formatar_status

from tests.orquestrador.apoio_das_propostas import APR_1, AUTONOMO, COMMIT, PRIMEIRA, com, estado_do_goal, projeto_do_goal, proposta
from tests.orquestrador.apoio_laco import Bancada, ate_o_portao_aprovado, montar_bancada, roteiro_completo
from tests.orquestrador.test_base_que_andou import _roteiro_limpo

NOVA: str = "apr-goal-soma-v2-1"


def _roteiro_com_retirada() -> dict[str, list[dict[str, object]]]:
    """A primeira verificacao propoe um aprendizado, e a conferencia o retira e propoe outro."""
    roteiro = roteiro_completo()
    roteiro["verificador"][0] = com(roteiro["verificador"][0], aprendizados=[proposta("O README nao tem exemplo", PRIMEIRA)])
    roteiro["verificador"][1] = com(roteiro["verificador"][1], retirados=[APR_1], aprendizados=[proposta("Rode verificar.py na raiz", COMMIT)])
    return roteiro


def _status(bancada: Bancada) -> list[str]:
    """O `--status` do Goal da bancada, lido do grafo."""
    return formatar_status(estado_do_goal(bancada), bancada.telemetria.listar("goal-soma"), bancada.kernel.obter_view())


def test_o_status_e_o_rastro_mostram_o_promovido_e_o_retirado_nominal(tmp_path: Path) -> None:
    """T5d.5: o Goal autonomo fechado mostra o promovido ao Projeto e o retirado na conferencia, no status e no rastro."""
    bancada = montar_bancada(tmp_path, _roteiro_com_retirada())
    assert bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO).fechou
    view, projeto = bancada.kernel.obter_view(), projeto_do_goal(bancada)

    status = _status(bancada)
    rastro = ler_rastro(view, estado_do_goal(bancada), LeituraPorGoal(view))

    esperadas = ["Aprendizados do Goal: 2",
                 f"  - {APR_1}: O README nao tem exemplo [retirado na verificacao 2]",
                 f"  - {NOVA}: Rode verificar.py na raiz [promovido ao Projeto {projeto}]"]
    assert [linha for linha in status if "apr-goal" in linha or linha.startswith("Aprendizados")] == esperadas
    texto = formatar_rastro(rastro)
    assert texto[-3:] == esperadas
    assert [(a["id"], a["estado"]) for a in rastro.em_json()["aprendizados"]] == [(APR_1, "retirado"), (NOVA, "promovido")]


def test_o_status_do_supervisionado_mostra_as_propostas_por_promover_nominal(tmp_path: Path) -> None:
    """T5d.5: no supervisionado, o Goal fechado mostra as propostas por promover."""
    roteiro = _roteiro_limpo()
    roteiro["verificador"][0] = com(roteiro["verificador"][0], aprendizados=[proposta("O README nao tem exemplo", PRIMEIRA)])
    bancada = montar_bancada(tmp_path, roteiro)
    orquestrador = ate_o_portao_aprovado(bancada)
    assert orquestrador.rodar("goal-soma", OpcoesDoLaco()).motivo == MotivoDaParada.PRONTO_PARA_INTEGRAR

    assert f"  - {APR_1}: O README nao tem exemplo [por promover]" in _status(bancada)


def test_o_status_sem_aprendizado_ou_sem_view_segue_como_antes_edge_case(tmp_path: Path) -> None:
    """T5d.5, contraprova: sem Aprendizado, ou sem a view, o status nao tem a secao."""
    bancada = montar_bancada(tmp_path, roteiro_completo())
    assert bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO).fechou

    assert not any(linha.startswith("Aprendizados") for linha in _status(bancada))
    assert formatar_status(estado_do_goal(bancada), []) == formatar_status(estado_do_goal(bancada), [], None)
