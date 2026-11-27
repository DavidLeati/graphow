"""Compatibilidade de Goals conduzidos pelas fases 1 a 3 (ontologia 1.7.0)."""

from __future__ import annotations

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
from graphow.orquestrador.leitura_do_goal import ler_estado
from graphow.projection.graph_view import GrafoView
from graphow.storage.localizador_banco import AmbienteEmMemoria, LocalizadorBancoEventos
from graphow.storage.sqlite_store import SQLiteEventStore
from graphow.web.server import EnderecoServidor, GraphowWebServer

DADOS_DIR: Path = Path(__file__).resolve().parent / "dados"
ARQUIVO_EVENTOS: Path = DADOS_DIR / "goals_conduzidos_1_7_0.jsonl.gz"
GOALS: tuple[str, ...] = ("goal-soma", "goal-portao", "goal-calc")


def _ler_registros() -> list[dict[str, Any]]:
    """Lê todos os registros JSON do recorte comprimido."""
    with gzip.open(ARQUIVO_EVENTOS, "rt", encoding="utf-8") as arquivo:
        return [json.loads(linha) for linha in arquivo if linha.strip()]


def _evento_de(registro: dict[str, Any]) -> EventoLog:
    """Converte um registro JSON em EventoLog imutável."""
    return EventoLog(
        id=str(registro["id"]),
        seq=int(registro["seq"]),
        timestamp_utc=str(registro["timestamp_utc"]),
        autor=str(registro["autor"]),
        papel=PapelAutor(str(registro["papel"])),
        origem=OrigemEvento(str(registro["origem"])),
        tipo_evento=TipoEvento(str(registro["tipo_evento"])),
        payload=dict(registro["payload"]),
        ramo_id=str(registro.get("ramo_id", "main")),
        parent_evento_id=registro.get("parent_evento_id"),
        trace_id=registro.get("trace_id"),
        versao_ontologia=str(registro["versao_ontologia"]),
    )


def _carregar_banco(tmp_path: Path) -> tuple[Path, Path, int]:
    """Cria um banco SQLite temporário populado com os eventos do recorte."""
    dados = tmp_path / "dados"
    dados.mkdir(parents=True, exist_ok=True)
    banco = dados / "graphow.db"
    eventos = [_evento_de(r) for r in _ler_registros()]
    with SQLiteEventStore(banco) as store:
        store.append_eventos(eventos)
    return banco, dados, len(eventos)


def _contar_eventos_sql(banco: Path) -> int:
    """Conta linhas da tabela eventos em modo somente leitura."""
    con = sqlite3.connect(f"{banco.resolve().as_uri()}?mode=ro", uri=True)
    try:
        linha = con.execute("SELECT COUNT(*) FROM eventos").fetchone()
        return int(linha[0]) if linha is not None else 0
    finally:
        con.close()


def _rodar_cli(banco: Path, dados: Path, argumentos: list[str]) -> tuple[int, str]:
    """Executa a CLI com banco apontado e devolve (código, saída sem a linha `Banco:`)."""
    console = EscritorConsoleEmMemoria()
    ambiente = AmbienteEmMemoria({"LOCALAPPDATA": str(dados)}, dados)
    args = construir_parser().parse_args(["--db", str(banco), *argumentos])
    codigo = ExecutorLinhaDeComando(console, LocalizadorBancoEventos(ambiente)).executar(args)
    linhas = console.linhas[1:] if console.linhas and console.linhas[0].startswith("Banco: ") else console.linhas
    return codigo, "\n".join(linhas) + "\n"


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


def _get_json(url: str) -> tuple[int, dict[str, Any]]:
    """Faz GET HTTP e devolve status e JSON decodificado."""
    with urllib.request.urlopen(url, timeout=5.0) as resp:
        return int(resp.status), json.loads(resp.read().decode("utf-8"))


def _confere_formas_e_arestas(view: GrafoView) -> None:
    """Confere todos os nós e arestas prometidos pelo cartão T4c.2."""
    nos = view.listar_todos_os_nos()
    arestas = list(view.estado.arestas.values())
    assert any(n.tipo == TipoNo.SESSAO and n.proveniencia.papel == PapelAutor.ORQUESTRADOR.value for n in nos)
    assert any(n.tipo == TipoNo.SETOR and n.proveniencia.papel == PapelAutor.ORQUESTRADOR.value for n in nos)
    assert any(n.tipo == TipoNo.NOTE and n.obter_propriedade("acao") == "tentativa_que_falhou" for n in nos)
    assert any(n.tipo == TipoNo.QUESTION and n.obter_propriedade("status") == "respondida" for n in nos)
    assert any(n.tipo == TipoNo.ACHADO and n.obter_propriedade("estado") == "resolvido" for n in nos)
    assert any(n.tipo == TipoNo.EVIDENCE and n.obter_propriedade("acao") == "revisao_de_risco" for n in nos)
    assert any(
        n.tipo == TipoNo.CONSTRAINT
        and n.obter_propriedade("tipo") == "fronteira"
        and n.proveniencia.papel == PapelAutor.HUMANO.value
        for n in nos
    )
    tipos_aresta = {a.tipo for a in arestas}
    esperadas = {
        TipoAresta.CONTEM, TipoAresta.PRODUZ, TipoAresta.DECOMPOE, TipoAresta.DEPENDE_DE,
        TipoAresta.ESCOPA, TipoAresta.ORIENTA, TipoAresta.DERIVA_DE, TipoAresta.FERE, TipoAresta.BLOQUEIA,
    }
    assert esperadas.issubset(tipos_aresta), esperadas - tipos_aresta


def test_replay_dos_goals_conduzidos_e_contagens_da_forma_nominal(tmp_path: Path) -> None:
    """T4c.1 e T4c.2: replay abre sem erro, traz os 3 Goals e as formas prometidas sem gravar evento."""
    banco, _, total = _carregar_banco(tmp_path)
    store, kernel = abrir_kernel_sqlite(banco)
    try:
        view = kernel.obter_view("main")
        _confere_formas_e_arestas(view)
        soma = ler_estado(view, "goal-soma")
        portao = ler_estado(view, "goal-portao")
        calc = ler_estado(view, "goal-calc")
        assert soma is not None and soma.fechado and soma.configuracao is not None and soma.configuracao.modo == "autonomo"
        assert portao is not None and not portao.fechado and portao.configuracao is not None and not portao.plano_aprovado
        assert calc is not None and not calc.fechado and calc.configuracao is not None
        assert [f.status for f in calc.fatias] == ["concluido", "pendente"]
    finally:
        store.fechar()
    assert _contar_eventos_sql(banco) == total


@pytest.mark.parametrize("id_goal", GOALS)
def test_status_e_rastro_iguais_aos_gravados_sem_git_nominal(tmp_path: Path, id_goal: str) -> None:
    """T4c.1: `--status` e `--rastro` batem com as referencias gravadas e nao escrevem no banco."""
    banco, dados, total = _carregar_banco(tmp_path)

    codigo_st, saida_st = _rodar_cli(banco, dados, ["orquestrar", "--goal", id_goal, "--status"])
    codigo_ra, saida_ra = _rodar_cli(banco, dados, ["orquestrar", "--goal", id_goal, "--rastro"])

    assert codigo_st == 0 and codigo_ra == 0
    assert saida_st == (DADOS_DIR / f"status_{id_goal}.txt").read_text(encoding="utf-8")
    assert saida_ra == (DADOS_DIR / f"rastro_{id_goal}.txt").read_text(encoding="utf-8")
    if id_goal == "goal-soma":
        assert "[nao conferida: sem repositorio git a mao nesta leitura]" in saida_ra
    assert _contar_eventos_sql(banco) == total


def test_api_canvas_e_api_rastro_respondem_sobre_goals_conduzidos_nominal(tmp_path: Path) -> None:
    """T4c.1 e T4k2.3: `/api/canvas?legado=1` traz os Goals de antes e `/api/rastro` os rastreia, sem acrescentar evento."""
    banco, _, total = _carregar_banco(tmp_path)
    store, kernel = abrir_kernel_sqlite(banco)
    try:
        with _servidor(kernel) as base:
            st_canvas, corpo_canvas = _get_json(f"{base}/api/canvas?legado=1")
            assert st_canvas == 200 and corpo_canvas["total_nos"] == len(corpo_canvas["nos"]) >= 20
            assert set(GOALS) <= {no["id"] for no in corpo_canvas["nos"]}
            for id_goal in GOALS:
                st_rastro, corpo_rastro = _get_json(f"{base}/api/rastro?goal={id_goal}")
                assert st_rastro == 200 and corpo_rastro["sucesso"] is True
                assert corpo_rastro["goal"] == id_goal and len(corpo_rastro["criterios"]) == 2
    finally:
        store.fechar()
    assert _contar_eventos_sql(banco) == total


def test_dados_versionados_nao_vazam_caminhos_de_usuario_edge_case() -> None:
    """T4c.4: nenhum arquivo de dados em `tests/compat/dados` contem `Users`."""
    with gzip.open(ARQUIVO_EVENTOS, "rt", encoding="utf-8") as arquivo:
        texto_gz = arquivo.read()
    assert "Users" not in texto_gz
    for id_goal in GOALS:
        for prefixo in ("status", "rastro"):
            conteudo = (DADOS_DIR / f"{prefixo}_{id_goal}.txt").read_text(encoding="utf-8")
            assert "Users" not in conteudo, f"{prefixo}_{id_goal}.txt"
