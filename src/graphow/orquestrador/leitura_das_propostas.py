"""O que a verificação final lê do grafo para conferir e pedir as propostas de aprendizado.

Reúne, num valor só, as origens que uma proposta pode citar, as afirmações dos
aprendizados vigentes que alcançam o Goal (orquestrador/aprendizados_do_goal.py)
e as propostas pendentes do próprio Goal: o Aprendizado que o Goal contém, sem
promoção e que nenhuma conferência retirou. O que a consolidação pode absorver
vem de orquestrador/consolidacao_do_projeto.py.
"""

from dataclasses import dataclass

from graphow.core.models import NoGrafo
from graphow.core.types import TipoAresta, TipoNo
from graphow.orquestrador import modelo_do_goal as m
from graphow.orquestrador.aprendizados_do_goal import vigentes_que_alcancam
from graphow.orquestrador.consolidacao_do_projeto import ConsolidacaoPedida, consolidacao_do_goal
from graphow.orquestrador.leitura_do_goal import EstadoDoGoal
from graphow.orquestrador.propostas_de_aprendizado import chave_da_afirmacao
from graphow.projection.graph_view import GrafoView


@dataclass(frozen=True)
class NoCitavel:
    """Um nó que uma proposta pode citar, ou que a conferência pode retirar: o id e o texto que o descreve."""

    id: str
    texto: str


@dataclass(frozen=True)
class ContextoDasPropostas:
    """As origens possíveis, os vigentes e as propostas pendentes do Goal, no momento da verificação."""

    propria: str
    commits: tuple[NoCitavel, ...] = ()
    achados: tuple[NoCitavel, ...] = ()
    vigentes: tuple[NoCitavel, ...] = ()
    pendentes: tuple[NoCitavel, ...] = ()
    consolidacao: ConsolidacaoPedida = ConsolidacaoPedida()

    @property
    def ids_de_origem(self) -> frozenset[str]:
        """Os ids que `origem` aceita."""
        return frozenset({self.propria, *(no.id for no in (*self.commits, *self.achados))})

    @property
    def ids_pendentes(self) -> frozenset[str]:
        """Os ids que `retirados` aceita."""
        return frozenset(no.id for no in self.pendentes)

    def vigente_com(self, chave: str) -> str:
        """O id do vigente que diz a mesma coisa que a chave; vazio quando nenhum."""
        return next((no.id for no in self.vigentes if chave_da_afirmacao(no.texto) == chave), "")

    def pendente_com(self, chave: str) -> str:
        """O id da proposta pendente que diz a mesma coisa que a chave; vazio quando nenhuma."""
        return next((no.id for no in self.pendentes if chave_da_afirmacao(no.texto) == chave), "")


def contexto_das_propostas(view: GrafoView, estado: EstadoDoGoal, numero: int) -> ContextoDasPropostas:
    """O contexto da verificação de número dado: lê o grafo agora, sem gravar."""
    id_goal = estado.id_goal
    return ContextoDasPropostas(
        propria=m.id_da_verificacao(id_goal, numero),
        commits=tuple(NoCitavel(no.id, no.rotulo) for no in _contidos(view, id_goal, TipoNo.ARTIFACT)),
        achados=tuple(NoCitavel(achado.id, achado.texto("titulo")) for v in estado.verificacoes for achado in v.achados),
        vigentes=tuple(NoCitavel(no.id, _afirmacao(no)) for no in vigentes_que_alcancam(view, id_goal)),
        pendentes=tuple(NoCitavel(no.id, _afirmacao(no)) for no in propostas_pendentes(view, id_goal)),
        consolidacao=consolidacao_do_goal(view, id_goal),
    )


def propostas_pendentes(view: GrafoView, id_goal: str) -> tuple[NoGrafo, ...]:
    """Os Aprendizados que o Goal contém, sem promoção e não retirados, do mais antigo para o mais novo."""
    pendentes = [no for no in aprendizados_contidos(view, id_goal) if not view.obter_arestas_saida(no.id, TipoAresta.VALE_PARA) and not _retirado(no)]
    return tuple(sorted(pendentes, key=lambda no: (no.ordem.seq_criacao, no.id)))


def aprendizados_contidos(view: GrafoView, id_goal: str) -> tuple[NoGrafo, ...]:
    """Todos os Aprendizados que o Goal contém, do mais antigo para o mais novo, promovidos ou não."""
    return _contidos(view, id_goal, TipoNo.APRENDIZADO)


def _contidos(view: GrafoView, id_goal: str, tipo: TipoNo) -> tuple[NoGrafo, ...]:
    """Os nós do tipo dado que o Goal contém."""
    nos = (view.obter_no(aresta.destino_id) for aresta in view.obter_arestas_saida(id_goal, TipoAresta.CONTEM))
    return tuple(sorted((no for no in nos if no is not None and no.tipo == tipo), key=lambda no: (no.ordem.seq_criacao, no.id)))


def _retirado(no: NoGrafo) -> bool:
    """Uma conferência retirou a proposta."""
    return no.obter_propriedade(m.CAMPO_RETIRADO_NA_VERIFICACAO) is not None


def _afirmacao(no: NoGrafo) -> str:
    """A afirmação do aprendizado; sem ela, o rótulo."""
    return str(no.obter_propriedade("afirmacao") or no.rotulo)
