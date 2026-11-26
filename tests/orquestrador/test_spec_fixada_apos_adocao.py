"""Achado A da revisão do T4g1: depois que o laço adota o Goal, a spec dele está fixada e o que a mudaria é recusado."""

from typing import Any

import pytest

from graphow.orquestrador.contexto_do_laco import MotivoDaParada, OpcoesDoLaco

from tests.mcp.apoio_goal_do_gerente import argumentos_do_goal, servidor_do_humano
from tests.orquestrador.apoio_laco import Bancada, montar_bancada, roteiro_completo

NOVO_CRITERIO: dict[str, str] = {"codigo": "C3", "texto": "somar(-1, 1) devolve 0", "verificacao": "teste"}
NOVA_DECISAO: dict[str, str] = {"texto": "so inteiros", "motivo": "o time pediu", "tipo": "restricao"}


@pytest.fixture(scope="module")
def adotado(tmp_path_factory: pytest.TempPathFactory) -> tuple[Bancada, str]:
    """O Goal do gerente adotado pelo laço e parado no portão do plano (o claude é o falso roteirizado)."""
    bancada = montar_bancada(tmp_path_factory.mktemp("adotado"), roteiro_completo())
    id_goal = servidor_do_humano(bancada.kernel).executar_ferramenta("definir_goal", argumentos_do_goal(str(bancada.repositorio)))["id_goal"]
    parada = bancada.orquestrador().rodar(id_goal, OpcoesDoLaco(), bancada.repositorio)
    assert parada.motivo == MotivoDaParada.AGUARDANDO_APROVACAO, parada.mensagem
    return bancada, id_goal


def _foto(bancada: Bancada, id_goal: str) -> tuple[Any, ...]:
    """O que a recusa não pode mexer: o Goal e a contagem de nós e arestas."""
    view = bancada.kernel.obter_view()
    goal = view.obter_no(id_goal)
    assert goal is not None
    return goal.rotulo, dict(goal.propriedades), len(view.listar_todos_os_nos()), len(view.listar_todas_as_arestas())


@pytest.mark.parametrize(
    ("campos", "campo"),
    [
        ({"titulo": "Somar inteiros"}, "titulo"),
        ({"descricao": "outra descricao"}, "descricao"),
        ({"criterios": [NOVO_CRITERIO]}, "criterios"),
        ({"decisoes": [NOVA_DECISAO]}, "decisoes"),
        ({"fora_do_escopo": ["somar decimais"]}, "fora_do_escopo"),
        ({"em_aberto": "negativos entram?"}, "em_aberto"),
    ],
)
def test_definir_goal_adotado_recusa_o_campo_da_spec_e_nao_grava_edge_case(adotado: tuple[Bancada, str], campos: dict[str, Any], campo: str) -> None:
    """A spec fixada: o campo que entra nela volta recusado (`erro`) com o nome, o motivo e o caminho; o grafo não muda."""
    bancada, id_goal = adotado
    antes = _foto(bancada, id_goal)

    resposta = servidor_do_humano(bancada.kernel).executar_ferramenta("definir_goal", {"id_goal": id_goal, **campos})

    erro = resposta.get("erro", "")
    assert resposta["sucesso"] is False and f"campo={campo}" in erro and "adotado pelo orquestrador" in erro and "fixada" in erro, resposta
    assert ("--retirar-criterio" in erro) == (campo == "criterios") and ("Goal novo" in erro) == (campo != "criterios"), erro
    assert _foto(bancada, id_goal) == antes


def test_registrar_decisao_no_goal_adotado_e_recusada_e_nao_grava_edge_case(adotado: tuple[Bancada, str]) -> None:
    """A decisão e a restrição novas não chegariam ao plano: `registrar_decisao` é recusada com o caminho."""
    bancada, id_goal = adotado
    antes = _foto(bancada, id_goal)

    resposta = servidor_do_humano(bancada.kernel).executar_ferramenta("registrar_decisao", {"id_goal": id_goal, **NOVA_DECISAO})

    erro = resposta.get("erro", "")
    assert resposta["sucesso"] is False and "campo=id_goal" in erro and "adotado pelo orquestrador" in erro and "Goal novo" in erro, resposta
    assert _foto(bancada, id_goal) == antes
