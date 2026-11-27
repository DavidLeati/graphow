"""T4j1.4: os portões humanos do laço, um teste com nome próprio cada, e os dois que o modo autônomo abre.

Os quatro portões de `fase-4.md`: a aprovação do plano e dos testes de aceite e a integração na base, que são do modo
supervisionado, e a resposta a dúvida e a escrita sobre Decisão e Critério do humano, que são do humano em qualquer modo.
No autônomo, o laço aprova o plano e integra. O par com o que o kernel impõe é tests/kernel/test_portoes_humanos.py.
"""

import copy
from pathlib import Path
from typing import Any

import pytest

from graphow.core import aceite as a
from graphow.core.types import TipoNo
from graphow.orquestrador import modelo_do_goal as m
from graphow.orquestrador.contexto_do_laco import MotivoDaParada, OpcoesDoLaco, Parada
from graphow.orquestrador.leitura_do_goal import ler_estado
from graphow.projection.graph_view import GrafoView

from tests.mcp.apoio_goal_do_gerente import argumentos_do_goal, servidor_do_humano
from tests.orquestrador.apoio_git import git
from tests.orquestrador.apoio_laco import PLANO, Bancada, ate_o_portao_aprovado, montar_bancada, roteiro_completo, verificacao

AUTONOMO: OpcoesDoLaco = OpcoesDoLaco(modo="autonomo")
DO_HUMANO: frozenset[TipoNo] = frozenset({TipoNo.CRITERIO, TipoNo.DECISION, TipoNo.CONSTRAINT})


@pytest.fixture(scope="module")
def autonomo_completo(tmp_path_factory: pytest.TempPathFactory) -> tuple[Bancada, Parada]:
    """Uma corrida inteira no modo autônomo, compartilhada pelos dois testes do que o autônomo abre."""
    bancada = montar_bancada(tmp_path_factory.mktemp("portoes-autonomo"), roteiro_completo())
    return bancada, bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)


def _o_que_o_humano_escreveu(view: GrafoView) -> dict[str, tuple[str, dict[str, Any]]]:
    """Rótulo e propriedades de cada Critério, Decisão e restrição do humano, sem as derivadas do Critério (que são do laço)."""
    return {
        no.id: (no.rotulo, {k: v for k, v in no.propriedades.items() if k not in a.PROPRIEDADES_DERIVADAS_DO_CRITERIO})
        for no in view.listar_todos_os_nos()
        if no.tipo in DO_HUMANO and no.proveniencia.papel == "humano"
    }


def test_portao_da_aprovacao_do_plano_e_dos_testes_no_supervisionado_nominal(tmp_path: Path) -> None:
    """No supervisionado o laço planeja, escreve os testes e para: nenhuma fatia roda sem a aprovação do humano."""
    bancada = montar_bancada(tmp_path, roteiro_completo())

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, OpcoesDoLaco())

    assert parada.motivo == MotivoDaParada.AGUARDANDO_APROVACAO, parada.mensagem
    assert "--aprovar-plano" in parada.mensagem
    assert bancada.chamadas("executor") == [] and [c["papel"] for c in bancada.chamadas()] == ["planejador", "aceite"]
    estado = ler_estado(bancada.kernel.obter_view(), "goal-soma")
    assert estado is not None and not estado.plano_aprovado and m.CAMPO_APROVACAO_DO_PLANO not in estado.propriedades


def test_portao_da_integracao_na_base_no_supervisionado_nominal(tmp_path: Path) -> None:
    """No supervisionado, com tudo verificado, o laço não integra: a base fica onde estava e o Goal espera o humano."""
    roteiro = roteiro_completo()
    roteiro["verificador"] = [verificacao("atende")]
    roteiro["executor"] = roteiro["executor"][:2]
    bancada = montar_bancada(tmp_path, roteiro)
    orquestrador = ate_o_portao_aprovado(bancada)
    base_antes = git(bancada.repositorio, "rev-parse", "main").strip()

    parada = orquestrador.rodar("goal-soma", OpcoesDoLaco())

    assert parada.motivo == MotivoDaParada.PRONTO_PARA_INTEGRAR, parada.mensagem
    assert git(bancada.repositorio, "rev-parse", "main").strip() == base_antes
    estado = ler_estado(bancada.kernel.obter_view(), "goal-soma")
    assert estado is not None and not estado.fechado and not estado.propriedades.get(m.CAMPO_INTEGRADO_EM)


def test_portao_da_resposta_a_duvida_continua_humano_no_autonomo_nominal(tmp_path: Path) -> None:
    """A dúvida aberta no supervisionado segue esperando o humano quando o Goal passa para o autônomo: o laço não a responde."""
    plano = copy.deepcopy(PLANO)
    plano["fatias"][1]["depende_de"] = []
    roteiro = roteiro_completo()
    roteiro["planejador"] = [{"saida": plano, "custo": 0.4}]
    duvida = {"saida": {"status": "duvida", "resumo": "parei", "arquivos": [], "testes": [], "duvida": "Inteiros ou decimais?"},
              "arquivos": {"rascunho.py": "x = 1\n"}, "custo": 0.1}
    roteiro["executor"] = [duvida, roteiro["executor"][1], roteiro["executor"][0], roteiro["executor"][2]]
    bancada = montar_bancada(tmp_path, roteiro)
    orquestrador = ate_o_portao_aprovado(bancada)
    assert orquestrador.rodar("goal-soma", OpcoesDoLaco()).motivo == MotivoDaParada.AGUARDANDO_RESPOSTA

    parada = orquestrador.rodar("goal-soma", AUTONOMO)

    assert parada.motivo == MotivoDaParada.AGUARDANDO_RESPOSTA and "Inteiros ou decimais?" in parada.mensagem
    estado = ler_estado(bancada.kernel.obter_view(), "goal-soma")
    assert estado is not None and estado.configuracao is not None and estado.configuracao.modo == "autonomo"
    duvida = estado.pausadas()[0].duvida_aberta
    assert duvida is not None and duvida.aberta
    assert bancada.kernel.obter_view().obter_no(duvida.id).obter_propriedade("status") == "aberta"


def test_portao_da_escrita_sobre_decisao_e_criterio_do_humano_no_autonomo_nominal(tmp_path: Path) -> None:
    """O Goal do gerente, conduzido do começo ao fim no autônomo, deixa o texto da Decisão e do Critério do humano como ele o escreveu."""
    bancada = montar_bancada(tmp_path, roteiro_completo())
    servidor = servidor_do_humano(bancada.kernel)
    id_goal = servidor.executar_ferramenta("definir_goal", argumentos_do_goal(str(bancada.repositorio)))["id_goal"]
    antes = _o_que_o_humano_escreveu(bancada.kernel.obter_view())

    parada = bancada.orquestrador().rodar(id_goal, AUTONOMO, bancada.repositorio)

    assert antes and len(antes) >= 4
    assert parada.fechou, parada.mensagem
    assert _o_que_o_humano_escreveu(bancada.kernel.obter_view()) == antes


def test_o_laco_aprova_o_plano_no_autonomo_sem_o_humano_nominal(autonomo_completo: tuple[Bancada, Parada]) -> None:
    """T4j1.4: no autônomo o laço passa o portão do plano e dos testes sozinho: a fatia roda e o Goal não guarda aprovação do humano."""
    bancada, parada = autonomo_completo

    assert parada.fechou, parada.mensagem
    assert len(bancada.chamadas("executor")) >= 2
    estado = ler_estado(bancada.kernel.obter_view(), "goal-soma")
    assert estado is not None and m.CAMPO_APROVACAO_DO_PLANO not in estado.propriedades


def test_o_laco_integra_na_base_no_autonomo_sem_o_humano_nominal(autonomo_completo: tuple[Bancada, Parada]) -> None:
    """T4j1.4: no autônomo o laço faz o fast-forward da base: o commit do Goal chega à main e o Goal registra onde integrou."""
    bancada, parada = autonomo_completo

    assert parada.fechou, parada.mensagem
    estado = ler_estado(bancada.kernel.obter_view(), "goal-soma")
    assert estado is not None and estado.propriedades.get(m.CAMPO_INTEGRADO_EM)
    assert git(bancada.repositorio, "rev-parse", "main").strip() == git(bancada.repositorio, "rev-parse", "graphow/soma").strip()
