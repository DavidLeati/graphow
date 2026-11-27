"""O modo que o laço usa num Goal novo, lido do grafo sem gravar nada, e a linha que o diz.

A ordem é a de `core/modo_do_projeto.py`: o `--modo` do pedido, o `modo` do
Projeto, a conversão da governança antiga (o preset do Projeto, depois o do nó
`governanca-global`) e, sem nenhum dos três, `supervisionado`. Quem grava o
modo, com a origem, é a configuração do Goal (`orquestrador/entrada_do_goal.py`).
"""

from collections.abc import Mapping
from typing import Any

from graphow.core.modo_do_projeto import ID_DO_NO_GLOBAL_ANTIGO, ModoEscolhido, escolher_modo
from graphow.orquestrador import modelo_do_goal as m
from graphow.projection.graph_view import GrafoView


def modo_do_goal(view: GrafoView, id_projeto: str, pedido: str | None) -> ModoEscolhido:
    """O modo do Goal novo no Projeto dado (que pode ainda não existir), com a origem dita."""
    return escolher_modo(pedido, _propriedades(view, id_projeto), _propriedades(view, ID_DO_NO_GLOBAL_ANTIGO), id_projeto=id_projeto)


def linha_do_modo(configuracao: m.ConfiguracaoDoGoal) -> str:
    """`Modo autonomo (origem: ...)`; o Goal gravado sem origem (o de antes) diz só o modo."""
    origem = f" (origem: {configuracao.origem_do_modo})" if configuracao.origem_do_modo else ""
    return f"Modo {configuracao.modo}{origem}"


def _propriedades(view: GrafoView, id_no: str) -> Mapping[str, Any] | None:
    """As propriedades do nó, ou None quando ele não existe."""
    no = view.obter_no(id_no)
    return None if no is None else no.propriedades
