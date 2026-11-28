"""O bloco "Aprendizados que alcancam o Goal": o que os Goals anteriores deixaram, lido da view do momento.

Entram os aprendizados vigentes promovidos ao Projeto do Goal (o promovido a um
Setor conta como o Projeto que o contem) e os globais, do mais novo para o mais
antigo, cada um com o id. Um Projeto nunca recebe o aprendizado de outro sem a
promocao global, e o aprendizado sem promocao nao e vigente, entao nao entra.
Ate `LIMITE_COM_COMO_APLICAR` caracteres vao com o "como aplicar"; o resto vai so
com a afirmacao, e o agente abre o que precisar. Sem vigente, o bloco e vazio.

E texto e nada mais: nao grava no grafo. O ponto em que ele entra nas sessoes e
`SessoesDePapel.rodar`, pela configuracao das sessoes (orquestrador/sessoes_de_papel.py).
"""

from datetime import datetime, timezone

from graphow.context.alcance_do_aprendizado import alcances_efetivos
from graphow.context.memoria import ALCANCE_GLOBAL, aprendizados_vigentes, formatar_aprendizado, formatar_aprendizado_curto
from graphow.core.models import NoGrafo
from graphow.kernel.rastreio_projeto import RastreadorProjetoAncestral
from graphow.projection.graph_view import GrafoView

LIMITE_COM_COMO_APLICAR: int = 4000
ABERTURA_DO_BLOCO: str = (
    "## Aprendizados que alcancam o Goal: o que os Goals anteriores deste repositorio deixaram, "
    "para aplicar quando couber."
)
REGRA_DO_BLOCO: str = "O que contradiz o pedido do humano perde para o pedido."


def bloco_de_aprendizados(view: GrafoView, id_goal: str) -> str:
    """O bloco do Goal, ou vazio quando nenhum aprendizado vigente o alcanca."""
    alcancam = vigentes_que_alcancam(view, id_goal)
    if not alcancam:
        return ""
    linhas = _linhas_do_bloco(alcancam, view)
    return "\n".join((ABERTURA_DO_BLOCO, REGRA_DO_BLOCO, *linhas))


def vigentes_que_alcancam(view: GrafoView, id_goal: str) -> tuple[NoGrafo, ...]:
    """Os vigentes do Projeto do Goal e os globais, do mais novo para o mais antigo."""
    projetos = frozenset(RastreadorProjetoAncestral().rastrear_todos(id_goal, view.estado))
    agora = datetime.now(timezone.utc).isoformat()
    do_goal = [no for no in aprendizados_vigentes(view, agora) if _alcanca(no, view, projetos)]
    return tuple(sorted(do_goal, key=lambda no: (no.ordem.seq_criacao, no.id), reverse=True))


def _alcanca(no: NoGrafo, view: GrafoView, projetos: frozenset[str]) -> bool:
    """O aprendizado vale para algum Projeto do Goal, ou para tudo."""
    alcances = alcances_efetivos(no, view)
    return ALCANCE_GLOBAL in alcances or bool(projetos.intersection(alcances))


def _linhas_do_bloco(nos: tuple[NoGrafo, ...], view: GrafoView) -> list[str]:
    """Uma linha por aprendizado; a primeira que estoura o limite de caracteres e as seguintes vao so com a afirmacao."""
    linhas: list[str] = []
    usado = 0
    completo = True
    for no in nos:
        linha = formatar_aprendizado(no, view)
        usado += len(linha)
        completo = completo and usado <= LIMITE_COM_COMO_APLICAR
        linhas.append(linha if completo else formatar_aprendizado_curto(no, view))
    return linhas
