"""As dúvidas de um Goal ou de um repositório, lidas do grafo.

A dúvida do laço (a Question que bloqueia uma fatia) pende do Goal por `contem`;
a dos Goals de antes das ontologia 2.0, da Sessao `orq-sessao-<goal>` por `produz`.
`nos_do_goal` lê as duas formas.
"""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from graphow.core.types import StatusQuestion, TipoAresta, TipoNo
from graphow.mcp.descricao_da_questao import DescricaoQuestao
from graphow.mcp.goal_do_gerente import ArgumentoRecusado, goal_existente
from graphow.orquestrador.nos_do_goal import nos_do_goal
from graphow.projection.graph_view import GrafoView
from graphow.projection.projeto_do_repositorio import projeto_do_caminho


def goals_do_pedido(view: GrafoView, argumentos: Mapping[str, Any]) -> list[str]:
    """O Goal pedido, ou os Goals do Projeto do repositório; sem um nem outro, o pedido é recusado."""
    id_goal, repositorio = str(argumentos.get("id_goal") or ""), str(argumentos.get("repositorio") or "")
    if id_goal:
        goal_existente(view, id_goal)
        return [id_goal]
    if not repositorio:
        raise ArgumentoRecusado("informe o Goal ou o repositorio", {"campo": "id_goal", "ou": "repositorio"})
    projeto = projeto_do_caminho(Path(repositorio), view)
    contidos = (view.obter_no(aresta.destino_id) for aresta in view.obter_arestas_saida(projeto.id, TipoAresta.CONTEM)) if projeto.existe else ()
    return [no.id for no in contidos if no is not None and no.tipo == TipoNo.GOAL]


def questoes_dos_goals(view: GrafoView, ids_goal: list[str]) -> list[dict[str, str]]:
    """As Questions de cada Goal, na ordem em que nasceram, com o Goal e a fatia que cada uma bloqueia."""
    pares = [(id_goal, no) for id_goal in ids_goal for no in nos_do_goal(view, id_goal)]
    return [
        {**DescricaoQuestao.de_no(no).em_dicionario(), "id_goal": id_goal, "fatia": str(no.obter_propriedade("fatia") or "")}
        for id_goal, no in pares
        if no.tipo == TipoNo.QUESTION
    ]


def ha_questao_aberta(questoes: list[dict[str, str]]) -> bool:
    """Alguma das dúvidas segue aberta."""
    return any(questao["status"] == StatusQuestion.ABERTA.value for questao in questoes)
