"""T5c: a verificacao final propoe aprendizados, e o laco os grava no lote dela, so no marco final."""

from pathlib import Path

from graphow.core.types import TipoAresta

from tests.orquestrador.apoio_das_propostas import (
    APR_1,
    APR_2,
    AUTONOMO,
    COMMIT,
    PRIMEIRA,
    com,
    estado_do_goal,
    ids_dos_aprendizados,
    origens_de,
    projeto_do_goal,
    proposta,
)
from tests.orquestrador.apoio_laco import montar_bancada, roteiro_completo, roteiro_em_dois_marcos_com_um_ciclo_cada


def test_a_cacada_final_propoe_dois_aprendizados_e_o_lote_os_cria_no_goal_nominal(tmp_path: Path) -> None:
    """T5c.1: uma proposta com origem num commit e outra na propria verificacao; ambas contidas no Goal; so o fechamento (T5d) as promove ao Projeto, e nunca ao global."""
    roteiro = roteiro_completo()
    propostas = [proposta("A suite do brinquedo roda com verificar.py", COMMIT), proposta("README precisa de exemplo com resultado", PRIMEIRA)]
    roteiro["verificador"][0] = com(roteiro["verificador"][0], aprendizados=propostas)
    bancada = montar_bancada(tmp_path, roteiro)

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    view = bancada.kernel.obter_view()
    assert {a.destino_id for a in view.obter_arestas_saida("goal-soma", TipoAresta.CONTEM)} >= {APR_1, APR_2}
    assert (origens_de(bancada, APR_1), origens_de(bancada, APR_2)) == ({COMMIT}, {PRIMEIRA})
    primeiro = view.obter_no(APR_1)
    assert primeiro is not None and primeiro.obter_propriedade("afirmacao") == propostas[0]["afirmacao"]
    assert primeiro.obter_propriedade("como_aplicar") == "confira antes de gravar" and primeiro.obter_propriedade("proposto_na_verificacao") == 1
    assert {a.destino_id for a in view.obter_arestas_saida(APR_1, TipoAresta.VALE_PARA)} == {projeto_do_goal(bancada)}
    assert primeiro.obter_propriedade("alcance") is None
    assert estado_do_goal(bancada).verificacoes[0].propriedades["aprendizados_propostos"] == [APR_1, APR_2]


def test_conferencia_do_marco_intermediario_descarta_as_propostas_e_conta_nominal(tmp_path: Path) -> None:
    """T5c.3: a conferencia do M1, que nao e o final, traz propostas e retirados: nada vira Aprendizado, e a Evidence conta."""
    roteiro = roteiro_em_dois_marcos_com_um_ciclo_cada()
    roteiro["verificador"][1] = com(roteiro["verificador"][1], aprendizados=[proposta("Vale para depois", COMMIT)], retirados=["apr-qualquer"])
    bancada = montar_bancada(tmp_path, roteiro)

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    estado = estado_do_goal(bancada)
    assert ids_dos_aprendizados(bancada) == []
    conferencia_do_m1 = next(v for v in estado.verificacoes if v.marco == "M1" and v.tipo == "conferencia")
    assert conferencia_do_m1.propriedades["propostas_descartadas"] == {"propostas": 1, "retiradas": 1}
    assert "aprendizados_propostos" not in conferencia_do_m1.propriedades
    assert "propostas_descartadas" not in estado.verificacoes[0].propriedades


def test_conferencia_final_retira_a_proposta_que_a_correcao_tornou_falsa_nominal(tmp_path: Path) -> None:
    """T5c.5: o id em `retirados` ganha o numero da verificacao que o retirou; a conferencia tambem propoe a sua."""
    roteiro = roteiro_completo()
    roteiro["verificador"][0] = com(roteiro["verificador"][0], aprendizados=[proposta("O README nao tem exemplo", PRIMEIRA)])
    roteiro["verificador"][1] = com(roteiro["verificador"][1], retirados=[APR_1], aprendizados=[proposta("Rode verificar.py na raiz", COMMIT)])
    bancada = montar_bancada(tmp_path, roteiro)

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    view = bancada.kernel.obter_view()
    retirado, novo = view.obter_no(APR_1), view.obter_no("apr-goal-soma-v2-1")
    conferencia = bancada.chamadas("conferencia")[0]["stdin"]
    assert "## Propostas pendentes deste Goal" in conferencia and f"- {APR_1}: O README nao tem exemplo" in conferencia
    assert retirado is not None and retirado.obter_propriedade("retirado_na_verificacao") == 2
    assert novo is not None and novo.obter_propriedade("retirado_na_verificacao") is None and novo.obter_propriedade("proposto_na_verificacao") == 2


def test_verificacao_sem_proposta_grava_como_antes_nominal(tmp_path: Path) -> None:
    """T5c.7: sem `aprendizados`, nenhum Aprendizado e nenhuma propriedade nova na Evidence."""
    bancada = montar_bancada(tmp_path, roteiro_completo())

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    assert ids_dos_aprendizados(bancada) == []
    assert all("aprendizados_propostos" not in v.propriedades and "propostas_descartadas" not in v.propriedades for v in estado_do_goal(bancada).verificacoes)


def test_a_verificacao_retomada_por_proposta_recusada_grava_um_lote_so_nominal(tmp_path: Path) -> None:
    """T5c.6: a saida recusada e refeita na mesma sessao grava a proposta certa uma vez, sem duplicar o aprendizado."""
    roteiro = roteiro_completo()
    certa = com(roteiro["verificador"][0], aprendizados=[proposta("Uma coisa que vale", COMMIT)])
    roteiro["verificador"][0] = com(roteiro["verificador"][0], aprendizados=[proposta("Uma coisa que vale", "art-task-outro-f1-t1")])
    roteiro["verificador"].insert(1, certa)
    bancada = montar_bancada(tmp_path, roteiro)

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    assert len(bancada.chamadas("verificador")) == 2
    assert ids_dos_aprendizados(bancada) == [APR_1] and origens_de(bancada, APR_1) == {COMMIT}
