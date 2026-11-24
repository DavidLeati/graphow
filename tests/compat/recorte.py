"""Recorte do log real para os testes de compatibilidade: preserva o log inteiro na forma.

Diferente de `avaliacao/recorte_do_log.py` (que filtrava apenas Goals com tres
ou mais Tasks), aqui toda a historia do banco entra no recorte: os 14 tipos de
no, os 14 tipos de aresta, os seis papeis, as oito versoes de ontologia, as
remocoes e os eventos de execucao. Se o arquivo comprimido passar de 1 MB,
`calcular_recorte` aceita um subconjunto de Runs amostrados e retira apenas os
Runs de fora e as arestas que incidem neles.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
import json
from typing import Any

CAMPOS_DE_REFERENCIA: frozenset[str] = frozenset({"corrige", "id_alvo", "substitui"})
TIPO_RUN: str = "Run"


@dataclass(frozen=True)
class EventoBruto:
    """Evento do banco com o payload ja decodificado."""

    id: str
    seq: int
    tipo_evento: str
    payload: dict[str, Any]


@dataclass(frozen=True)
class Historia:
    """Tudo o que o log chegou a criar: tipo de cada no, arestas e a sessao de cada Run."""

    tipos: dict[str, str]
    arestas: dict[str, tuple[str, str, str]]
    sessao_do_run: dict[str, str]
    referencias: dict[str, set[str]]


@dataclass(frozen=True)
class Recorte:
    """Nos e arestas que entram no recorte anonimizado."""

    nos: dict[str, str]
    arestas: frozenset[str]
    runs_total: int
    runs_mantidos: int


def id_do_run(evento: EventoBruto) -> str:
    """Identificador do Run de um evento de execucao, igual ao que a projecao usa."""
    return str(evento.payload.get("id", f"run-{evento.id}"))


class _Levantamento:
    """Acumula, evento a evento, o que o log criou."""

    def __init__(self) -> None:
        self.tipos: dict[str, str] = {}
        self.arestas: dict[str, tuple[str, str, str]] = {}
        self.sessao_do_run: dict[str, str] = {}
        self.referencias: dict[str, set[str]] = defaultdict(set)

    def registrar(self, evento: EventoBruto) -> None:
        """Anota o no, a aresta ou o Run que o evento cria."""
        if evento.tipo_evento == "no_criado":
            self.tipos[str(evento.payload["id"])] = str(evento.payload["tipo"])
        if evento.tipo_evento == "aresta_criada":
            self._registrar_aresta(evento.payload)
        if evento.tipo_evento.startswith("execucao_"):
            self._registrar_run(evento)
        self._registrar_referencias(evento)

    def _registrar_aresta(self, carga: dict[str, Any]) -> None:
        """Guarda origem, destino e tipo da aresta criada."""
        self.arestas[str(carga["id"])] = (
            str(carga["origem_id"]),
            str(carga["destino_id"]),
            str(carga["tipo"]),
        )

    def _registrar_run(self, evento: EventoBruto) -> None:
        """O Run nasce no evento de execucao, ligado a sessao que o evento cita."""
        id_run = id_do_run(evento)
        self.tipos.setdefault(id_run, TIPO_RUN)
        if evento.payload.get("id_sessao"):
            self.sessao_do_run[id_run] = str(evento.payload["id_sessao"])

    def _registrar_referencias(self, evento: EventoBruto) -> None:
        """Guarda, por no, os ids que ele cita em propriedades de referencia."""
        if evento.tipo_evento not in ("no_criado", "no_atualizado"):
            return
        propriedades = evento.payload.get("propriedades") or {}
        citados = [propriedades[c] for c in CAMPOS_DE_REFERENCIA & propriedades.keys()]
        self.referencias[str(evento.payload["id"])].update(c for c in citados if isinstance(c, str))

    def historia(self) -> Historia:
        """Fecha o levantamento."""
        return Historia(self.tipos, self.arestas, self.sessao_do_run, dict(self.referencias))


def levantar_historia(eventos: Iterable[EventoBruto]) -> Historia:
    """Varre o log uma vez e junta todos os nos e arestas criados na historia."""
    levantamento = _Levantamento()
    for evento in eventos:
        levantamento.registrar(evento)
    return levantamento.historia()


def runs_ordenados(historia: Historia) -> list[str]:
    """Lista deterministica dos ids de Run na historia."""
    return sorted(id_no for id_no, tipo in historia.tipos.items() if tipo == TIPO_RUN)


def amostrar_runs(historia: Historia, limite_runs: int) -> frozenset[str]:
    """Seleciona de forma uniforme ate `limite_runs` Runs quando o recorte excede 1 MB."""
    todos = runs_ordenados(historia)
    if limite_runs >= len(todos):
        return frozenset(todos)
    if limite_runs <= 0:
        return frozenset()
    passo = len(todos) / limite_runs
    return frozenset(todos[int(i * passo)] for i in range(limite_runs))


def calcular_recorte(historia: Historia, runs_mantidos: frozenset[str] | None = None) -> Recorte:
    """Recorte do log inteiro, ou com Runs amostrados mantendo toda aresta com as duas pontas."""
    todos_runs = frozenset(runs_ordenados(historia))
    mantidos = todos_runs if runs_mantidos is None else (todos_runs & runs_mantidos)
    nos = {
        id_no: tipo
        for id_no, tipo in historia.tipos.items()
        if tipo != TIPO_RUN or id_no in mantidos
    }
    arestas = frozenset(
        id_aresta
        for id_aresta, (origem, destino, _) in historia.arestas.items()
        if origem in nos and destino in nos
    )
    return Recorte(nos=nos, arestas=arestas, runs_total=len(todos_runs), runs_mantidos=len(mantidos))


def eventos_brutos(linhas: Sequence[Any]) -> list[EventoBruto]:
    """Converte as linhas do banco em eventos com payload decodificado."""
    return [
        EventoBruto(
            id=str(linha["id"]),
            seq=int(linha["seq"]),
            tipo_evento=str(linha["tipo_evento"]),
            payload=json.loads(linha["payload_json"]),
        )
        for linha in linhas
    ]
