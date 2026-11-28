"""O que o fechamento do Goal promove, e como os aprendizados do Goal aparecem ao humano (T5d).

Uma função só diz o que o fechamento promove (`aprendizados_a_promover`): no
autônomo, as propostas do Goal sem promoção e não retiradas pela conferência;
no supervisionado, nada, porque a promoção é do dono, na tela de Memória
(decisão D2, leitura a). O lote que fecha o Goal e o arquivo de conhecimento
usam essa função, e por isso nunca divergem. A promoção é a aresta `vale_para`
ao Projeto do Goal, com a proveniência no molde da ferramenta do MCP; o laço
nunca grava `alcance`, que é a promoção global. O Goal cancelado ou parado em
falha não chega aqui: as propostas dele esperam o dono.

A leitura dos aprendizados do Goal (`--status`, `--rastro` e a parada do
supervisionado) é só texto e não grava nada.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from graphow.core.models import NoGrafo
from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.kernel.patch_models import ItemPatch
from graphow.kernel.rastreio_projeto import RastreadorProjetoAncestral
from graphow.orquestrador import modelo_do_goal as m
from graphow.orquestrador.leitura_das_propostas import aprendizados_contidos, propostas_pendentes
from graphow.orquestrador.livro_razao import aresta, propriedade
from graphow.projection.graph_view import GrafoView

ESTADO_PROMOVIDO: str = "promovido"
ESTADO_RETIRADO: str = "retirado"
ESTADO_POR_PROMOVER: str = "por_promover"
NA_TELA: str = "a promocao e do dono, na tela de Memoria; o fechamento do Goal nao promove"


@dataclass(frozen=True)
class AprendizadoDoGoal:
    """Um Aprendizado que o Goal contém, com o estado dele: promovido ao Projeto, retirado na conferência ou por promover."""

    id: str
    afirmacao: str
    estado: str
    detalhe: str = ""

    def em_json(self) -> dict[str, Any]:
        """O aprendizado como a rota do rastro o devolve."""
        return {"id": self.id, "afirmacao": self.afirmacao, "estado": self.estado, "detalhe": self.detalhe}

    @property
    def linha(self) -> str:
        """`id: afirmacao [estado]`, uma linha do status ou do rastro."""
        rotulos = {ESTADO_PROMOVIDO: "promovido", ESTADO_RETIRADO: "retirado", ESTADO_POR_PROMOVER: "por promover"}
        complemento = f" {self.detalhe}" if self.detalhe else ""
        return f"{self.id}: {self.afirmacao} [{rotulos[self.estado]}{complemento}]"


def aprendizados_a_promover(view: GrafoView, id_goal: str, modo: str) -> tuple[NoGrafo, ...]:
    """O que o fechamento do Goal promove: no autônomo, as propostas sem promoção e não retiradas; no supervisionado, nada."""
    return propostas_pendentes(view, id_goal) if modo == m.MODO_AUTONOMO else ()


def operacoes_da_promocao(view: GrafoView, id_goal: str, modo: str) -> list[ItemPatch]:
    """As operações do lote que fecha o Goal: o `vale_para` ao Projeto de cada aprendizado a promover e a proveniência dele."""
    projeto = RastreadorProjetoAncestral().rastrear(id_goal, view.estado)
    if projeto is None:
        return []
    operacoes: list[ItemPatch] = []
    for no in aprendizados_a_promover(view, id_goal, modo):
        operacoes += [
            aresta(no.id, projeto, TipoAresta.VALE_PARA),
            propriedade(no.id, m.CAMPO_PROMOVIDO_POR, m.AUTOR_DO_ORQUESTRADOR),
            propriedade(no.id, m.CAMPO_PROMOVIDO_POR_PAPEL, PapelAutor.ORQUESTRADOR.value),
            propriedade(no.id, m.CAMPO_PROMOVIDO_NO_GOAL, id_goal),
        ]
    return operacoes


def aprendizados_do_goal(view: GrafoView, id_goal: str) -> tuple[AprendizadoDoGoal, ...]:
    """Os Aprendizados que o Goal contém, do mais antigo para o mais novo, cada um com o estado dele."""
    return tuple(_descrever(no, view) for no in aprendizados_contidos(view, id_goal))


def linhas_dos_aprendizados(aprendizados: Sequence[AprendizadoDoGoal]) -> list[str]:
    """As linhas do `--status` e do `--rastro`: o cabeçalho e um aprendizado por linha; vazio quando o Goal não tem nenhum."""
    return [f"Aprendizados do Goal: {len(aprendizados)}", *(f"  - {a.linha}" for a in aprendizados)] if aprendizados else []


def texto_das_propostas(view: GrafoView, id_goal: str) -> str:
    """O trecho da parada do supervisionado: as propostas por promover, com id e afirmação, e de quem é a promoção; vazio sem proposta."""
    pendentes = propostas_pendentes(view, id_goal)
    if not pendentes:
        return ""
    itens = " ".join(f"- {no.id}: {no.obter_propriedade('afirmacao') or no.rotulo}" for no in pendentes)
    return f" Propostas de aprendizado deste Goal ({NA_TELA}): {itens}"


def _descrever(no: NoGrafo, view: GrafoView) -> AprendizadoDoGoal:
    """O estado do aprendizado: o Projeto a que vale, a verificação que o retirou, ou à espera de promoção."""
    afirmacao = str(no.obter_propriedade("afirmacao") or no.rotulo)
    projetos = [a.destino_id for a in view.obter_arestas_saida(no.id, TipoAresta.VALE_PARA) if _e_projeto(view, a.destino_id)]
    if projetos:
        return AprendizadoDoGoal(no.id, afirmacao, ESTADO_PROMOVIDO, f"ao Projeto {projetos[0]}")
    retirado = no.obter_propriedade(m.CAMPO_RETIRADO_NA_VERIFICACAO)
    if retirado is not None:
        return AprendizadoDoGoal(no.id, afirmacao, ESTADO_RETIRADO, f"na verificacao {retirado}")
    return AprendizadoDoGoal(no.id, afirmacao, ESTADO_POR_PROMOVER)


def _e_projeto(view: GrafoView, id_no: str) -> bool:
    """O destino do `vale_para` é um Projeto."""
    no = view.obter_no(id_no)
    return no is not None and no.tipo == TipoNo.PROJETO

