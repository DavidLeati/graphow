"""O pedido de memória como projeção: o que falta condensar e o que falta consolidar.

Antes, um motor reativo abria uma `Task` quando uma Sessao era encerrada e outra
quando um alcance passava do limite de aprendizados vigentes. As Tasks eram
assinadas como planejador, só o `proximas_tarefas` as mostrava, e no banco do
dono 21 de 25 seguiam pendentes. O pedido agora é calculado do estado, como o
fechamento da sessão: nada é gravado, e uma Task antiga de condensar ou de
consolidar, pendente ou não, não conta. Uma sessão antiga sem condensação é
pendência com ou sem Task.

Duas perguntas, só de leitura. As sessões de um Projeto por condensar: a Sessao
`concluida`, com trabalho registrado e sem Note de condensação. Os alcances por
consolidar: o Projeto, ou o global, com mais de 12 aprendizados vigentes e
nenhum substituto escrito à espera de promoção. O alcance é o da forma C, o
Projeto e o global, e o `vale_para` gravado para um Setor conta como o Projeto
que o contém.

Uma terceira, que a promoção usa: os aprendizados vigentes do Projeto que ainda
esperam promoção (`aprendizados_por_promover`). O SessionStart os lista, e a
tela de Memória os reusa nas pendências.
"""

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone

from graphow.context.alcance_do_aprendizado import alcances_efetivos
from graphow.context.fechamento import esta_encerrada, localizar_condensacao
from graphow.context.memoria import ALCANCE_GLOBAL, alcances_de, aprendizados_vigentes, expirou, substituto_promovido, substitutos_de
from graphow.core.models import NoGrafo
from graphow.core.orquestracao import ACOES_ABERTAS_PELO_GRAFO, CAMPO_ACAO, CAMPO_RETIRADO_NA_VERIFICACAO
from graphow.core.types import TipoAresta, TipoNo
from graphow.harness.pendencias_do_projeto import DescendenciaDoProjeto
from graphow.projection.graph_view import GrafoView

LIMITE_DE_VIGENTES_POR_ALCANCE: int = 12

# Só o que carrega conhecimento pede condensação. Uma sessão que só tem a
# própria telemetria, ou só as Tasks antigas de condensar, não tem o que condensar.
TIPOS_QUE_PEDEM_CONDENSACAO: frozenset[TipoNo] = frozenset(
    {
        TipoNo.GOAL,
        TipoNo.TASK,
        TipoNo.DECISION,
        TipoNo.QUESTION,
        TipoNo.ARTIFACT,
        TipoNo.EVIDENCE,
        TipoNo.NOTE,
    }
)


@dataclass(frozen=True)
class AlcanceLotado:
    """Um alcance acima do limite: o id do Projeto ou a marca global, e os vigentes que ele tem."""

    id: str
    rotulo: str
    vigentes: tuple[str, ...]


def sessoes_por_condensar(id_projeto: str, view: GrafoView) -> tuple[NoGrafo, ...]:
    """As sessões do Projeto por condensar, as mais recentes primeiro."""
    sessoes = DescendenciaDoProjeto.de(id_projeto, view).do_tipo(TipoNo.SESSAO, lambda no: esta_por_condensar(no, view))
    return tuple(reversed(sessoes))


def esta_por_condensar(sessao: NoGrafo, view: GrafoView) -> bool:
    """Sessao `concluida`, com trabalho registrado e sem a Note de condensação."""
    return (
        esta_encerrada(sessao)
        and tem_trabalho_a_condensar(sessao.id, view)
        and localizar_condensacao(sessao.id, view) is None
    )


def aprendizados_por_promover(id_projeto: str, view: GrafoView) -> tuple[NoGrafo, ...]:
    """Os aprendizados nascidos nas sessões do Projeto que ainda esperam promoção, os mais novos primeiro.

    Espera promoção o aprendizado sem alcance (nem o `vale_para`, nem a marca
    global) que nenhum promovido substituiu, que nenhuma conferência retirou
    (`retirado_na_verificacao`: a proposta que as correções tornaram falsa não
    espera promoção) e cuja validade não passou:
    registrar não dá alcance, e até a promoção ele vale só onde nasceu. Quem
    substitui outro e ainda não foi promovido espera também, e o substituído
    segue esperando junto: substituir é propor. A leitura não grava nada.
    """
    agora = datetime.now(timezone.utc).isoformat()
    nascidos = DescendenciaDoProjeto.de(id_projeto, view).do_tipo(TipoNo.APRENDIZADO, lambda no: _espera_promocao(no, view, agora))
    return tuple(sorted(nascidos, key=lambda no: (-no.ordem.seq_criacao, no.id)))


def _espera_promocao(no: NoGrafo, view: GrafoView, instante: str) -> bool:
    """Sem alcance, sem promovido que o substitua, dentro da validade e que nenhuma conferência retirou."""
    retirado = no.obter_propriedade(CAMPO_RETIRADO_NA_VERIFICACAO) is not None
    return not alcances_de(no, view) and substituto_promovido(no.id, view) is None and not expirou(no, instante) and not retirado


def alcances_por_consolidar(id_projeto: str, view: GrafoView) -> tuple[AlcanceLotado, ...]:
    """O Projeto e o global, nesta ordem, que passaram do limite e não têm consolidado esperando promoção."""
    projeto = view.obter_no(id_projeto)
    candidatos = [(id_projeto, projeto.rotulo)] if projeto is not None else []
    candidatos.append((ALCANCE_GLOBAL, ALCANCE_GLOBAL))
    lotados = (AlcanceLotado(alvo, rotulo, vigentes_no_alcance(alvo, view)) for alvo, rotulo in candidatos)
    return tuple(alcance for alcance in lotados if _precisa_consolidar(alcance, view))


def alcances_lotados_do_ramo(view: GrafoView) -> tuple[AlcanceLotado, ...]:
    """Todo Projeto e o global que passaram do limite, numa passada só pelos vigentes.

    É `alcances_por_consolidar` de cada Projeto sem repetir, para a tela que não
    escolheu Projeto: chamar a função por Projeto relê todos os vigentes a cada
    chamada, e no banco do dono são dezenas de Projetos.
    """
    agora = datetime.now(timezone.utc).isoformat()
    por_alcance: dict[str, list[str]] = defaultdict(list)
    for no in aprendizados_vigentes(view, agora):
        for alcance in alcances_efetivos(no, view):
            por_alcance[alcance].append(no.id)
    candidatos = ((alcance, _rotulo_do_alcance(alcance, view)) for alcance in sorted(por_alcance))
    lotados = (AlcanceLotado(alcance, rotulo, tuple(por_alcance[alcance])) for alcance, rotulo in candidatos if rotulo)
    return tuple(alcance for alcance in lotados if _precisa_consolidar(alcance, view))


def _rotulo_do_alcance(alcance: str, view: GrafoView) -> str:
    """O rótulo do Projeto, ou a marca global; vazio para o que não é nenhum dos dois (um Setor sem Projeto)."""
    if alcance == ALCANCE_GLOBAL:
        return ALCANCE_GLOBAL
    no = view.obter_no(alcance)
    return no.rotulo if no is not None and no.tipo == TipoNo.PROJETO else ""


def _precisa_consolidar(alcance: AlcanceLotado, view: GrafoView) -> bool:
    """Acima do limite e sem um consolidado já escrito que ninguém promoveu."""
    if len(alcance.vigentes) <= LIMITE_DE_VIGENTES_POR_ALCANCE:
        return False
    return not tem_substituto_aguardando_promocao(alcance.vigentes, view)


def vigentes_no_alcance(alcance: str, view: GrafoView) -> tuple[str, ...]:
    """Ids dos aprendizados vigentes que valem para o alcance, na ordem do log."""
    agora = datetime.now(timezone.utc).isoformat()
    return tuple(no.id for no in aprendizados_vigentes(view, agora) if alcance in alcances_efetivos(no, view))


def tem_substituto_aguardando_promocao(vigentes: tuple[str, ...], view: GrafoView) -> bool:
    """Algum vigente já tem um consolidado escrito que ninguém promoveu ainda.

    Os vigentes são, por definição, os que nenhum promovido substituiu; se algum
    deles tem substituto, esse substituto está à espera de promoção.
    """
    return any(substitutos_de(id_no, view) for id_no in vigentes)


def produzidos_pela_sessao(id_sessao: str, view: GrafoView) -> tuple[NoGrafo, ...]:
    """Nós que a sessão produziu, na ordem estável dos identificadores."""
    nos = (view.obter_no(aresta.destino_id) for aresta in view.obter_arestas_saida(id_sessao, TipoAresta.PRODUZ))
    return tuple(sorted((no for no in nos if no is not None), key=lambda no: no.id))


def tem_trabalho_a_condensar(id_sessao: str, view: GrafoView) -> bool:
    """Há conhecimento na sessão além da telemetria e das Tasks antigas de condensar e consolidar."""
    return any(
        no.tipo in TIPOS_QUE_PEDEM_CONDENSACAO and not eh_tarefa_aberta_pelo_grafo(no)
        for no in produzidos_pela_sessao(id_sessao, view)
    )


def eh_tarefa_aberta_pelo_grafo(no: NoGrafo) -> bool:
    """A Task antiga que o motor reativo abria para condensar ou consolidar: legado no log, não trabalho."""
    return no.tipo == TipoNo.TASK and str(no.obter_propriedade(CAMPO_ACAO, "")) in ACOES_ABERTAS_PELO_GRAFO
