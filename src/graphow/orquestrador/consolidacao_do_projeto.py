"""O que a verificação final lê do Projeto para pedir e conferir a consolidação dos aprendizados vigentes (T5g).

O Projeto do Goal precisa de consolidação quando passa de
`LIMITE_DE_VIGENTES_POR_ALCANCE` vigentes ou quando o arquivo de conhecimento,
com todas as entradas por extenso, passaria de 8 KB, e nenhum vigente tem um
substituto à espera de promoção (o mesmo cálculo do SessionStart e da tela).
O gatilho conta os vigentes de antes do fechamento, não os que o fechamento vai
promover: um Projeto pode passar do limite num Goal e só consolidar no seguinte.

Os que a consolidação pode absorver são os vigentes do Projeto que ninguém
substituiu: a leitura é só de texto, e nada é gravado.
"""

from dataclasses import dataclass

from graphow.context.memoria import CAMPO_COMO_APLICAR, origens_de, substitutos_de
from graphow.context.pendencias_de_memoria import LIMITE_DE_VIGENTES_POR_ALCANCE
from graphow.kernel.rastreio_projeto import RastreadorProjetoAncestral
from graphow.notas.conhecimento import conhecimento_passa_do_limite, vigentes_do_projeto
from graphow.projection.graph_view import GrafoView


@dataclass(frozen=True)
class VigenteDoProjeto:
    """Um vigente do Projeto que a consolidação pode absorver: o id, o que diz, como aplicar e as origens dele."""

    id: str
    afirmacao: str
    como_aplicar: str
    origens: tuple[str, ...]


@dataclass(frozen=True)
class ConsolidacaoPedida:
    """O Projeto do Goal: se a consolidação é pedida, por que, e o que ela pode absorver."""

    pedida: bool = False
    motivo: str = ""
    vigentes: tuple[VigenteDoProjeto, ...] = ()

    @property
    def ids(self) -> frozenset[str]:
        """Os ids que `substitui` aceita."""
        return frozenset(vigente.id for vigente in self.vigentes)

    def vigente(self, id_no: str) -> VigenteDoProjeto | None:
        """O vigente de id dado; nenhum quando ele não pode ser absorvido."""
        return next((vigente for vigente in self.vigentes if vigente.id == id_no), None)


def consolidacao_do_goal(view: GrafoView, id_goal: str) -> ConsolidacaoPedida:
    """A consolidação do Projeto do Goal, lida do grafo agora; vazia quando o Goal não tem Projeto."""
    projeto = RastreadorProjetoAncestral().rastrear(id_goal, view.estado)
    return ConsolidacaoPedida() if projeto is None else consolidacao_do_projeto(view, projeto)


def consolidacao_do_projeto(view: GrafoView, projeto: str) -> ConsolidacaoPedida:
    """A consolidação do Projeto dado, lida do grafo agora."""
    vigentes = vigentes_do_projeto(view, projeto)
    livres = tuple(
        VigenteDoProjeto(no.id, str(no.obter_propriedade("afirmacao") or no.rotulo), str(no.obter_propriedade(CAMPO_COMO_APLICAR, "")),
                         origens_de(no, view))
        for no in vigentes if not substitutos_de(no.id, view)
    )
    esperando = len(livres) < len(vigentes)
    motivo = "" if esperando else _motivo(view, projeto, len(vigentes))
    return ConsolidacaoPedida(bool(motivo), motivo, livres)


def _motivo(view: GrafoView, projeto: str, quantos: int) -> str:
    """Por que o Projeto precisa de consolidação; vazio quando não precisa."""
    if quantos > LIMITE_DE_VIGENTES_POR_ALCANCE:
        return f"o Projeto tem {quantos} aprendizados vigentes, e o limite e {LIMITE_DE_VIGENTES_POR_ALCANCE}"
    if conhecimento_passa_do_limite(view, projeto):
        return f"o arquivo de conhecimento do Projeto ({quantos} vigentes) passaria de 8 KB"
    return ""
