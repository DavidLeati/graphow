"""A Decision que a sessão grava sem Goal: produzida pela Sessao, como a Evidence.

A decisão do Goal pende dele por `contem` e o orienta (mcp/goal_do_gerente.py).
A da sessão é a escolha com motivo que ela fez enquanto trabalhava, antes de
haver Goal, e pende da Sessao por `produz`: nenhum `contem` e nenhum `orienta`.
`substitui` aponta a Decision que ela troca, qualquer que seja o dono dela.
"""

from collections.abc import Mapping
from typing import Any

from graphow.core import aceite as a
from graphow.core.types import TipoAresta, TipoNo
from graphow.kernel.patch_models import ItemPatch
from graphow.mcp.goal_do_gerente import ArgumentoRecusado, id_livre
from graphow.orquestrador.livro_razao import aresta, no
from graphow.projection.graph_view import GrafoView


def operacoes_de_decisao_da_sessao(view: GrafoView, id_sessao: str, decisao: Mapping[str, Any]) -> tuple[list[ItemPatch], str]:
    """A Decision produzida pela Sessao, com o motivo, e o id dela; `substitui` aponta a que ela troca."""
    substituida = str(decisao.get("substitui") or "")
    if substituida:
        _recusar_se_nao_e_decisao(view, substituida)
    id_decisao = id_livre(view, f"dec-{id_sessao}")
    tipo = str(decisao.get(a.CAMPO_TIPO_DA_DECISION) or a.TIPO_DECISAO)
    propriedades = {a.CAMPO_TEXTO: decisao["texto"], "motivo": decisao["motivo"], a.CAMPO_TIPO_DA_DECISION: tipo}
    operacoes = [no(id_decisao, TipoNo.DECISION, str(decisao["texto"]), propriedades=propriedades), aresta(id_sessao, id_decisao, TipoAresta.PRODUZ)]
    if substituida:
        operacoes.append(aresta(id_decisao, substituida, TipoAresta.SUBSTITUI))
    return operacoes, id_decisao


def _recusar_se_nao_e_decisao(view: GrafoView, id_decisao: str) -> None:
    """A Decision que ela substitui existe; qualquer outro id é recusado com o campo."""
    alvo = view.obter_no(id_decisao)
    if alvo is None or alvo.tipo != TipoNo.DECISION:
        raise ArgumentoRecusado("o id nao e de uma Decision que existe", {"campo": "substitui", "valor": id_decisao})
