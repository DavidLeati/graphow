"""Apoio dos testes do hook: o comando `graphow harness` rodado de ponta a ponta, num banco descartável.

O banco fica em `<dados>/graphow/graphow.db`, na pasta de dados que o teste dá. Nada aqui toca o banco real: o
localizador é o de testes (`AmbienteEmMemoria`), com `LOCALAPPDATA` apontado para a pasta do teste.
"""

import io
import json
from pathlib import Path
import sqlite3
from typing import Any

import pytest

from graphow.api.cli_execucao import ExecutorLinhaDeComando
from graphow.api.cli_parser import construir_parser
from graphow.api.console import EscritorConsoleEmMemoria
from graphow.kernel.composicao import abrir_kernel_sqlite
from graphow.kernel.patch_models import ItemPatch
from graphow.kernel.write_kernel import ResultadoSubmissao
from graphow.projection.graph_view import GrafoView
from graphow.storage.localizador_banco import AmbienteEmMemoria, LocalizadorBancoEventos
from tests.kernel.lotes_sob_o_projeto import submeter

COLUNAS_DA_TELEMETRIA: str = "id_goal, papel, session_id, repositorio, modelo, inicio, fim, tokens_json, turnos, estado"


def banco_de(dados: Path) -> Path:
    """O arquivo do banco que o comando abre com esta pasta de dados."""
    return dados / "graphow" / "graphow.db"


def executar_hook(fase: str, dados: Path, payload: dict[str, Any]) -> tuple[int, str]:
    """Roda `graphow harness --fase <fase> --entrada-hook` com o JSON do hook na entrada padrão."""
    console = EscritorConsoleEmMemoria()
    ambiente = AmbienteEmMemoria({"LOCALAPPDATA": str(dados)}, dados)
    executor = ExecutorLinhaDeComando(console, LocalizadorBancoEventos(ambiente))
    argumentos = construir_parser().parse_args(["harness", "--fase", fase, "--entrada-hook"])
    with pytest.MonkeyPatch.context() as ambiente_de_teste:
        ambiente_de_teste.setattr("sys.stdin", io.StringIO(json.dumps(payload)))
        codigo = executor.executar(argumentos)
    return codigo, "\n".join(console.linhas)


def contar_eventos(dados: Path) -> int:
    """Quantos eventos o log do banco tem; zero se o banco ainda não nasceu."""
    if not banco_de(dados).is_file():
        return 0
    conexao = sqlite3.connect(banco_de(dados))
    try:
        return int(conexao.execute("SELECT COUNT(*) FROM eventos").fetchone()[0])
    finally:
        conexao.close()


def linhas_da_telemetria(dados: Path) -> list[dict[str, Any]]:
    """As linhas da tabela de telemetria, cada uma como dicionário; falha se a tabela não existe."""
    conexao = sqlite3.connect(banco_de(dados))
    try:
        cursor = conexao.execute(f"SELECT {COLUNAS_DA_TELEMETRIA} FROM telemetria_de_sessoes ORDER BY id")
        nomes = [coluna[0] for coluna in cursor.description]
        return [dict(zip(nomes, linha)) for linha in cursor.fetchall()]
    finally:
        conexao.close()


def ler_grafo(dados: Path) -> GrafoView:
    """A projeção do banco, aberta e fechada; abrir não grava evento."""
    store, kernel = abrir_kernel_sqlite(banco_de(dados))
    try:
        return kernel.obter_view()
    finally:
        store.fechar()


def gravar_como_humano(dados: Path, operacoes: tuple[ItemPatch, ...]) -> ResultadoSubmissao:
    """Grava o lote no banco da pasta de dados, como o humano; cria o banco se falta."""
    banco_de(dados).parent.mkdir(parents=True, exist_ok=True)
    store, kernel = abrir_kernel_sqlite(banco_de(dados))
    try:
        recibo = submeter(kernel, operacoes)
    finally:
        store.fechar()
    assert recibo.sucesso, recibo.mensagem
    return recibo
