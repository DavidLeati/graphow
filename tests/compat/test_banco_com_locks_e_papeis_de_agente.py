"""T4i1.3: o banco com linhas em `locks_de_tarefa` e com os eventos dos quatro papéis de agente abre e aceita escrita.

O kernel já não tem posse de Task nem lock, e o RoleGate recusa o planejador, o
executor, o revisor e o árbitro. O banco do dono guarda 20 linhas na tabela e os
eventos que esses papéis escreveram: tudo isso segue lido, e a tabela não muda.
"""

from collections import Counter
from pathlib import Path
import sqlite3

from graphow.core.types import PapelAutor
from graphow.kernel.composicao import abrir_kernel_sqlite
from graphow.storage.sqlite_store import SQLiteEventStore
from tests.apoio_do_livro import lote_do_projeto, submeter
from tests.compat.test_banco_real import _contar_eventos_sql, _evento_de, _ler_manifesto, _ler_registros

PAPEIS_QUE_SAIRAM: tuple[str, ...] = ("planejador", "executor", "revisor", "arbitro")
LOCKS_DO_BANCO_REAL: int = 20


def _banco_com_locks(pasta: Path) -> tuple[Path, int]:
    """O recorte inteiro num banco, com as 20 linhas de lock que o banco real tem; devolve quantos eventos ele guarda."""
    banco = pasta / "graphow.db"
    eventos = [_evento_de(registro) for registro in _ler_registros()]
    with SQLiteEventStore(banco) as store:
        store.append_eventos(eventos)
    conexao = sqlite3.connect(banco)
    try:
        conexao.executemany(
            "INSERT INTO locks_de_tarefa (id_task, autor) VALUES (?, ?);",
            [(f"task-travada-{numero}", "executor-sonnet#abc123") for numero in range(LOCKS_DO_BANCO_REAL)],
        )
        conexao.commit()
    finally:
        conexao.close()
    return banco, len(eventos)


def _linhas_de_lock(banco: Path) -> int:
    """Quantas linhas a tabela de locks guarda."""
    conexao = sqlite3.connect(banco)
    try:
        return int(conexao.execute("SELECT COUNT(*) FROM locks_de_tarefa;").fetchone()[0])
    finally:
        conexao.close()


def test_banco_com_locks_le_os_quatro_papeis_e_aceita_escrita_nominal(tmp_path: Path) -> None:
    """Abrir não grava evento, o replay lê os eventos dos quatro papéis, o humano escreve e a tabela de locks fica como está."""
    banco, total = _banco_com_locks(tmp_path)
    por_papel = _ler_manifesto()["eventos_por_papel_recorte"]

    store, kernel = abrir_kernel_sqlite(banco)
    try:
        assert _contar_eventos_sql(banco) == total
        eventos = Counter(evento.papel.value for evento in kernel.repositorio.ler_eventos("main"))
        assert {papel: eventos[papel] for papel in PAPEIS_QUE_SAIRAM} == {papel: por_papel[papel] for papel in PAPEIS_QUE_SAIRAM}
        nos = Counter(no.proveniencia.papel for no in kernel.obter_view().listar_todos_os_nos())
        assert all(nos[papel] > 0 for papel in PAPEIS_QUE_SAIRAM)

        recibo = submeter(kernel, lote_do_projeto("proj-depois-dos-locks"))

        assert recibo.sucesso, recibo.mensagem
    finally:
        store.fechar()
    assert _contar_eventos_sql(banco) == total + 1
    assert _linhas_de_lock(banco) == LOCKS_DO_BANCO_REAL


def test_banco_com_locks_recusa_o_papel_de_agente_e_nao_grava_nada_edge_case(tmp_path: Path) -> None:
    """Os quatro papéis que escreveram no banco do dono já não escrevem: o lote é recusado e o log fica como estava."""
    banco, total = _banco_com_locks(tmp_path)

    store, kernel = abrir_kernel_sqlite(banco)
    try:
        recibos = [
            submeter(kernel, lote_do_projeto("proj-de-agente"), PapelAutor(papel), autor=f"{papel}-1")
            for papel in PAPEIS_QUE_SAIRAM
        ]
    finally:
        store.fechar()

    assert [recibo.sucesso for recibo in recibos] == [False] * len(PAPEIS_QUE_SAIRAM)
    assert all(recibo.modo_de_falha == "violacao_permissao_papel" for recibo in recibos)
    assert _contar_eventos_sql(banco) == total
    assert _linhas_de_lock(banco) == LOCKS_DO_BANCO_REAL
