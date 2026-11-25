"""A vista de retomada: o que o hook de início imprime para o agente ler antes de trabalhar.

O ambiente injeta no contexto do agente o que o hook de SessionStart escreve na
saída padrão. A vista é curta e sempre igual na forma: o Projeto do repositório
e o id da sessão, os Goals abertos e as dúvidas abertas dele, os aprendizados que
valem para o Projeto, o que a sessão anterior com trabalho deixou e o protocolo.
É o que faz a memória chegar sem depender de skill instalada nem de CLAUDE.md
que fale dela. O Projeto é o alvo da memória: o Setor é legado, e o que foi
promovido a um Setor vale para o Projeto que o contém. Num repositório sem
Projeto, a vista diz só o id da sessão e o protocolo; o hook nunca cria nó.
"""

from collections import Counter
from dataclasses import dataclass

from graphow.context.aprendizados_aplicaveis import PedidoDeMemoria, montar_secao_de_aprendizados
from graphow.context.fechamento import CAMPO_CORPO, localizar_condensacao
from graphow.context.governanca_vigente import resolver_politica_na_vista
from graphow.context.memoria import formatar_aprendizado, substituto_promovido
from graphow.context.protocolo import montar_protocolo
from graphow.context.secoes import em_uma_linha
from graphow.core.models import NoGrafo
from graphow.core.types import StatusSessao, StatusTask, TipoNo
from graphow.harness.pendencias_do_projeto import DescendenciaDoProjeto, duvida_esta_aberta, goal_esta_aberto
from graphow.projection.fechamento import FechamentoDeSubarvore
from graphow.projection.graph_view import GrafoView
from graphow.reactive.condensacao import (
    eh_tarefa_aberta_pelo_grafo,
    eh_tarefa_de_condensacao,
    produzidos_pela_sessao,
    tem_condensacao_pendente,
    tem_trabalho_a_condensar,
)
from graphow.reactive.consolidacao import alcances_do_setor, tarefas_de_consolidacao_pendentes, vigentes_no_alcance

TITULO_DA_VISTA: str = "Memoria do graphow para esta sessao"
TITULO_DOS_GOALS: str = "### Goals abertos"
TITULO_DAS_DUVIDAS: str = "### Duvidas abertas"
TITULO_DOS_APRENDIZADOS: str = "### Aprendizados aplicaveis"
TITULO_DA_SESSAO_ANTERIOR: str = "### Sessao anterior"
TITULO_DA_SESSAO_RETOMADA: str = "### Esta sessao (retomada)"
LIMITE_DE_APRENDIZADOS: int = 12
LIMITE_DE_PENDENCIAS: int = 8
LIMITE_DE_CARACTERES_DA_CONDENSACAO: int = 600
LIMITE_DE_CARACTERES_DA_PERGUNTA: int = 160
SEM_APRENDIZADOS: str = (
    "- nenhum aprendizado registrado para este projeto ainda: "
    "o que aprender aqui entra por `registrar_aprendizado`."
)
SEM_SESSAO_ANTERIOR: str = "- nenhuma sessao anterior com trabalho registrado neste Projeto."
SEM_GOALS: str = "- nenhum Goal aberto neste Projeto."
SEM_DUVIDAS: str = "- nenhuma duvida aberta neste Projeto."
SEM_PROJETO: str = (
    "Este repositorio ainda nao tem Projeto no grafo: a sessao nasce na primeira escrita de memoria, "
    "e o Projeto e criado pelo humano ou pelo gerente."
)


@dataclass(frozen=True)
class PedidoDeRetomada:
    """O que a vista precisa: a projeção, a sessão que abre e o Projeto do repositório (vazio se não há)."""

    view: GrafoView
    id_sessao: str
    id_projeto: str = ""


def montar_vista_de_retomada(pedido: PedidoDeRetomada) -> tuple[str, ...]:
    """As linhas da vista, prontas para a saída padrão do hook; só a sessão e o protocolo quando não há Projeto."""
    projeto = pedido.view.obter_no(pedido.id_projeto) if pedido.id_projeto else None
    if projeto is None or projeto.tipo != TipoNo.PROJETO:
        return _vista_sem_projeto(pedido)
    descendencia = DescendenciaDoProjeto.de(projeto.id, pedido.view)
    politica = resolver_politica_na_vista(projeto.id, pedido.view)
    return (
        f"## {TITULO_DA_VISTA}",
        f"Projeto {em_uma_linha(projeto.rotulo)} ({projeto.id}) | Sessao {pedido.id_sessao}",
        *_linhas_de_goals(descendencia),
        *_linhas_de_duvidas(descendencia),
        *_linhas_de_aprendizados(projeto, descendencia, pedido.view),
        *_linhas_de_consolidacao(projeto.id, pedido.view),
        *_linhas_da_sessao_anterior(descendencia, pedido),
        *_linhas_da_sessao_retomada(pedido),
        "",
        *montar_protocolo(id_sessao=pedido.id_sessao, politica=politica),
    )


def _vista_sem_projeto(pedido: PedidoDeRetomada) -> tuple[str, ...]:
    """O id da sessão, que as ferramentas de memória pedem, e o protocolo: o repositório não tem Projeto."""
    politica = resolver_politica_na_vista(pedido.id_sessao, pedido.view)
    return (
        f"## {TITULO_DA_VISTA}",
        f"Sessao {pedido.id_sessao}",
        SEM_PROJETO,
        "",
        *montar_protocolo(id_sessao=pedido.id_sessao, politica=politica),
    )


def _com_excedente(titulo: str, linhas: list[str], vazio: str) -> tuple[str, ...]:
    """O título e até o limite de linhas; o que passa vira uma linha que diz quantas ficaram de fora."""
    if not linhas:
        return (titulo, vazio)
    mantidas = linhas[:LIMITE_DE_PENDENCIAS]
    if len(linhas) > LIMITE_DE_PENDENCIAS:
        mantidas.append(f"- ... e mais {len(linhas) - LIMITE_DE_PENDENCIAS} (use `ler_vista` no Projeto ou `buscar`)")
    return (titulo, *mantidas)


def _linhas_de_goals(descendencia: DescendenciaDoProjeto) -> tuple[str, ...]:
    """Os Goals do Projeto que ninguém concluiu, com o id e o status."""
    linhas = [
        f"- [{goal.id}] {em_uma_linha(goal.rotulo)} (status {goal.obter_propriedade('status', 'sem status')})"
        for goal in descendencia.do_tipo(TipoNo.GOAL, goal_esta_aberto)
    ]
    return _com_excedente(TITULO_DOS_GOALS, linhas, SEM_GOALS)


def _linhas_de_duvidas(descendencia: DescendenciaDoProjeto) -> tuple[str, ...]:
    """As dúvidas abertas no Projeto, com o id para `aguardar_resposta` e `responder_questao`."""
    linhas = [
        f"- [{duvida.id}] {_recortar(_pergunta(duvida), LIMITE_DE_CARACTERES_DA_PERGUNTA)}"
        for duvida in descendencia.do_tipo(TipoNo.QUESTION, duvida_esta_aberta)
    ]
    return _com_excedente(TITULO_DAS_DUVIDAS, linhas, SEM_DUVIDAS)


def _pergunta(duvida: NoGrafo) -> str:
    """O texto da dúvida: a propriedade `pergunta` ou, nas antigas, o rótulo."""
    return str(duvida.obter_propriedade("pergunta", "")).strip() or duvida.rotulo


def _linhas_de_aprendizados(projeto: NoGrafo, descendencia: DescendenciaDoProjeto, view: GrafoView) -> tuple[str, ...]:
    """Os que valem para o Projeto e para o global, e os nascidos nele ainda sem promoção, os mais novos primeiro."""
    secao = montar_secao_de_aprendizados(PedidoDeMemoria(alvo=projeto, view=view, incluir_descricao=False))
    locais = _aprendizados_locais(descendencia, view, excluidos=frozenset(secao.ids_incluidos))
    linhas = [*secao.linhas, *(formatar_aprendizado(no, view) for no in locais)]
    if not linhas:
        return (TITULO_DOS_APRENDIZADOS, SEM_APRENDIZADOS)
    excedente = len(linhas) - LIMITE_DE_APRENDIZADOS
    mantidas = linhas[:LIMITE_DE_APRENDIZADOS]
    if excedente > 0:
        mantidas.append(f"- ... e mais {excedente} (use `ler_vista` no Projeto ou `buscar`)")
    return (TITULO_DOS_APRENDIZADOS, f"  {secao.titulo}", *mantidas)


def _linhas_de_consolidacao(id_projeto: str, view: GrafoView) -> tuple[str, ...]:
    """A Task de consolidar que o grafo abriu para um alcance do Projeto, com o id para assumir."""
    return tuple(
        f"- consolidacao pendente: Task {tarefa.id} ({len(vigentes_no_alcance(alcance.id, view))} aprendizados "
        f"vigentes em {alcance.id}): assuma-a e registre os consolidados."
        for alcance in alcances_do_setor(id_projeto, view)
        for tarefa in tarefas_de_consolidacao_pendentes(alcance.id, view)
    )


def _aprendizados_locais(
    descendencia: DescendenciaDoProjeto, view: GrafoView, *, excluidos: frozenset[str]
) -> tuple[NoGrafo, ...]:
    """Aprendizados nascidos nas sessões do Projeto e ainda em vigor: até a promoção, valem só onde nasceram."""
    nascidos = descendencia.do_tipo(
        TipoNo.APRENDIZADO, lambda no: no.id not in excluidos and substituto_promovido(no.id, view) is None
    )
    return tuple(sorted(nascidos, key=lambda no: (-no.ordem.seq_criacao, no.id)))


def _linhas_da_sessao_anterior(descendencia: DescendenciaDoProjeto, pedido: PedidoDeRetomada) -> tuple[str, ...]:
    """O que a sessão anterior com trabalho deixou, e se a condensação dela ficou por fazer."""
    anterior = _sessao_anterior(descendencia, pedido)
    if anterior is None:
        return (TITULO_DA_SESSAO_ANTERIOR, SEM_SESSAO_ANTERIOR)
    cabecalho = f"- [{em_uma_linha(anterior.id)}] {em_uma_linha(anterior.rotulo)}"
    return (TITULO_DA_SESSAO_ANTERIOR, cabecalho, *_descrever_sessao(anterior, pedido.view))


def _sessao_anterior(descendencia: DescendenciaDoProjeto, pedido: PedidoDeRetomada) -> NoGrafo | None:
    """A sessão mais recente do Projeto, pendurada nele ou num Setor, que não é a que abre e deixou trabalho."""
    outras = [no for no in descendencia.do_tipo(TipoNo.SESSAO) if no.id != pedido.id_sessao]
    com_trabalho = (no for no in reversed(outras) if tem_trabalho_a_condensar(no.id, pedido.view))
    return next(com_trabalho, None)


def _linhas_da_sessao_retomada(pedido: PedidoDeRetomada) -> tuple[str, ...]:
    """Quando a sessão já existia e já registrou trabalho, diz o que ela mesma deixou."""
    sessao = pedido.view.obter_no(pedido.id_sessao)
    if sessao is None or not tem_trabalho_a_condensar(sessao.id, pedido.view):
        return ()
    return (TITULO_DA_SESSAO_RETOMADA, *_descrever_sessao(sessao, pedido.view))


def _descrever_sessao(sessao: NoGrafo, view: GrafoView) -> tuple[str, ...]:
    """Balanço, fechamento e condensação de uma sessão com trabalho, em poucas linhas."""
    linhas = [f"  {_balanco(sessao, view)}", *(f"  {linha}" for linha in _fechamento(sessao, view).descrever())]
    nota = localizar_condensacao(sessao.id, view)
    if nota is not None:
        corpo = str(nota.obter_propriedade(CAMPO_CORPO, "")).strip() or nota.rotulo
        linhas.append(f"  condensacao [{nota.id}]: {_recortar(corpo)}")
    elif tem_condensacao_pendente(sessao.id, view):
        pendente = _tarefa_de_condensacao_pendente(sessao, view)
        linhas.append(f"  condensacao pendente: Task {pendente}: assuma-a e escreva a Note de condensacao.")
    return tuple(linhas)


def _balanco(sessao: NoGrafo, view: GrafoView) -> str:
    """Status e contagem por tipo do que a sessão produziu, sem a telemetria e sem as Tasks que o grafo abriu."""
    status = str(sessao.obter_propriedade("status", StatusSessao.ATIVA.value))
    contagem = Counter(
        no.tipo.value
        for no in produzidos_pela_sessao(sessao.id, view)
        if no.tipo != TipoNo.RUN and not eh_tarefa_aberta_pelo_grafo(no)
    )
    registros = ", ".join(f"{total} {tipo}" for tipo, total in sorted(contagem.items()))
    return f"status {status} | {registros}"


def _fechamento(sessao: NoGrafo, view: GrafoView) -> FechamentoDeSubarvore:
    """O esqueleto determinístico do rollup, ou um vazio quando a sessão não contém nada."""
    resumo = view.obter_resumo(sessao.id)
    return resumo.fechamento if resumo is not None else FechamentoDeSubarvore()


def _tarefa_de_condensacao_pendente(sessao: NoGrafo, view: GrafoView) -> str:
    """O id da Task de condensar ainda aberta, para o agente assumi-la sem procurar."""
    pendentes = [
        no.id
        for no in produzidos_pela_sessao(sessao.id, view)
        if eh_tarefa_de_condensacao(no)
        and str(no.obter_propriedade("status", StatusTask.PENDENTE.value)) != StatusTask.CONCLUIDO.value
    ]
    return pendentes[0] if pendentes else ""


def _recortar(texto: str, limite: int = LIMITE_DE_CARACTERES_DA_CONDENSACAO) -> str:
    """Uma linha só, cortada no limite: o texto inteiro fica para `ler_vista`."""
    plano = " ".join(texto.split())
    if len(plano) <= limite:
        return plano
    return plano[: limite - 3] + "..."
