"""A vista de retomada: o que o hook de início imprime para o agente ler antes de trabalhar.

O ambiente injeta no contexto do agente o que o hook de SessionStart escreve na
saída padrão. A vista é curta e sempre igual na forma: o Projeto do repositório
e o id da sessão, os Goals abertos e as dúvidas abertas dele, os aprendizados que
valem para o Projeto, o que a sessão anterior com trabalho deixou, o que a memória
pede (sessões por condensar, alcances por consolidar), os aprendizados que
esperam promoção com a regra do modo do Projeto, e o protocolo.
É o que faz a memória chegar sem depender de skill instalada nem de CLAUDE.md
que fale dela. O Projeto é o alvo da memória: o Setor é legado, e o que foi
promovido a um Setor vale para o Projeto que o contém. Num repositório sem
Projeto, a vista diz só o id da sessão e o protocolo; o hook nunca cria nó.
"""

from collections import Counter
from dataclasses import dataclass

from graphow.context.aprendizados_aplicaveis import PedidoDeMemoria, montar_secao_de_aprendizados
from graphow.context.fechamento import localizar_condensacao
from graphow.context.governanca_vigente import resolver_politica_na_vista
from graphow.context.memoria import formatar_aprendizado, substituto_promovido
from graphow.context.pendencias_de_memoria import (
    LIMITE_DE_VIGENTES_POR_ALCANCE,
    alcances_por_consolidar,
    eh_tarefa_aberta_pelo_grafo,
    produzidos_pela_sessao,
    aprendizados_por_promover,
    sessoes_por_condensar,
    tem_trabalho_a_condensar,
)
from graphow.context.protocolo import montar_protocolo
from graphow.context.secoes import em_uma_linha
from graphow.core.models import NoGrafo
from graphow.core.modo_do_projeto import MODO_AUTONOMO
from graphow.core.types import StatusSessao, TipoNo
from graphow.harness.pendencias_do_projeto import DescendenciaDoProjeto, duvida_esta_aberta, goal_esta_aberto
from graphow.orquestrador.modo_do_laco import modo_do_goal
from graphow.projection.fechamento import FechamentoDeSubarvore
from graphow.projection.graph_view import GrafoView

TITULO_DA_VISTA: str = "Memoria do graphow para esta sessao"
TITULO_DOS_GOALS: str = "### Goals abertos"
TITULO_DAS_DUVIDAS: str = "### Duvidas abertas"
TITULO_DOS_APRENDIZADOS: str = "### Aprendizados aplicaveis"
TITULO_DA_SESSAO_ANTERIOR: str = "### Sessao anterior"
TITULO_DA_SESSAO_RETOMADA: str = "### Esta sessao (retomada)"
TITULO_DA_MEMORIA_POR_FAZER: str = "### Memoria por fazer"
TITULO_DOS_APRENDIZADOS_POR_PROMOVER: str = "### Aprendizados por promover"
REGRA_DA_PROMOCAO_AUTONOMA: str = (
    "Regra: modo autonomo: outra sessao promove ao Projeto com `promover_aprendizado` "
    "(id_aprendizado, id_sessao, alvo projeto); quem registrou nao promove o proprio, e o global e na tela de Memoria."
)
REGRA_DA_PROMOCAO_SUPERVISIONADA: str = (
    "Regra: modo supervisionado: o dono promove na tela de Memoria, e `promover_aprendizado` recusa; o global tambem e na tela."
)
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
        *_linhas_da_sessao_anterior(descendencia, pedido),
        *_linhas_da_sessao_retomada(pedido),
        *_linhas_de_memoria_por_fazer(projeto.id, pedido.view),
        *_linhas_de_promocao_pendente(projeto.id, pedido.view),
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
    return (titulo, *_ate_o_limite(linhas))


def _ate_o_limite(linhas: list[str]) -> list[str]:
    """As primeiras linhas até o limite e, se sobrou, a que conta quantas ficaram de fora."""
    mantidas = linhas[:LIMITE_DE_PENDENCIAS]
    if len(linhas) > LIMITE_DE_PENDENCIAS:
        mantidas.append(f"- ... e mais {len(linhas) - LIMITE_DE_PENDENCIAS} (use `ler_vista` no Projeto ou `buscar`)")
    return mantidas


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


def _linhas_de_memoria_por_fazer(id_projeto: str, view: GrafoView) -> tuple[str, ...]:
    """O que a memória pede, calculado do estado: as sessões por condensar e os alcances por consolidar."""
    condensar = [
        f"- condensar a sessao {sessao.id} ({_recortar(sessao.rotulo, LIMITE_DE_CARACTERES_DA_PERGUNTA)}): "
        "`condensar_sessao` grava a condensacao."
        for sessao in sessoes_por_condensar(id_projeto, view)
    ]
    consolidar = [
        f"- consolidar {alcance.id}: {len(alcance.vigentes)} aprendizados vigentes, passa de {LIMITE_DE_VIGENTES_POR_ALCANCE}; "
        "`registrar_aprendizado` com `substitui` para os absorvidos."
        for alcance in alcances_por_consolidar(id_projeto, view)
    ]
    if not condensar and not consolidar:
        return ()
    return _com_excedente(TITULO_DA_MEMORIA_POR_FAZER, [*consolidar, *condensar], "")


def _linhas_de_promocao_pendente(id_projeto: str, view: GrafoView) -> tuple[str, ...]:
    """O que espera promoção no Projeto, com a regra do modo dele numa linha; nada quando nada espera."""
    esperam = aprendizados_por_promover(id_projeto, view)
    if not esperam:
        return ()
    regra = REGRA_DA_PROMOCAO_AUTONOMA if modo_do_goal(view, id_projeto, None).modo == MODO_AUTONOMO else REGRA_DA_PROMOCAO_SUPERVISIONADA
    linhas = [f"- aguarda promocao [{no.id}] {_recortar(no.rotulo, LIMITE_DE_CARACTERES_DA_PERGUNTA)}" for no in esperam]
    return (TITULO_DOS_APRENDIZADOS_POR_PROMOVER, regra, *_ate_o_limite(linhas))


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
    condensacao = localizar_condensacao(sessao.id, view)
    if condensacao is not None:
        linhas.append(f"  condensacao [{condensacao.id}]: {_recortar(condensacao.corpo)}")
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


def _recortar(texto: str, limite: int = LIMITE_DE_CARACTERES_DA_CONDENSACAO) -> str:
    """Uma linha só, cortada no limite: o texto inteiro fica para `ler_vista`."""
    plano = " ".join(texto.split())
    if len(plano) <= limite:
        return plano
    return plano[: limite - 3] + "..."
