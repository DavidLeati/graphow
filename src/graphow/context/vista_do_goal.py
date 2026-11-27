"""A vista de um Goal: o que o aceite pede, o que se decidiu e em que pé está o trabalho.

Seis blocos, na ordem em que o humano os lê (e a Evidence do Goal, com a conferência, por último): os critérios com o estado, as
decisões (as restrições vêm da seção de restrições, que vale para todo alvo), as
fatias com o status e o commit, a última verificação, os achados abertos e as
dúvidas abertas. O Goal da forma nova guarda tudo isso por `contem`; o de antes
guarda o critério como Constraint (`escopa`), a fatia por `decompoe` e a dúvida
por `bloqueia`, e a vista lê as duas formas. O que veio da Constraint sai marcado
como legado.
"""

from collections.abc import Sequence
from dataclasses import dataclass, replace

from graphow.context.evidencia_conferida import Conferir, com_a_marca_da_conferencia, formatar_evidencia_em_linha
from graphow.context.legado import MARCA_DE_LEGADO
from graphow.context.orientacao import coletar_decisoes_que_orientam
from graphow.context.secoes import (
    GrupoDeLinhas,
    PrioridadeRetencao,
    SecaoContexto,
    anotar_ordem,
    em_uma_linha,
    montar_secao_de_nos,
)
from graphow.context.substituicao import formatar_decisao
from graphow.core import aceite as a
from graphow.core.escopo import CAMPO_TIPO_CONSTRAINT, CONSTRAINT_CRITERIO_ACEITE
from graphow.core.models import NoGrafo
from graphow.core.types import StatusQuestion, StatusTask, TipoAresta, TipoNo
from graphow.orquestrador.leitura_das_verificacoes import (
    VerificacaoRegistrada,
    achados_das_revisoes,
    retirado_pelo_humano,
    verificacoes_do_goal,
)
from graphow.projection.graph_view import GrafoView

TITULO_DOS_CRITERIOS: str = "Criterios de Aceite do Goal"
TITULO_DAS_DECISOES: str = "Decisoes do Goal"
TITULO_DAS_FATIAS: str = "Fatias do Goal (status e commit)"
TITULO_DA_VERIFICACAO: str = "Ultima Verificacao do Goal"
TITULO_DOS_ACHADOS: str = "Achados Abertos do Goal"
TITULO_DAS_DUVIDAS: str = "Duvidas Abertas do Goal"
TITULO_DAS_EVIDENCIAS: str = "Evidencias do Goal"
TAMANHO_DO_COMMIT_NA_VISTA: int = 10
# O bloco sem itens diz que está vazio: para quem lê, "nenhum achado aberto" é resposta, e o bloco que some não é.
SEM_ITENS: str = "- nenhum"


@dataclass(frozen=True)
class TrabalhoDoGoal:
    """O Goal, o que pende dele pela contenção e como conferir a Evidence: a base de todos os blocos."""

    goal: NoGrafo
    view: GrafoView
    descendentes: Sequence[NoGrafo]
    conferir: Conferir

    @property
    def fatias(self) -> tuple[NoGrafo, ...]:
        """As Tasks do Goal, as subtarefas inclusive."""
        return tuple(no for no in self.descendentes if no.tipo == TipoNo.TASK)

    def do_tipo(self, tipo: TipoNo) -> tuple[NoGrafo, ...]:
        """Os descendentes do tipo, na ordem do log."""
        return tuple(no for no in self.descendentes if no.tipo == tipo)


def montar_secoes_do_goal(trabalho: TrabalhoDoGoal) -> tuple[SecaoContexto, ...]:
    """Os seis blocos do Goal, e a Evidence dele com a conferência na ponta."""
    return (
        _secao_dos_criterios(trabalho),
        _secao_das_decisoes(trabalho),
        _secao_das_fatias(trabalho.fatias),
        _secao_da_verificacao(trabalho),
        _secao_dos_achados(trabalho),
        _secao_das_duvidas(trabalho),
        _secao_das_evidencias(trabalho),
    )


def e_criterio_do_goal_de_antes(no: NoGrafo) -> bool:
    """A Constraint `criterio_aceite` dos Goals antigos: hoje é o nó Criterio."""
    return no.tipo == TipoNo.CONSTRAINT and no.obter_propriedade(CAMPO_TIPO_CONSTRAINT) == CONSTRAINT_CRITERIO_ACEITE


def _origens(view: GrafoView, id_no: str, tipo: TipoAresta) -> tuple[NoGrafo, ...]:
    """Os nós que chegam ao alvo pela aresta do tipo."""
    nos = (view.obter_no(aresta.origem_id) for aresta in view.obter_arestas_entrada(id_no, tipo))
    return tuple(no for no in nos if no is not None)


def _ou_nenhum(linhas: Sequence[str]) -> tuple[str, ...]:
    """As linhas do bloco, ou a linha que diz que não há nenhuma."""
    return tuple(linhas) or (SEM_ITENS,)


def _por_ordem(nos: Sequence[NoGrafo]) -> list[NoGrafo]:
    """Os nós na ordem do log, sem repetição."""
    unicos = {no.id: no for no in nos}
    return sorted(unicos.values(), key=lambda no: (no.ordem.seq_criacao, no.id))


def _secao_dos_criterios(trabalho: TrabalhoDoGoal) -> SecaoContexto:
    """Cada critério com o estado e a verificação; a Constraint de antes entra marcada como legado."""
    view = trabalho.view
    escopados = _origens(view, trabalho.goal.id, TipoAresta.ESCOPA)
    criterios = _por_ordem([*(no for no in escopados if no.tipo == TipoNo.CRITERIO), *trabalho.do_tipo(TipoNo.CRITERIO)])
    antigos = _por_ordem([no for no in escopados if e_criterio_do_goal_de_antes(no)])
    linhas = [_linha_do_criterio(no, view, trabalho.goal.id) for no in criterios]
    linhas.extend(_linha_do_criterio_antigo(no) for no in antigos)
    return SecaoContexto(
        titulo=TITULO_DOS_CRITERIOS,
        linhas=_ou_nenhum(linhas),
        ordem_exibicao=3,
        prioridade_retencao=PrioridadeRetencao.ESCOPO,
        ids_incluidos=tuple(no.id for no in (*criterios, *antigos)),
    )


def _linha_do_criterio(no: NoGrafo, view: GrafoView, id_goal: str) -> str:
    """`- [id] C1: texto [estado, verificacao]`, com a marca de retirado quando o humano o tirou."""
    estado = str(no.obter_propriedade(a.CAMPO_ESTADO) or a.ESTADO_PENDENTE)
    verificacao = str(no.obter_propriedade(a.CAMPO_VERIFICACAO) or "")
    retirado = "retirado pelo humano" if retirado_pelo_humano(view, no, id_goal) else ""
    partes = ", ".join(parte for parte in (estado, verificacao, retirado) if parte)
    return f"- [{em_uma_linha(no.id)}] {em_uma_linha(no.rotulo)} [{partes}]{anotar_ordem(no)}"


def _linha_do_criterio_antigo(no: NoGrafo) -> str:
    """A Constraint `criterio_aceite`: sem estado, porque nenhuma verificação o gravou."""
    return f"- [{em_uma_linha(no.id)}] {MARCA_DE_LEGADO} {em_uma_linha(no.rotulo)} [criterio sem estado gravado]{anotar_ordem(no)}"


def _secao_das_decisoes(trabalho: TrabalhoDoGoal) -> SecaoContexto:
    """As decisões do Goal, as substituídas sinalizadas; a restrição fica na seção das restrições."""
    view = trabalho.view
    candidatas = _por_ordem([*coletar_decisoes_que_orientam(trabalho.goal, view), *trabalho.do_tipo(TipoNo.DECISION)])
    decisoes = [no for no in candidatas if no.obter_propriedade(a.CAMPO_TIPO_DA_DECISION) != a.TIPO_RESTRICAO]
    return SecaoContexto(
        titulo=TITULO_DAS_DECISOES,
        linhas=_ou_nenhum([formatar_decisao(no, view) for no in decisoes]),
        ordem_exibicao=4,
        prioridade_retencao=PrioridadeRetencao.DECISOES,
        ids_incluidos=tuple(no.id for no in decisoes),
    )


def _secao_das_fatias(fatias: Sequence[NoGrafo]) -> SecaoContexto:
    """As fatias do plano, as abertas primeiro, cada uma com o status e o commit que a entregou."""
    ordenadas = sorted(fatias, key=lambda no: (_status_da_fatia(no) == StatusTask.CONCLUIDO.value, _ordem_da_fatia(no), no.id))
    linhas = tuple(_linha_da_fatia(no) for no in ordenadas)
    ids = tuple(no.id for no in ordenadas)
    return SecaoContexto(
        titulo=TITULO_DAS_FATIAS,
        linhas=_ou_nenhum(linhas),
        ordem_exibicao=5,
        prioridade_retencao=PrioridadeRetencao.NAVEGACAO,
        ids_incluidos=ids,
        grupos=(GrupoDeLinhas(rotulo=TipoNo.TASK.value, linhas=linhas, ids=ids),) if linhas else (),
    )


def _status_da_fatia(no: NoGrafo) -> str:
    """O status da Task, `pendente` quando ela não o diz."""
    return str(no.obter_propriedade("status", StatusTask.PENDENTE.value))


def _ordem_da_fatia(no: NoGrafo) -> int:
    """A ordem do plano quando a Task a guarda; sem ela, a do log."""
    valor = no.obter_propriedade("ordem")
    if isinstance(valor, int) and not isinstance(valor, bool):
        return valor
    return int(valor) if isinstance(valor, str) and valor.isdigit() else no.ordem.seq_criacao


def _linha_da_fatia(no: NoGrafo) -> str:
    """`- [id] rotulo [status] commit abcdef1234`; sem commit, só o status."""
    commit = str(no.obter_propriedade("commit") or "")
    entrega = f" commit {commit[:TAMANHO_DO_COMMIT_NA_VISTA]}" if commit else ""
    return f"- [{em_uma_linha(no.id)}] {em_uma_linha(no.rotulo)} [{_status_da_fatia(no)}]{entrega}"


def _secao_da_verificacao(trabalho: TrabalhoDoGoal) -> SecaoContexto:
    """A verificação mais recente do Goal: o tipo, o veredito, o commit, o que ela achou e se ainda vale."""
    ultima = verificacoes_do_goal(trabalho.view, trabalho.goal.id)[-1:]
    nos = [no for no in (trabalho.view.obter_no(verificacao.id) for verificacao in ultima) if no is not None]
    linhas = tuple(
        com_a_marca_da_conferencia(_linha_da_verificacao(verificacao), no, trabalho.conferir(no))
        for verificacao, no in zip(ultima, nos)
    )
    return SecaoContexto(
        titulo=TITULO_DA_VERIFICACAO,
        linhas=_ou_nenhum(linhas),
        ordem_exibicao=6,
        prioridade_retencao=PrioridadeRetencao.BLOQUEIOS,
        ids_incluidos=tuple(no.id for no in nos),
    )


def _linha_da_verificacao(verificacao: VerificacaoRegistrada) -> str:
    """`- [id] tipo (veredito) no commit abcdef: 3 achados, 1 bloqueantes abertos`."""
    tipo = verificacao.tipo or "sem tipo"
    commit = verificacao.commit[:TAMANHO_DO_COMMIT_NA_VISTA] or "sem commit"
    achados = f"{len(verificacao.achados)} achados, {len(verificacao.bloqueantes_abertos())} bloqueantes abertos"
    return f"- [{em_uma_linha(verificacao.id)}] {em_uma_linha(tipo)} ({em_uma_linha(verificacao.veredito)}) no commit {commit}: {achados}"


def _achados_do_goal(trabalho: TrabalhoDoGoal) -> list[NoGrafo]:
    """Os Achados que o Goal contém, os das verificações dele e os das revisões de risco das fatias."""
    view = trabalho.view
    ids = [achado.id for verificacao in verificacoes_do_goal(view, trabalho.goal.id) for achado in verificacao.achados]
    ids.extend(achado.id for fatia in trabalho.fatias for achado in achados_das_revisoes(view, fatia.id))
    nos = [view.obter_no(id_achado) for id_achado in ids]
    return _por_ordem([*trabalho.do_tipo(TipoNo.ACHADO), *(no for no in nos if no is not None)])


def _secao_dos_achados(trabalho: TrabalhoDoGoal) -> SecaoContexto:
    """Os Achados em estado `aberto`, os bloqueantes primeiro."""
    view = trabalho.view
    abertos = sorted(
        (no for no in _achados_do_goal(trabalho) if no.obter_propriedade(a.CAMPO_ESTADO) == a.ESTADO_ABERTO),
        key=lambda no: (no.obter_propriedade(a.CAMPO_GRAVIDADE) != a.GRAVIDADE_BLOQUEANTE, no.ordem.seq_criacao, no.id),
    )
    return SecaoContexto(
        titulo=TITULO_DOS_ACHADOS,
        linhas=_ou_nenhum([_linha_do_achado(no, view) for no in abertos]),
        ordem_exibicao=7,
        prioridade_retencao=PrioridadeRetencao.BLOQUEIOS,
        ids_incluidos=tuple(no.id for no in abertos),
    )


def _linha_do_achado(no: NoGrafo, view: GrafoView) -> str:
    """`- [id] [bloqueante] titulo (fere C1)`."""
    gravidade = str(no.obter_propriedade(a.CAMPO_GRAVIDADE) or "sem gravidade")
    feridos = ", ".join(sorted(aresta.destino_id for aresta in view.obter_arestas_saida(no.id, TipoAresta.FERE)))
    fere = f" (fere {em_uma_linha(feridos)})" if feridos else ""
    return f"- [{em_uma_linha(no.id)}] [{em_uma_linha(gravidade)}] {em_uma_linha(no.rotulo)}{fere}{anotar_ordem(no)}"


def _secao_das_duvidas(trabalho: TrabalhoDoGoal) -> SecaoContexto:
    """As Questions sem resposta: as que o Goal contém e as que travam uma fatia dele."""
    view = trabalho.view
    duvidas = [*trabalho.do_tipo(TipoNo.QUESTION), *(no for fatia in trabalho.fatias for no in view.obter_questoes_bloqueantes(fatia.id))]
    abertas = [
        no for no in _por_ordem(duvidas)
        if no.obter_propriedade("status", StatusQuestion.ABERTA.value) == StatusQuestion.ABERTA.value
    ]
    secao = montar_secao_de_nos(TITULO_DAS_DUVIDAS, abertas, (8, PrioridadeRetencao.BLOQUEIOS))
    return replace(secao, linhas=_ou_nenhum(secao.linhas))


def _secao_das_evidencias(trabalho: TrabalhoDoGoal) -> SecaoContexto:
    """A Evidence que deriva do Goal ou que ele contém, cada uma conferida na hora da leitura.

    É a verificação e a leitura localizada com o estado da conferência na ponta
    (`vigente`, `desatualizada`, `sem ancora`): a linha da última verificação diz
    o veredito, e esta diz se a prova ainda vale para o código de agora.
    """
    derivadas = (trabalho.view.obter_no(aresta.origem_id) for aresta in trabalho.view.obter_arestas_entrada(trabalho.goal.id, TipoAresta.DERIVA_DE))
    evidencias = _por_ordem([*trabalho.do_tipo(TipoNo.EVIDENCE), *(no for no in derivadas if no is not None and no.tipo == TipoNo.EVIDENCE)])
    linhas = tuple(formatar_evidencia_em_linha(no, trabalho.conferir(no)) for no in evidencias)
    ids = tuple(no.id for no in evidencias)
    return SecaoContexto(
        titulo=TITULO_DAS_EVIDENCIAS,
        linhas=linhas,
        ordem_exibicao=9,
        prioridade_retencao=PrioridadeRetencao.APOIO,
        ids_incluidos=ids,
        grupos=(GrupoDeLinhas(rotulo=TipoNo.EVIDENCE.value, linhas=linhas, ids=ids),) if linhas else (),
    )
