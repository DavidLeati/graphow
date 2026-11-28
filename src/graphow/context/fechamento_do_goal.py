"""O fechamento do Goal: a vista do Goal que o laço integrou abre pelo que ele deixou.

Depois que o laço fecha o Goal (`status: concluido` e `integrado_em`), quem o lê
quer saber o que ficou decidido, o que ficou aberto, em que commit o trabalho
entrou, como a verificação final o julgou e o que ele ensinou, cada aprendizado
dizendo se já vale para o Projeto ou se espera a promoção. As seções de
trabalho (critérios, fatias, achados) seguem depois, no orçamento que sobrar.
O Goal ainda aberto, e o `concluido` sem `integrado_em`, que o humano não
fecha, ficam com a vista de sempre.
"""

from collections.abc import Sequence

from graphow.context.contencao import descendentes
from graphow.context.memoria import alcances_de
from graphow.context.secoes import (
    GrupoDeLinhas,
    PrioridadeRetencao,
    SecaoContexto,
    em_uma_linha,
    formatar_no_em_linha,
)
from graphow.context.vista_do_goal import TAMANHO_DO_COMMIT_NA_VISTA, linha_da_verificacao
from graphow.core import aceite as a
from graphow.core.models import NoGrafo
from graphow.core.orquestracao import CAMPO_RETIRADO_NA_VERIFICACAO
from graphow.core.types import TipoNo
from graphow.orquestrador.leitura_das_verificacoes import VerificacaoRegistrada, verificacoes_do_goal
from graphow.projection.fechamento import FechamentoDeSubarvore
from graphow.projection.graph_view import GrafoView

TITULO_DO_FECHAMENTO_DO_GOAL: str = "Fechamento do Goal (encerrado: leia isto antes de descer)"
ORDEM_DE_EXIBICAO_DO_FECHAMENTO_DO_GOAL: int = 0
SEM_PROMOCAO: str = "espera promocao"


def goal_fechado(no: NoGrafo) -> bool:
    """O Goal que o laço concluiu e integrou: `status: concluido` com o commit em `integrado_em`."""
    if no.tipo != TipoNo.GOAL:
        return False
    concluido = no.obter_propriedade(a.CAMPO_STATUS) == a.STATUS_CONCLUIDO
    return concluido and bool(str(no.obter_propriedade(a.CAMPO_INTEGRADO_EM, "")).strip())


def verificacao_final(goal: NoGrafo, view: GrafoView) -> VerificacaoRegistrada | None:
    """A última verificação final do Goal; sem nenhuma final, a última que houver."""
    todas = verificacoes_do_goal(view, goal.id)
    finais = [verificacao for verificacao in todas if verificacao.propriedades.get(a.CAMPO_FINAL)]
    ordem = finais or list(todas)
    return ordem[-1] if ordem else None


def linha_do_fechamento(goal: NoGrafo, view: GrafoView) -> str:
    """O fechamento numa linha, para a vista do Projeto: data, commit, verificação final e aprendizados."""
    momento = goal.metadados.atualizado_em or goal.metadados.criado_em
    commit = str(goal.obter_propriedade(a.CAMPO_INTEGRADO_EM))[:TAMANHO_DO_COMMIT_NA_VISTA]
    verificacao = verificacao_final(goal, view)
    julgamento = f"{verificacao.tipo or 'verificacao'} {verificacao.veredito}" if verificacao is not None else "sem verificacao"
    contados = len(_aprendizados(view, goal.id))
    return f"fechado em {momento[:10]} no commit {commit} | verificacao final: {em_uma_linha(julgamento)} | {contados} aprendizados"


def montar_secao_de_fechamento_do_goal(goal: NoGrafo, view: GrafoView) -> SecaoContexto:
    """Abre a vista do Goal fechado com o que ele deixou em vigor, aberto e aprendido."""
    resumo = view.obter_resumo(goal.id)
    fechamento = resumo.fechamento if resumo is not None else FechamentoDeSubarvore()
    vigentes = _nos(view, fechamento.decisoes_vigentes)
    restricoes = [*_nos(view, fechamento.restricoes), *(no for no in vigentes if _e_restricao(no))]
    decisoes = [no for no in vigentes if not _e_restricao(no)]
    duvidas = _nos(view, fechamento.questoes_abertas)
    aprendizados = _aprendizados(view, goal.id)
    candidatos = (
        _grupo_de_abertura((len(decisoes), len(duvidas), len(restricoes), len(aprendizados))),
        _grupo_de_nos("decisao vigente", decisoes),
        _grupo_de_nos("duvida aberta", duvidas),
        _grupo_de_nos("restricao", restricoes),
        _grupo_do_commit(goal),
        _grupo_da_verificacao(goal, view),
        _grupo_dos_aprendizados(aprendizados, view),
    )
    grupos = tuple(grupo for grupo in candidatos if grupo.linhas)
    return SecaoContexto(
        titulo=TITULO_DO_FECHAMENTO_DO_GOAL,
        linhas=tuple(linha for grupo in grupos for linha in grupo.linhas),
        ordem_exibicao=ORDEM_DE_EXIBICAO_DO_FECHAMENTO_DO_GOAL,
        prioridade_retencao=PrioridadeRetencao.MEMORIA,
        ids_incluidos=tuple(id_no for grupo in grupos for id_no in grupo.ids),
        grupos=grupos,
    )


def _e_restricao(no: NoGrafo) -> bool:
    """A Decision que o dono marcou como restrição conta com as restrições, não com as decisões."""
    return no.tipo == TipoNo.DECISION and no.obter_propriedade(a.CAMPO_TIPO_DA_DECISION) == a.TIPO_RESTRICAO


def _nos(view: GrafoView, ids: Sequence[str]) -> list[NoGrafo]:
    """Os nós dos ids que a projeção ainda tem, na ordem dada."""
    return [no for no in (view.obter_no(id_no) for id_no in ids) if no is not None]


def _aprendizados(view: GrafoView, id_goal: str) -> list[NoGrafo]:
    """Os aprendizados que pendem do Goal, do mais novo para o mais antigo."""
    nos = [no for no in descendentes(view, id_goal) if no.tipo == TipoNo.APRENDIZADO]
    return sorted(nos, key=lambda no: (-no.ordem.seq_criacao, no.id))


def _grupo_de_abertura(contagens: tuple[int, int, int, int]) -> GrupoDeLinhas:
    """Uma linha só, para nunca ser cortada ao meio: os números do fechamento."""
    decisoes, duvidas, restricoes, aprendizados = contagens
    partes = f"{decisoes} decisoes vigentes | {duvidas} duvidas abertas | {restricoes} restricoes | {aprendizados} aprendizados"
    return GrupoDeLinhas(rotulo="balanco", linhas=(f"- {partes}",))


def _grupo_de_nos(rotulo: str, nos: Sequence[NoGrafo]) -> GrupoDeLinhas:
    """Uma linha por nó, com a proveniência de cada um."""
    return GrupoDeLinhas(
        rotulo=rotulo,
        linhas=tuple(f"- {rotulo}: {formatar_no_em_linha(no).removeprefix('- ')}" for no in nos),
        ids=tuple(no.id for no in nos),
    )


def _grupo_do_commit(goal: NoGrafo) -> GrupoDeLinhas:
    """O commit em que o Goal entrou na base."""
    commit = em_uma_linha(goal.obter_propriedade(a.CAMPO_INTEGRADO_EM))
    return GrupoDeLinhas(rotulo="commit", linhas=(f"- ultimo commit: {commit}",))


def _grupo_da_verificacao(goal: NoGrafo, view: GrafoView) -> GrupoDeLinhas:
    """A verificação final do Goal em uma linha."""
    verificacao = verificacao_final(goal, view)
    if verificacao is None:
        return GrupoDeLinhas(rotulo="verificacao", linhas=())
    linha = linha_da_verificacao(verificacao).removeprefix("- ")
    return GrupoDeLinhas(rotulo="verificacao", linhas=(f"- verificacao final: {linha}",), ids=(verificacao.id,))


def _grupo_dos_aprendizados(aprendizados: Sequence[NoGrafo], view: GrafoView) -> GrupoDeLinhas:
    """Cada aprendizado do Goal, dizendo a que vale ou que espera promoção."""
    linhas = tuple(f"- aprendizado: {_descrever_aprendizado(no, view)}" for no in aprendizados)
    return GrupoDeLinhas(rotulo="aprendizado", linhas=linhas, ids=tuple(no.id for no in aprendizados))


def _descrever_aprendizado(no: NoGrafo, view: GrafoView) -> str:
    """`[id] afirmacao (promovido a proj)`, `(retirado na verificacao N)` ou `(espera promocao)`."""
    alcances = alcances_de(no, view)
    retirado = no.obter_propriedade(CAMPO_RETIRADO_NA_VERIFICACAO)
    if alcances:
        estado = f"promovido a {', '.join(alcances)}"
    else:
        estado = SEM_PROMOCAO if retirado is None else f"retirado na verificacao {retirado}"
    return f"{formatar_no_em_linha(no).removeprefix('- ')} ({estado})"
