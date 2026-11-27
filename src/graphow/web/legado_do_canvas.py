"""O legado que o canvas deixa de fora quando a tela não o pede.

Dois grupos ficam de fora: os nós dos tipos que a escrita já não cria (Setor,
Note, Constraint, Run) e o que pende de um Setor, como as Sessoes que o hook
abria e tudo o que elas produziram. O banco do dono guarda os dois, o replay os
lê e o `legado=1` os devolve; sem ele a tela mostra o livro-razão e as Sessoes
penduradas direto no Projeto. O nó Governanca não entra na conta: nunca é
desenhado, com ou sem o legado.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from graphow.core.ontologia import TIPOS_LEGADOS
from graphow.core.types import TipoNo
from graphow.projection.graph_view import GrafoView

TIPOS_DO_LEGADO_NA_TELA: frozenset[TipoNo] = TIPOS_LEGADOS - {TipoNo.GOVERNANCA}


@dataclass(frozen=True)
class LegadoDoGrafo:
    """Os ids do legado: os de tipo legado e os que pendem de um Setor sem ser de tipo legado.

    `do_livro` conta os nós que a tela desenha sem pedir o legado, para a raiz
    da árvore dizer o total dela.
    """

    por_tipo: frozenset[str] = frozenset()
    sob_setor: frozenset[str] = frozenset()
    do_livro: int = 0

    def contem(self, id_no: str) -> bool:
        """Indica que o nó é legado, por tipo ou por pender de um Setor."""
        return id_no in self.por_tipo or id_no in self.sob_setor

    def em_dicionario(self, incluido: bool) -> dict[str, Any]:
        """O bloco `legado` do `recorte`: quantos nós ficaram de fora e por quê, e o total de cada lado."""
        por_tipo = 0 if incluido else len(self.por_tipo)
        sob_setor = 0 if incluido else len(self.sob_setor)
        return {
            "incluido": incluido, "por_tipo": por_tipo, "sob_setor": sob_setor, "total_oculto": por_tipo + sob_setor,
            "total_do_livro": self.do_livro, "total_legado": len(self.por_tipo) + len(self.sob_setor),
        }


def levantar_legado(view: GrafoView, mapa_setores: Mapping[str, str]) -> LegadoDoGrafo:
    """Separa o legado do grafo: o tipo dos nós e o Setor que os contém."""
    por_tipo = frozenset(no.id for no in view.listar_todos_os_nos() if no.tipo in TIPOS_DO_LEGADO_NA_TELA)
    sob_setor = frozenset(
        id_no for id_no in mapa_setores
        if id_no not in por_tipo and (no := view.obter_no(id_no)) is not None and no.tipo != TipoNo.GOVERNANCA
    )
    legado = por_tipo | sob_setor
    do_livro = sum(1 for no in view.listar_todos_os_nos() if no.tipo != TipoNo.GOVERNANCA and no.id not in legado)
    return LegadoDoGrafo(por_tipo=por_tipo, sob_setor=sob_setor, do_livro=do_livro)
