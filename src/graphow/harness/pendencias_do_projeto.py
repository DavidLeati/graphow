"""O que está em aberto num Projeto: os Goals sem conclusão nem cancelamento, as dúvidas abertas e o que a sessão anterior deixou.

A busca desce do Projeto por `contem`, `produz` e `decompoe`, num índice montado
numa passada só pelas arestas: o grafo do dono tem milhares de nós, e perguntar
os filhos de cada um custaria uma passada por pergunta. Serve às formas de
contenção que convivem: o Goal e a Sessao pendurados no Projeto, e os que ainda
moram sob um Setor.
"""

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass

from graphow.core.aceite import STATUS_CANCELADO, STATUS_CONCLUIDO
from graphow.core.models import NoGrafo
from graphow.core.ontologia import ARESTAS_DE_CONTENCAO
from graphow.core.types import StatusQuestion, TipoNo
from graphow.projection.graph_view import GrafoView

STATUS_QUE_FECHAM_O_GOAL: frozenset[str] = frozenset({STATUS_CONCLUIDO, STATUS_CANCELADO})


@dataclass(frozen=True)
class DescendenciaDoProjeto:
    """Os nós abaixo de um Projeto pela contenção, achados uma vez e consultados por tipo."""

    nos: tuple[NoGrafo, ...]

    @classmethod
    def de(cls, id_projeto: str, view: GrafoView) -> "DescendenciaDoProjeto":
        """Desce do Projeto sem repetir nó: um ciclo na contenção não prende a busca."""
        filhos: dict[str, list[str]] = defaultdict(list)
        for aresta in view.listar_todas_as_arestas():
            if aresta.tipo in ARESTAS_DE_CONTENCAO:
                filhos[aresta.origem_id].append(aresta.destino_id)
        vistos: set[str] = {id_projeto}
        fronteira = [id_projeto]
        while fronteira:
            novos = [id_filho for id_pai in fronteira for id_filho in filhos[id_pai] if id_filho not in vistos]
            vistos.update(novos)
            fronteira = novos
        vistos.discard(id_projeto)
        achados = (view.obter_no(id_no) for id_no in sorted(vistos))
        return cls(nos=tuple(no for no in achados if no is not None))

    def do_tipo(self, tipo: TipoNo, onde: Callable[[NoGrafo], bool] = lambda no: True) -> tuple[NoGrafo, ...]:
        """Os nós do tipo que passam no filtro, na ordem de criação."""
        escolhidos = (no for no in self.nos if no.tipo == tipo and onde(no))
        return tuple(sorted(escolhidos, key=lambda no: (no.ordem.seq_criacao, no.id)))


def goal_esta_aberto(no: NoGrafo) -> bool:
    """O Goal que ninguém concluiu nem cancelou: sem status ou com qualquer status que não fecha."""
    return str(no.obter_propriedade("status", "")) not in STATUS_QUE_FECHAM_O_GOAL


def duvida_esta_aberta(no: NoGrafo) -> bool:
    """A Question que segue `aberta`; as antigas, sem status, contam como abertas."""
    return str(no.obter_propriedade("status", StatusQuestion.ABERTA.value)) == StatusQuestion.ABERTA.value
