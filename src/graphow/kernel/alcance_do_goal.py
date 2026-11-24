"""O alcance do lote do orquestrador num Goal sem a Sessao (T4f3), apartado para o contrato caber no limite do arquivo.

Na forma nova o Goal pende do Projeto por `contem`, e o livro-razão pende do
Goal por `contem` (a Task segue também com `decompoe`). O alcance é o Goal, o que
ele contém e o Projeto acima dele. Um nó só entra no alcance se já estava contido
no Goal, ou se nasce neste lote pendurado no que está contido: o lote não puxa
para dentro um nó que já existe fora do Goal, e o Projeto só é ponta de uma
`contem` que pendura o Goal que o próprio lote cria.

O humano que gravou um nó contido (a Decision e o Critério do gerente) fica na
mesma posição de antes: `proprios` guarda só o que o orquestrador criou, e só
entre eles as arestas do lote circulam. A porta estreita (`fere`, `deriva_de`) e
as derivadas do Critério seguem no contrato.
"""

from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from graphow.core.models import GrafoEstado
from graphow.core.types import PapelAutor, TipoAresta

Aresta = tuple[str, str, str]

ARESTAS_DE_CONTENCAO_DO_GOAL: frozenset[str] = frozenset({TipoAresta.CONTEM.value, TipoAresta.DECOMPOE.value})


def acima_de(no: str, arestas: Sequence[Aresta]) -> frozenset[str]:
    """O que contém o nó, subindo pelas arestas `contem`: o Setor e o Projeto dele."""
    pais: dict[str, set[str]] = defaultdict(set)
    for tipo, origem, destino in arestas:
        if tipo == TipoAresta.CONTEM.value:
            pais[destino].add(origem)
    return _alcancar(no, pais)


def _alcancar(inicio: str, vizinhos: dict[str, set[str]]) -> frozenset[str]:
    """Os nós a que se chega de `inicio` seguindo `vizinhos`, sem contar o início."""
    vistos: set[str] = set()
    fila = list(vizinhos[inicio])
    while fila:
        atual = fila.pop()
        if atual not in vistos:
            vistos.add(atual)
            fila.extend(vizinhos[atual])
    return frozenset(vistos - {inicio})


def _novos_contidos(goal: str, contidos: frozenset[str], novas: Iterable[Aresta], *, criados: frozenset[str]) -> frozenset[str]:
    """Os nós que o lote cria pendurados no Goal ou no que ele contém, e que ainda não entraram."""
    pendurados = {
        destino for tipo, origem, destino in novas
        if tipo in ARESTAS_DE_CONTENCAO_DO_GOAL and (origem == goal or origem in contidos) and destino in criados
    }
    return frozenset(pendurados - contidos)


@dataclass(frozen=True)
class AlcanceDoGoal:
    """O Goal do lote, o que ele contém (e quais desses são do orquestrador) e o que o contém."""

    goal: str
    contidos: frozenset[str]
    proprios: frozenset[str]
    acima: frozenset[str]

    @classmethod
    def montar(cls, goal: str, estado: GrafoEstado, novas: Sequence[Aresta], *, criados: frozenset[str]) -> "AlcanceDoGoal":
        """O alcance a partir do estado de antes e das arestas e nós novos do lote."""
        existentes = [(a.tipo.value, a.origem_id, a.destino_id) for a in estado.arestas.values()]
        filhos: dict[str, set[str]] = defaultdict(set)
        for tipo, origem, destino in existentes:
            if tipo in ARESTAS_DE_CONTENCAO_DO_GOAL:
                filhos[origem].add(destino)
        contidos = _alcancar(goal, filhos)
        while novos := _novos_contidos(goal, contidos, novas, criados=criados):
            contidos = contidos | novos
        pendura_o_goal = [aresta for aresta in novas if aresta[2] == goal and goal in criados]
        proprios = frozenset(id_no for id_no in contidos if _e_do_orquestrador(id_no, estado, criados))
        return cls(goal, contidos, proprios, acima_de(goal, [*existentes, *pendura_o_goal]))

    def dentro(self, id_no: str) -> bool:
        """O nó é o Goal do lote, algo que ele contém ou o que o contém."""
        return id_no == self.goal or id_no in self.contidos or id_no in self.acima

    def motivo_da_aresta(self, tipo: str, origem: str, destino: str, *, governa: bool) -> str:
        """Por que a aresta fica fora da forma nova; vazio quando cabe: entre o Goal e o que o orquestrador criou nele."""
        if tipo == TipoAresta.PRODUZ.value:
            return f"no Goal {self.goal} nada produz: o Goal contem o que o laco grava"
        internos = {self.goal} | self.proprios
        permitidos = internos | self.acima if tipo == TipoAresta.CONTEM.value else internos
        fora = next((ponta for ponta in (origem, destino) if ponta not in permitidos and not (governa and ponta == destino)), "")
        if fora:
            return f"a aresta {tipo} liga {origem} a {destino}, e '{fora}' esta fora do Goal que o lote conduz ({self.goal})"
        if tipo == TipoAresta.CONTEM.value and not self._contencao_do_desenho(origem, destino):
            return f"a aresta contem liga so o Projeto ao Goal que o lote cria e o Goal ao que ele contem ({self.goal})"
        return ""

    def _contencao_do_desenho(self, origem: str, destino: str) -> bool:
        """O Projeto pendura o Goal, ou o Goal (ou o que ele contém) pendura um nó que ele contém."""
        pendura_o_goal = origem in self.acima and destino == self.goal
        return pendura_o_goal or (origem in self.contidos | {self.goal} and destino in self.contidos)


def _e_do_orquestrador(id_no: str, estado: GrafoEstado, criados: frozenset[str]) -> bool:
    """O nó nasce neste lote ou foi criado pelo orquestrador."""
    no = estado.nos.get(id_no)
    return id_no in criados or (no is not None and no.proveniencia.papel == PapelAutor.ORQUESTRADOR.value)
