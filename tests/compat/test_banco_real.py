"""Compatibilidade de replay e leitura sobre o recorte anonimizado do banco real (T4b)."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
import gzip
import json
from pathlib import Path
import socket
import sqlite3
import time
from typing import Any
import urllib.request

import pytest

from graphow.api.cli_execucao import ExecutorLinhaDeComando
from graphow.api.cli_parser import construir_parser
from graphow.api.console import EscritorConsoleEmMemoria
from graphow.core.events import EventoLog, TipoEvento
from graphow.core.types import OrigemEvento, PapelAutor, TipoAresta, TipoNo
from graphow.kernel.composicao import abrir_kernel_sqlite
from graphow.kernel.write_kernel import WriteKernel
from graphow.mcp.ferramentas_leitura import FerramentasLeitura
from graphow.mcp.identidade_sessao import IdentidadeSessaoMCP
from graphow.mcp.submissao import ContextoFerramentaMCP
from graphow.storage.localizador_banco import AmbienteEmMemoria, LocalizadorBancoEventos
from graphow.storage.sqlite_store import SQLiteEventStore
from graphow.web.server import EnderecoServidor, GraphowWebServer

DADOS_DIR: Path = Path(__file__).resolve().parent / "dados"
ARQUIVO_RECORTE: Path = DADOS_DIR / "recorte_do_banco.jsonl.gz"
ARQUIVO_MANIFESTO: Path = DADOS_DIR / "manifesto.json"


def _ler_manifesto() -> dict[str, Any]:
    """Carrega o manifesto de contagens do recorte anonimizado."""
    return json.loads(ARQUIVO_MANIFESTO.read_text(encoding="utf-8"))


def _ler_registros() -> list[dict[str, Any]]:
    """Le todos os eventos JSONL do recorte comprimido."""
    with gzip.open(ARQUIVO_RECORTE, "rt", encoding="utf-8") as arquivo:
        return [json.loads(linha) for linha in arquivo if linha.strip()]


def _evento_de(registro: dict[str, Any]) -> EventoLog:
    """Converte um registro do recorte em EventoLog imutavel."""
    return EventoLog(
        id=str(registro["id"]),
        seq=int(registro["seq"]),
        timestamp_utc=str(registro["timestamp_utc"]),
        autor=str(registro["autor"]),
        papel=PapelAutor(str(registro["papel"])),
        origem=OrigemEvento(str(registro["origem"])),
        tipo_evento=TipoEvento(str(registro["tipo_evento"])),
        payload=dict(registro["payload"]),
        ramo_id="main",
        versao_ontologia=str(registro["versao_ontologia"]),
    )


def _contar_eventos_sql(banco: Path) -> int:
    """Conta linhas da tabela eventos em modo somente leitura."""
    con = sqlite3.connect(f"{banco.resolve().as_uri()}?mode=ro", uri=True)
    try:
        linha = con.execute("SELECT COUNT(*) FROM eventos").fetchone()
        return int(linha[0]) if linha is not None else 0
    finally:
        con.close()


def _rodar_cli(banco: Path, dados: Path, argumentos: list[str]) -> tuple[int, str]:
    """Executa a CLI sobre o banco dado e devolve (codigo, saida)."""
    console = EscritorConsoleEmMemoria()
    ambiente = AmbienteEmMemoria({"LOCALAPPDATA": str(dados)}, dados)
    args = construir_parser().parse_args(["--db", str(banco), *argumentos])
    codigo = ExecutorLinhaDeComando(console, LocalizadorBancoEventos(ambiente)).executar(args)
    return codigo, "\n".join(console.linhas) + "\n"


def _porta_livre() -> int:
    """Reserva temporariamente uma porta TCP livre no localhost."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@contextmanager
def _servidor(kernel: WriteKernel) -> Iterator[str]:
    """Sobe o servidor HTTP do canvas sobre o kernel dado."""
    porta = _porta_livre()
    servidor = GraphowWebServer(kernel, EnderecoServidor(porta=porta))
    servidor.iniciar(bloqueante=False)
    time.sleep(0.05)
    try:
        yield f"http://127.0.0.1:{porta}"
    finally:
        servidor.parar()


@pytest.fixture(scope="module")
def banco_real_carregado(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Path, int]:
    """Popula um banco SQLite temporario uma vez por modulo com o recorte inteiro."""
    dados = tmp_path_factory.mktemp("banco_real") / "dados"
    dados.mkdir(parents=True, exist_ok=True)
    banco = dados / "graphow.db"
    eventos = [_evento_de(r) for r in _ler_registros()]
    with SQLiteEventStore(banco) as store:
        store.append_eventos(eventos)
    return banco, dados, len(eventos)


def test_replay_completo_e_contagens_batem_com_manifesto_nominal(
    banco_real_carregado: tuple[Path, Path, int],
) -> None:
    """Replay completo nao levanta, bate com o manifesto e nao grava evento ao abrir."""
    banco, _, total = banco_real_carregado
    manifesto = _ler_manifesto()
    assert _contar_eventos_sql(banco) == total

    store, kernel = abrir_kernel_sqlite(banco)
    try:
        view = kernel.obter_view("main")
        nos = view.listar_todos_os_nos()
        estado = view.estado

        assert len(nos) == manifesto["total_nos"]
        assert len(estado.arestas) == manifesto["total_arestas"]
        assert dict(sorted(Counter(n.tipo.value for n in nos).items())) == manifesto["nos_por_tipo"]
        assert dict(sorted(Counter(a.tipo.value for a in estado.arestas.values()).items())) == manifesto[
            "arestas_por_tipo"
        ]
        assert dict(sorted(Counter(str(n.proveniencia.papel) for n in nos).items())) == manifesto["nos_por_papel"]

        for esperado in manifesto["goals"]:
            no_goal = view.obter_no(esperado["id"])
            assert no_goal is not None and no_goal.tipo == TipoNo.GOAL
            assert no_goal.propriedades.get("status") == esperado["status"]
            resumo = view.obter_resumo(esperado["id"])
            tarefas = dict(sorted(resumo.tarefas_por_status.items())) if resumo else {}
            assert tarefas == esperado["tarefas_por_status"]
    finally:
        store.fechar()

    assert _contar_eventos_sql(banco) == total


def test_todos_os_termos_da_ontologia_do_recorte_sao_lidos_nominal(
    banco_real_carregado: tuple[Path, Path, int],
) -> None:
    """Todo TipoNo, TipoAresta, PapelAutor, OrigemEvento e versao do recorte e lido."""
    banco, _, total = banco_real_carregado
    manifesto = _ler_manifesto()

    store, kernel = abrir_kernel_sqlite(banco)
    try:
        view = kernel.obter_view("main")
        nos = view.listar_todos_os_nos()
        arestas = list(view.estado.arestas.values())
        eventos = store.ler_eventos("main")

        assert {n.tipo for n in nos} == {TipoNo(t) for t in manifesto["tipos_no_presentes"]}
        assert {a.tipo for a in arestas} == {TipoAresta(t) for t in manifesto["tipos_aresta_presentes"]}
        assert {e.papel for e in eventos} == {PapelAutor(p) for p in manifesto["papeis_autor_presentes"]}
        assert {e.origem for e in eventos} == {OrigemEvento(o) for o in manifesto["origens_evento_presentes"]}
        assert {e.versao_ontologia for e in eventos} == set(manifesto["versoes_ontologia_presentes"])
    finally:
        store.fechar()

    assert _contar_eventos_sql(banco) == total


def test_leituras_cli_vista_e_canvas_rodam_sem_acrescentar_evento_nominal(
    banco_real_carregado: tuple[Path, Path, int],
) -> None:
    """`print`, `/api/canvas`, `ler_vista` e `orquestrar --status` rodam sem escrever eventos."""
    banco, dados, total = banco_real_carregado
    manifesto = _ler_manifesto()
    goals_ids = [g["id"] for g in manifesto["goals"]]
    assert goals_ids

    rc_print, saida_print = _rodar_cli(banco, dados, ["print"])
    assert rc_print == 0 and saida_print.strip()

    for id_goal in goals_ids:
        rc_status, _ = _rodar_cli(banco, dados, ["orquestrar", "--goal", id_goal, "--status"])
        assert rc_status == 0

    store, kernel = abrir_kernel_sqlite(banco)
    try:
        identidade = IdentidadeSessaoMCP.criar("compat", "humano")
        ferramentas = FerramentasLeitura(ContextoFerramentaMCP(kernel=kernel, identidade=identidade))
        for id_goal in goals_ids:
            resposta = ferramentas.ler_vista({"id_alvo": id_goal})
            assert resposta.get("sucesso") is True and resposta.get("conteudo")

        with _servidor(kernel) as base:
            with urllib.request.urlopen(f"{base}/api/canvas", timeout=5.0) as resp:
                assert resp.status == 200
                canvas = json.loads(resp.read().decode("utf-8"))
                assert canvas["total_nos"] > 0
    finally:
        store.fechar()

    assert _contar_eventos_sql(banco) == total


def _evento_respostas_de_desvio(ultimo: EventoLog, id_goal: str) -> EventoLog:
    """Cria evento no_atualizado gravando `respostas_de_desvio` no Goal do recorte."""
    entrada = {"seq": ultimo.seq, "respondido_por": "pessoa-1", "papel": "humano", "raiz": None, "resposta": "seguir"}
    return EventoLog(
        id="evt-t4e2-desvio",
        seq=ultimo.seq + 1,
        timestamp_utc=ultimo.timestamp_utc,
        autor="pessoa-1",
        papel=PapelAutor.HUMANO,
        origem=OrigemEvento.HUMANO,
        tipo_evento=TipoEvento.NO_ATUALIZADO,
        payload={"id": id_goal, "propriedades": {"respostas_de_desvio": [entrada]}},
        ramo_id="main",
        versao_ontologia=ultimo.versao_ontologia,
    )


def _conferir_vista_e_canvas_sem_escopo(kernel: WriteKernel, id_goal: str, *, exige_desvio: bool) -> None:
    """Confere `ler_vista` sem secao de escopo e `/api/canvas` com as listas em `propriedades`."""
    for papel in ("humano", "planejador"):
        identidade = IdentidadeSessaoMCP(autor="compat", papel=PapelAutor(papel))
        vista = FerramentasLeitura(ContextoFerramentaMCP(kernel=kernel, identidade=identidade)).ler_vista({"id_alvo": id_goal})
        assert vista.get("sucesso") is True
        conteudo = str(vista.get("conteudo") or "")
        assert "Escopo Do Goal" not in conteudo and "Plano Do Goal" not in conteudo
    with _servidor(kernel) as base:
        with urllib.request.urlopen(f"{base}/api/canvas?legado=1", timeout=5.0) as resp:
            assert resp.status == 200
            nos = {no["id"]: no for no in json.loads(resp.read().decode("utf-8"))["nos"]}
    props = nos[id_goal]["propriedades"]
    assert isinstance(props.get("planos"), list) and len(props["planos"]) >= 1
    assert (not exige_desvio) or (isinstance(props.get("respostas_de_desvio"), list) and len(props["respostas_de_desvio"]) == 1)


def test_goal_com_planos_e_respostas_de_desvio_abre_como_propriedade_sem_secao_de_escopo_nominal(
    banco_real_carregado: tuple[Path, Path, int], tmp_path: Path,
) -> None:
    """T4e2.2: Goals do recorte com `planos` e `respostas_de_desvio` materializam sem escopo e mostram as listas no canvas."""
    banco, _, total = banco_real_carregado
    store, kernel = abrir_kernel_sqlite(banco)
    try:
        _conferir_vista_e_canvas_sem_escopo(kernel, "goal-028a18", exige_desvio=False)
    finally:
        store.fechar()
    assert _contar_eventos_sql(banco) == total

    eventos = [_evento_de(r) for r in _ler_registros()]
    eventos.append(_evento_respostas_de_desvio(eventos[-1], "goal-028a18"))
    banco_desvio = tmp_path / "com_desvio.db"
    with SQLiteEventStore(banco_desvio) as loja:
        loja.append_eventos(eventos)
    store_d, kernel_d = abrir_kernel_sqlite(banco_desvio)
    try:
        _conferir_vista_e_canvas_sem_escopo(kernel_d, "goal-028a18", exige_desvio=True)
    finally:
        store_d.fechar()
    assert _contar_eventos_sql(banco_desvio) == len(eventos)


def test_projeto_e_goal_materializam_sem_secao_de_propostas_nominal(
    banco_real_carregado: tuple[Path, Path, int],
) -> None:
    """T4e5.2: Projeto e Goal do recorte materializam sem a secao de propostas."""
    banco, _, total = banco_real_carregado
    id_goal = str(_ler_manifesto()["goals"][0]["id"])
    store, kernel = abrir_kernel_sqlite(banco)
    try:
        id_projeto = next(no.id for no in kernel.obter_view("main").listar_todos_os_nos() if no.tipo == TipoNo.PROJETO)
        for papel, id_alvo in ((p, alvo) for p in ("humano", "planejador") for alvo in (id_projeto, id_goal)):
            ferramentas = FerramentasLeitura(ContextoFerramentaMCP(kernel=kernel, identidade=IdentidadeSessaoMCP(autor="compat", papel=PapelAutor(papel))))
            vista = ferramentas.ler_vista({"id_alvo": id_alvo})
            assert vista.get("sucesso") is True and str(vista.get("conteudo") or "").strip()
            assert "Propostas Fora Do Goal" not in str(vista.get("conteudo"))
    finally:
        store.fechar()
    assert _contar_eventos_sql(banco) == total


def test_recorte_versionado_nao_vaza_dados_pessoais_ou_caminhos_edge_case() -> None:
    """Nenhum arquivo gerado em `tests/compat/dados` contem dados pessoais ou caminhos de usuario."""
    with gzip.open(ARQUIVO_RECORTE, "rt", encoding="utf-8") as arquivo:
        conteudo = arquivo.read() + "\n" + ARQUIVO_MANIFESTO.read_text(encoding="utf-8")
    conteudo_lower = conteudo.lower()
    for termo in ("david", "leati", "@", "users", "appdata"):
        assert termo not in conteudo_lower, termo
