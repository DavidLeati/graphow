"""Os nós que o laço grava sob o Goal, nas duas formas do livro-razão.

Na forma nova (ontologia 2.0) o Goal contém o que o laço grava, por `contem`.
Nas fases 1 a 3 a Sessao `orq-sessao-<goal>` o produzia, por `produz`. Quem lê
o livro-razão (os pedidos do humano, as decisões do agente, os Artifact do
rebase, as Evidence da salvaguarda) lê as duas: o Goal de antes continua
legível, e o novo não depende da Sessao.
"""

from graphow.core.models import NoGrafo
from graphow.core.types import TipoAresta
from graphow.orquestrador import modelo_do_goal as m
from graphow.projection.graph_view import GrafoView

MENSAGEM_DO_GOAL_DE_ANTES: str = (
    "o Goal {id_goal} foi conduzido antes da ontologia 2.0 (tem a Sessao {sessao}) e ficou so para leitura: o orquestrador "
    "nao o roda, nao o aprova nem grava pedido nele. `graphow orquestrar --goal {id_goal} --status` e `--rastro` seguem valendo"
)


def e_de_antes_da_ontologia(view: GrafoView, id_goal: str) -> bool:
    """O Goal foi conduzido pelo orquestrador das fases 1 a 3: tem a Sessao `orq-sessao-<goal>` no grafo."""
    return view.contem_no(m.id_da_sessao(id_goal))


def mensagem_do_goal_de_antes(id_goal: str) -> str:
    """O que a chamada que escreveria no Goal de antes diz ao parar."""
    return MENSAGEM_DO_GOAL_DE_ANTES.format(id_goal=id_goal, sessao=m.id_da_sessao(id_goal))


def nos_do_goal(view: GrafoView, id_goal: str) -> list[NoGrafo]:
    """Os nós que o Goal contém e os que a Sessao dele produziu (forma antiga), uma vez cada, na ordem em que as arestas estão."""
    destinos = [aresta.destino_id for aresta in view.obter_arestas_saida(id_goal, TipoAresta.CONTEM)]
    destinos += [aresta.destino_id for aresta in view.obter_arestas_saida(m.id_da_sessao(id_goal), TipoAresta.PRODUZ)]
    nos = (view.obter_no(id_no) for id_no in dict.fromkeys(destinos))
    return [no for no in nos if no is not None]
