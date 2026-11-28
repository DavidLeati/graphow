"""A vista de um Projeto: os Goals com o estado e as sessões que guardaram memória.

O Projeto de antes guardava tudo debaixo de Setores, e a vista dele listava Setor,
Sessao e Run por tipo, sem dizer quais Goals existiam nem qual sessão deixou algo
a ler. Agora a vista lista os Goals e as sessões com memória, da mais recente para
a mais antiga, estejam elas penduradas no Projeto ou num Setor antigo dele, e o
legado é uma linha de contagem (`context/legado.py`). A Sessao que só tem
telemetria (Runs) não é memória e não aparece.
"""

from collections import Counter
from collections.abc import Iterable, Sequence

from graphow.context.fechamento_do_goal import goal_fechado, linha_do_fechamento
from graphow.context.secoes import (
    GrupoDeLinhas,
    PrioridadeRetencao,
    SecaoContexto,
    anotar_ordem,
    em_uma_linha,
)
from graphow.core.models import NoGrafo
from graphow.core.types import TipoAresta, TipoNo
from graphow.projection.graph_view import GrafoView

TITULO_DOS_GOALS: str = "Goals do Projeto (use ler_vista no Goal para criterios, fatias e verificacao)"
TITULO_DAS_SESSOES: str = "Sessoes com Memoria (da mais recente; use ler_vista para o fechamento)"
QUEBRA_RECUADA: str = "\n  "
TIPOS_DA_MEMORIA: tuple[TipoNo, ...] = (TipoNo.APRENDIZADO, TipoNo.DECISION, TipoNo.EVIDENCE)
ROTULO_NO_PLURAL: dict[TipoNo, str] = {
    TipoNo.APRENDIZADO: "aprendizados",
    TipoNo.DECISION: "decisoes",
    TipoNo.EVIDENCE: "evidencias",
}


def montar_secoes_do_projeto(view: GrafoView, descendentes: Sequence[NoGrafo]) -> tuple[SecaoContexto, ...]:
    """Os Goals e as sessões com memória que pendem do Projeto."""
    goals = _da_mais_recente(no for no in descendentes if no.tipo == TipoNo.GOAL)
    sessoes = _da_mais_recente(no for no in descendentes if no.tipo == TipoNo.SESSAO)
    memoria = _memoria_das_sessoes(view, {no.id for no in sessoes})
    com_memoria = [no for no in sessoes if memoria[no.id]]
    return (
        _secao(TITULO_DOS_GOALS, 3, (TipoNo.GOAL, [(no, _descrever_goal(no, view)) for no in goals])),
        _secao(TITULO_DAS_SESSOES, 4, (TipoNo.SESSAO, [(no, _descrever_sessao(no, memoria[no.id], view)) for no in com_memoria])),
    )


def _da_mais_recente(nos: Iterable[NoGrafo]) -> list[NoGrafo]:
    """Os nós do mais novo ao mais antigo no log."""
    return sorted(nos, key=lambda no: (-no.ordem.seq_criacao, no.id))


def _secao(titulo: str, ordem: int, conteudo: tuple[TipoNo, list[tuple[NoGrafo, str]]]) -> SecaoContexto:
    """Uma lista de nós em linhas, cortável por grupo sob pressão de orçamento."""
    tipo, itens = conteudo
    linhas = tuple(linha for _, linha in itens)
    ids = tuple(no.id for no, _ in itens)
    return SecaoContexto(
        titulo=titulo,
        linhas=linhas,
        ordem_exibicao=ordem,
        prioridade_retencao=PrioridadeRetencao.NAVEGACAO,
        ids_incluidos=ids,
        grupos=(GrupoDeLinhas(rotulo=tipo.value, linhas=linhas, ids=ids),) if linhas else (),
    )


def _descrever_goal(goal: NoGrafo, view: GrafoView) -> str:
    """`- [id] rotulo | estado | agregado das tarefas`, e o fechamento recuado embaixo do Goal que o laço integrou."""
    estado = str(goal.obter_propriedade("status") or "sem status")
    resumo = view.obter_resumo(goal.id)
    agregado = f" | {resumo.descrever()}" if resumo is not None else ""
    marca = " <- trabalho aberto" if resumo is not None and resumo.tem_trabalho_aberto else ""
    linha = f"- [{em_uma_linha(goal.id)}] {em_uma_linha(goal.rotulo)} | {em_uma_linha(estado)}{agregado}{marca}{anotar_ordem(goal)}"
    return f"{linha}{QUEBRA_RECUADA}{linha_do_fechamento(goal, view)}" if goal_fechado(goal) else linha


def _memoria_das_sessoes(view: GrafoView, ids: set[str]) -> dict[str, Counter[TipoNo]]:
    """O que cada sessão produziu de memória (aprendizados, decisões e evidências), numa só passada."""
    memoria: dict[str, Counter[TipoNo]] = {id_sessao: Counter() for id_sessao in ids}
    for aresta in view.estado.arestas.values():
        destino = view.obter_no(aresta.destino_id) if aresta.origem_id in ids and aresta.tipo == TipoAresta.PRODUZ else None
        if destino is not None and destino.tipo in TIPOS_DA_MEMORIA:
            memoria[aresta.origem_id][destino.tipo] += 1
    return memoria


def _descrever_sessao(sessao: NoGrafo, memoria: Counter[TipoNo], view: GrafoView) -> str:
    """`- [id] rotulo [status] | 2 aprendizados, 1 decisoes`, e o fechamento dela recuado embaixo.

    O fechamento (o que vigora, o que segue aberto, o último artefato) vai na
    mesma entrada, com quebra de linha: a seção corta e conta por entrada.
    """
    status = sessao.obter_propriedade("status")
    marca = f" [{em_uma_linha(status)}]" if status else ""
    produzido = ", ".join(f"{memoria[tipo]} {ROTULO_NO_PLURAL[tipo]}" for tipo in TIPOS_DA_MEMORIA if memoria[tipo])
    resumo = view.obter_resumo(sessao.id)
    linhas_do_fechamento = resumo.fechamento.descrever() if resumo is not None else ()
    fechamento = "".join(f"{QUEBRA_RECUADA}{linha}" for linha in linhas_do_fechamento)
    return f"- [{em_uma_linha(sessao.id)}] {em_uma_linha(sessao.rotulo)}{marca} | {produzido}{anotar_ordem(sessao)}{fechamento}"
