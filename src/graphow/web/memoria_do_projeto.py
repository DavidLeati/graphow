"""O recorte da tela de Memória por Projeto: o que é dele, o que é trabalho e o que está pendente.

A regra das pendências mora em `context/pendencias_de_memoria.py` e a tela só
a chama; aqui ficam as duas escolhas que são da tela. O que pertence ao Projeto:
o aprendizado nascido numa sessão dele e o que vale para ele, por promoção ao
Projeto ou ao Setor que o contém. E o que a lista de sessões mostra: a sessão
com trabalho registrado, não a que só tem a própria telemetria (o Run, que o
hook grava a cada execução, e as Tasks antigas de condensar e de consolidar).
"""

from collections.abc import Iterable
from dataclasses import dataclass

from graphow.context.alcance_do_aprendizado import alcances_efetivos
from graphow.context.pendencias_de_memoria import (
    alcances_lotados_do_ramo,
    alcances_por_consolidar,
    aprendizados_por_promover,
    eh_tarefa_aberta_pelo_grafo,
    produzidos_pela_sessao,
    sessoes_por_condensar,
)
from graphow.core.models import NoGrafo
from graphow.core.types import TipoNo
from graphow.harness.pendencias_do_projeto import DescendenciaDoProjeto
from graphow.projection.graph_view import GrafoView
from graphow.web.dto import AlcanceLotadoWeb, PendenciasDeMemoriaWeb


@dataclass(frozen=True)
class RecorteDaMemoria:
    """Os aprendizados e as sessões que a tela mostra, e quantas sessões só com telemetria ela escondeu."""

    aprendizados: tuple[NoGrafo, ...]
    sessoes: tuple[NoGrafo, ...]
    escondidas: int


def eh_projeto(id_projeto: str, view: GrafoView) -> bool:
    """O id nomeia um Projeto presente no grafo."""
    no = view.obter_no(id_projeto)
    return no is not None and no.tipo == TipoNo.PROJETO


def tem_trabalho_registrado(sessao: NoGrafo, view: GrafoView) -> bool:
    """A sessão produziu algo além do Run e das Tasks antigas de condensar e consolidar."""
    return any(
        no.tipo != TipoNo.RUN and not eh_tarefa_aberta_pelo_grafo(no) for no in produzidos_pela_sessao(sessao.id, view)
    )


def recortar(id_projeto: str, view: GrafoView, *, com_telemetria: bool) -> RecorteDaMemoria:
    """O ramo inteiro quando não há Projeto, e só o que é do Projeto quando há; sessões com trabalho, salvo pedido."""
    aprendizados = view.listar_nos_por_tipo(TipoNo.APRENDIZADO)
    sessoes = view.listar_nos_por_tipo(TipoNo.SESSAO)
    if id_projeto:
        aprendizados = _do_projeto(aprendizados, id_projeto, view)
        sob_o_projeto = {no.id for no in DescendenciaDoProjeto.de(id_projeto, view).do_tipo(TipoNo.SESSAO)}
        sessoes = [no for no in sessoes if no.id in sob_o_projeto]
    com_trabalho = [no for no in sessoes if tem_trabalho_registrado(no, view)]
    return RecorteDaMemoria(
        aprendizados=tuple(aprendizados),
        sessoes=tuple(sessoes if com_telemetria else com_trabalho),
        escondidas=len(sessoes) - len(com_trabalho),
    )


def montar_pendencias(id_projeto: str, view: GrafoView) -> PendenciasDeMemoriaWeb:
    """As pendências do Projeto, ou de todos eles quando não há filtro, sem repetir nenhuma."""
    projetos = [id_projeto] if id_projeto else [no.id for no in view.listar_nos_por_tipo(TipoNo.PROJETO)]
    sessoes = {no.id: no for p in projetos for no in sessoes_por_condensar(p, view)}
    aprendizados = {no.id: no for p in projetos for no in aprendizados_por_promover(p, view)}
    lotados = alcances_por_consolidar(id_projeto, view) if id_projeto else alcances_lotados_do_ramo(view)
    return PendenciasDeMemoriaWeb(
        sessoes_por_condensar=_ids_do_mais_novo(sessoes.values()),
        alcances_por_consolidar=tuple(
            AlcanceLotadoWeb(id=a.id, rotulo=a.rotulo, total=len(a.vigentes), vigentes=a.vigentes) for a in lotados
        ),
        aprendizados_por_promover=_ids_do_mais_novo(aprendizados.values()),
    )


def _do_projeto(aprendizados: list[NoGrafo], id_projeto: str, view: GrafoView) -> list[NoGrafo]:
    """Os que nasceram numa sessão do Projeto e os que valem para ele, por promoção ao Projeto ou ao Setor dele."""
    nascidos = {no.id for no in DescendenciaDoProjeto.de(id_projeto, view).do_tipo(TipoNo.APRENDIZADO)}
    return [no for no in aprendizados if no.id in nascidos or id_projeto in alcances_efetivos(no, view)]


def _ids_do_mais_novo(nos: Iterable[NoGrafo]) -> tuple[str, ...]:
    """Ids dos nós, o mais novo no log primeiro."""
    return tuple(no.id for no in sorted(nos, key=lambda no: (-no.ordem.seq_criacao, no.id)))
