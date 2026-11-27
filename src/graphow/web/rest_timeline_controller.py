"""Controlador REST especializado na Timeline de eventos bitemporais e Replay Temporal."""

from collections.abc import Sequence
from typing import Any

from graphow.core.events import EventoLog
from graphow.core.models import GrafoEstado
from graphow.core.ontologia import TIPOS_LEGADOS
from graphow.core.types import TipoNo
from graphow.projection.graph_view import GrafoView
from graphow.projection.reducer import GrafoReducer
from graphow.storage.interfaces import RepositorioEventos
from graphow.web.dto import DadosArestaVisual, DadosCanvasVisual, DadosNoVisual
from graphow.web.legado_do_canvas import LegadoDoGrafo, levantar_legado
from graphow.web.mapeamento_escopo import MapeadorEscopo

TIPOS_LEGADOS_EM_TEXTO: frozenset[str] = frozenset(tipo.value for tipo in TIPOS_LEGADOS)
PREFIXO_DA_TELEMETRIA: str = "execucao_"
CHAVES_DE_NO_NO_EVENTO: tuple[str, ...] = ("id", "origem_id", "destino_id")


def _legado_do_estado(estado: GrafoEstado) -> LegadoDoGrafo:
    """O legado do estado: os nós de tipo legado e os que pendem de um Setor."""
    view = GrafoView(estado)
    return levantar_legado(view, MapeadorEscopo().mapear_setores(view))


def _evento_e_legado(evento: EventoLog, legado: LegadoDoGrafo) -> bool:
    """A telemetria das execuções, a criação de nó de tipo legado e o que toca um nó legado do estado atual."""
    carga = evento.payload
    if evento.tipo_evento.value.startswith(PREFIXO_DA_TELEMETRIA) or carga.get("tipo") in TIPOS_LEGADOS_EM_TEXTO:
        return True
    return any(legado.contem(str(carga[chave])) for chave in CHAVES_DE_NO_NO_EVENTO if chave in carga)


class TimelineWebController:
    """Controlador para leitura cronológica do log e reconstrução de estado histórico."""

    def __init__(self, repositorio: RepositorioEventos) -> None:
        self._repositorio: RepositorioEventos = repositorio

    def obter_eventos(
        self,
        ramo_id: str = "main",
        autor: str | None = None,
        papel: str | None = None,
        *,
        legado: bool = False,
    ) -> list[dict[str, Any]]:
        """Recupera lista cronológica de eventos com filtros opcionais por autor e papel.

        Os eventos do legado (a telemetria das execuções, os nós de tipo legado
        e o que pende de um Setor) só vêm com `legado`.
        """
        eventos = self._repositorio.ler_eventos(ramo_id)
        fora = LegadoDoGrafo() if legado else _legado_do_estado(GrafoReducer.reconstruir(eventos))
        resultado: list[dict[str, Any]] = []
        for e in eventos:
            if not legado and _evento_e_legado(e, fora):
                continue
            if autor is not None and e.autor != autor:
                continue
            if papel is not None and e.papel.value != papel:
                continue
            resultado.append(self._formatar_evento(e))
        return resultado

    def _formatar_evento(self, e: EventoLog) -> dict[str, Any]:
        """Converte um EventoLog em representação de dicionário para serialização JSON."""
        return {
            "seq": e.seq,
            "id": e.id,
            "timestamp": e.timestamp_utc,
            "autor": e.autor,
            "papel": e.papel.value,
            "origem": e.origem.value,
            "tipo": e.tipo_evento.value,
            "ramo_id": e.ramo_id,
            "payload": dict(e.payload),
            "trace_id": e.trace_id,
            "versao_ontologia": e.versao_ontologia,
        }

    def obter_estado_na_versao(self, versao_alvo: int, ramo_id: str = "main", *, legado: bool = False) -> DadosCanvasVisual:
        """Reconstrói o estado do grafo como existia na versão de log informada; o legado só com `legado`."""
        eventos = self._repositorio.ler_eventos(ramo_id)
        eventos_filtrados: Sequence[EventoLog] = [e for e in eventos if e.seq <= versao_alvo]
        estado_historico: GrafoEstado = GrafoReducer.reconstruir(eventos_filtrados)
        view = GrafoView(estado_historico)
        marcado = _legado_do_estado(estado_historico)
        nos_visuais = [
            DadosNoVisual(id=n.id, tipo=n.tipo.value, rotulo=n.rotulo, propriedades=dict(n.propriedades), legado=marcado.contem(n.id))
            for n in view.listar_todos_os_nos()
            if n.tipo != TipoNo.GOVERNANCA and (legado or not marcado.contem(n.id))
        ]
        ids = {n.id for n in nos_visuais}
        arestas_visuais = [
            DadosArestaVisual(id=a.id, origem_id=a.origem_id, destino_id=a.destino_id, tipo=a.tipo.value)
            for a in view.listar_todas_as_arestas()
            if a.origem_id in ids and a.destino_id in ids
        ]
        return DadosCanvasVisual(
            ramo_id=ramo_id,
            versao_log=view.versao_log,
            total_nos=len(nos_visuais),
            total_arestas=len(arestas_visuais),
            nos=nos_visuais,
            arestas=arestas_visuais,
        )
