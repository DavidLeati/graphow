"""A lista do que espera promoção, por Projeto: a leitura do comando `aprendizados-por-promover`.

A noção de "por promover" é uma só, a de `aprendizados_por_promover`, a que a
tela de Memória e o SessionStart usam. Aqui só se agrupa por Projeto e se diz,
de cada aprendizado, de onde saiu e quem o registrou. A leitura não grava nada.
"""

from dataclasses import dataclass

from graphow.context.memoria import origens_de
from graphow.context.pendencias_de_memoria import aprendizados_por_promover
from graphow.core.models import NoGrafo
from graphow.core.types import TipoAresta, TipoNo
from graphow.projection.graph_view import GrafoView

SEM_PENDENCIA: str = "Nenhum aprendizado espera promocao."
COMO_PROMOVER: tuple[str, ...] = (
    "Como promover: na tela de Memoria ('graphow web'), ao Projeto ou ao global.",
    "No Projeto autonomo, outra sessao tambem promove, pelo promover_aprendizado do MCP;",
    "o alvo global e sempre da tela, e o supervisionado so promove na tela.",
    "Como descartar: nao ha gesto de descartar. A tela (inspetor do Aprendizado) deixa por",
    "'valido_ate' no passado, e o vencido sai da lista; registrar_aprendizado com substitui",
    "so propoe a troca e o substituido segue esperando ate a promocao do novo.",
)


@dataclass(frozen=True)
class AprendizadoPorPromover:
    """Um aprendizado que espera promoção, com o que a lista diz dele."""

    id: str
    afirmacao: str
    origens: tuple[str, ...]
    registrado_por: str
    registrado_em: str


@dataclass(frozen=True)
class PendenciaDoProjeto:
    """Os aprendizados de um Projeto que esperam promoção, os mais novos primeiro."""

    id: str
    rotulo: str
    itens: tuple[AprendizadoPorPromover, ...]


def listar_por_promover(view: GrafoView, id_projeto: str) -> tuple[PendenciaDoProjeto, ...]:
    """Um grupo por Projeto com pendência, ou só o do Projeto dado; sem Projeto dado, todos."""
    projetos = [no for no in view.listar_nos_por_tipo(TipoNo.PROJETO) if not id_projeto or no.id == id_projeto]
    grupos = (PendenciaDoProjeto(no.id, no.rotulo, _itens(no.id, view)) for no in projetos)
    return tuple(grupo for grupo in grupos if grupo.itens)


def texto_da_lista(grupos: tuple[PendenciaDoProjeto, ...]) -> tuple[str, ...]:
    """As linhas da lista e, no fim, como promover e como descartar."""
    if not grupos:
        return (SEM_PENDENCIA, *COMO_PROMOVER)
    linhas: list[str] = []
    for grupo in grupos:
        linhas.append(f"Projeto {grupo.rotulo} ({grupo.id}): {len(grupo.itens)} esperando promocao")
        for item in grupo.itens:
            linhas.extend(_linhas_do_item(item))
    return (*linhas, "", *COMO_PROMOVER)


def _linhas_do_item(item: AprendizadoPorPromover) -> tuple[str, ...]:
    """O item em três linhas: a afirmação, a origem e quem registrou e quando."""
    origem = ", ".join(item.origens) if item.origens else "(sem origem)"
    return (
        f"  {item.id}  {item.afirmacao}",
        f"      origem: {origem}",
        f"      registrado {item.registrado_por}, em {item.registrado_em}",
    )


def _itens(id_projeto: str, view: GrafoView) -> tuple[AprendizadoPorPromover, ...]:
    """Os aprendizados do Projeto que a tela também lista como por promover."""
    return tuple(_descrever(no, view) for no in aprendizados_por_promover(id_projeto, view))


def _descrever(no: NoGrafo, view: GrafoView) -> AprendizadoPorPromover:
    """Afirmação, origens, quem registrou e a data de criação."""
    return AprendizadoPorPromover(
        id=no.id,
        afirmacao=no.rotulo,
        origens=origens_de(no, view),
        registrado_por=_quem_registrou(no, view),
        registrado_em=no.metadados.criado_em[:10],
    )


def _quem_registrou(no: NoGrafo, view: GrafoView) -> str:
    """A Sessao que o produziu ('da Sessao x') ou o Goal que o contém ('do Goal x')."""
    for tipo_da_aresta, tipo_do_pai, artigo in ((TipoAresta.PRODUZ, TipoNo.SESSAO, "da"), (TipoAresta.CONTEM, TipoNo.GOAL, "do")):
        pais = sorted(a.origem_id for a in view.obter_arestas_entrada(no.id, tipo_da_aresta))
        achado = next((p for p in pais if (pai := view.obter_no(p)) is not None and pai.tipo == tipo_do_pai), None)
        if achado:
            return f"{artigo} {tipo_do_pai.value} {achado}"
    return "por origem desconhecida"
