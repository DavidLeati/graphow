"""T5c: o briefing do marco final pede as propostas de aprendizado, e a conferencia da saida recusa o que o Goal nao sustenta."""

from pathlib import Path

from graphow.orquestrador.briefing_das_propostas import bloco_das_propostas
from graphow.orquestrador.leitura_das_propostas import ContextoDasPropostas, NoCitavel

from tests.orquestrador.apoio_das_propostas import AUTONOMO, COMMIT, PRIMEIRA, com, proposta
from tests.orquestrador.apoio_laco import montar_bancada, roteiro_completo, roteiro_em_dois_marcos_com_um_ciclo_cada

PROPRIA: str = "ver-goal-soma-2"
CONTEXTO: ContextoDasPropostas = ContextoDasPropostas(
    propria=PROPRIA, commits=(NoCitavel(COMMIT, "Commit abc da fatia F1"),), achados=(NoCitavel("achado-goal-soma-v1-1", "README sem exemplo"),),
    pendentes=(NoCitavel("apr-goal-soma-v1-1", "A suite so roda na raiz"),),
)


def test_o_pedido_traz_as_origens_e_so_na_conferencia_as_pendentes_nominal() -> None:
    """T5c.5 e T5c.6: o bloco da caçada da o pedido e as origens; o da conferencia, tambem as pendentes e o `retirados`."""
    caca, conferencia = bloco_das_propostas(CONTEXTO, conferencia=False), bloco_das_propostas(CONTEXTO, conferencia=True)

    assert all(id_ in caca for id_ in (PROPRIA, COMMIT, "achado-goal-soma-v1-1", "`aprendizados`")) and "retirados" not in caca
    assert "apr-goal-soma-v1-1: A suite so roda na raiz" in conferencia and "`retirados`" in conferencia
    assert all(id_ in conferencia for id_ in (PROPRIA, COMMIT, "achado-goal-soma-v1-1"))


def test_o_briefing_da_cacada_final_pede_as_propostas_com_as_origens_nominal(tmp_path: Path) -> None:
    """T5c.6: o briefing da verificacao final traz o pedido e os ids das origens; o da conferencia, as pendentes."""
    roteiro = roteiro_completo()
    roteiro["verificador"][0] = com(roteiro["verificador"][0], aprendizados=[proposta("A suite roda com verificar.py", COMMIT)])
    bancada = montar_bancada(tmp_path, roteiro)

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    caca, conferencia = bancada.chamadas("verificador")[0]["stdin"], bancada.chamadas("conferencia")[0]["stdin"]
    assert "## Aprendizados para o proximo Goal" in caca and f"- {PRIMEIRA}: esta verificacao" in caca and f"- {COMMIT}:" in caca
    assert "## Propostas pendentes deste Goal" not in caca
    assert "## Aprendizados para o proximo Goal" in conferencia and "`retirados`" in conferencia
    assert "- ver-goal-soma-2: esta verificacao" in conferencia and "achado-goal-soma-v1-1:" in conferencia


def test_o_briefing_do_marco_intermediario_nao_pede_propostas_nominal(tmp_path: Path) -> None:
    """T5c.6: o marco que nao e o final nao recebe o pedido, nem na verificacao dele nem na conferencia."""
    bancada = montar_bancada(tmp_path, roteiro_em_dois_marcos_com_um_ciclo_cada())

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    briefings = [chamada["stdin"] for chamada in bancada.chamadas() if chamada["papel"] in ("marco", "conferencia", "verificador")]
    assert len(briefings) == 4
    com_pedido = ["## Aprendizados para o proximo Goal" in briefing for briefing in briefings]
    assert com_pedido == [False, False, True, True]


def test_proposta_de_origem_fora_do_goal_volta_a_sessao_e_nada_chega_ao_kernel_edge_case(tmp_path: Path) -> None:
    """T5c.2: origem de outro Goal, ou vazia, e recusada pela conferencia da saida; a sessao e retomada, sem lote recusado."""
    roteiro = roteiro_completo()
    ruins = [proposta("Uma coisa que vale", "art-task-outro-f1-t1"), proposta("Outra coisa que vale", "")]
    certa = com(roteiro["verificador"][0], aprendizados=[proposta("Uma coisa que vale", COMMIT)])
    roteiro["verificador"][0] = com(roteiro["verificador"][0], aprendizados=ruins)
    roteiro["verificador"].insert(1, certa)
    bancada = montar_bancada(tmp_path, roteiro)

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    cacadas = bancada.chamadas("verificador")
    assert len(cacadas) == 2 and "--resume" in cacadas[1]["argv"]
    assert "cita a origem 'art-task-outro-f1-t1'" in cacadas[1]["stdin"] and "`origem` vazio" in cacadas[1]["stdin"]


def test_retirar_o_que_nao_e_proposta_pendente_volta_a_sessao_edge_case(tmp_path: Path) -> None:
    """T5c.5, caso de borda: o id inventado em `retirados` e recusado antes do kernel, e a retomada o tira."""
    roteiro = roteiro_completo()
    roteiro["verificador"].insert(2, roteiro["verificador"][1])
    roteiro["verificador"][1] = com(roteiro["verificador"][1], retirados=["apr-inventado"])
    bancada = montar_bancada(tmp_path, roteiro)

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    conferencias = bancada.chamadas("conferencia")
    assert len(conferencias) == 2 and "`retirados` cita apr-inventado, que nao e proposta pendente deste Goal" in conferencias[1]["stdin"]
