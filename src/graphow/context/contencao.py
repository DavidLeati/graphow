"""O que pende de um nó pela contenção, de uma vez só.

A vista de um Projeto ou de um Goal precisa do conjunto inteiro que pende dele
(os Goals e as sessões do Projeto, as fatias e os achados do Goal, e os nós
legados que a vista só conta). Perguntar nó a nó por `obter_arestas_saida` varre
todas as arestas do grafo a cada pergunta; aqui o mapa de filhos sai de uma
passada e o fecho de uma pilha.
"""

from collections.abc import Mapping

from graphow.core.models import NoGrafo
from graphow.core.ontologia import ARESTAS_DE_CONTENCAO
from graphow.projection.graph_view import GrafoView


def descendentes(view: GrafoView, id_raiz: str) -> tuple[NoGrafo, ...]:
    """Tudo o que pende da raiz por `contem`, `produz` ou `decompoe`, sem ela, na ordem do log."""
    filhos = _mapear_filhos(view)
    alcancados: set[str] = {id_raiz}
    pilha: list[str] = [id_raiz]
    while pilha:
        ineditos = [filho for filho in filhos.get(pilha.pop(), ()) if filho not in alcancados]
        alcancados.update(ineditos)
        pilha.extend(ineditos)
    alcancados.discard(id_raiz)
    nos = (view.obter_no(id_no) for id_no in alcancados)
    return tuple(sorted((no for no in nos if no is not None), key=lambda no: (no.ordem.seq_criacao, no.id)))


def _mapear_filhos(view: GrafoView) -> Mapping[str, tuple[str, ...]]:
    """Os filhos de cada nó pelas arestas de contenção."""
    acumulado: dict[str, list[str]] = {}
    for aresta in view.estado.arestas.values():
        if aresta.tipo in ARESTAS_DE_CONTENCAO:
            acumulado.setdefault(aresta.origem_id, []).append(aresta.destino_id)
    return {origem: tuple(destinos) for origem, destinos in acumulado.items()}
