"""T4j2.3 sobre o recorte do banco real (T4b): a aba de configurações abre e mostra todos os Projetos com o modo da conversão.

O cartão fala em 39 Projetos, a contagem antiga da fotografia; o manifesto do recorte traz 44, e o teste confere contra ele.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from graphow.core.modo_do_projeto import MODO_AUTONOMO
from graphow.core.types import TipoNo
from graphow.kernel.composicao import abrir_kernel_sqlite
from graphow.storage.sqlite_store import SQLiteEventStore
from graphow.web.rest_modo_controller import ModoWebController

from tests.compat.test_banco_real import _contar_eventos_sql, _evento_de, _ler_manifesto, _ler_registros

DE_GLOBAL: str = "convertido de governanca-global: arbitragem_maxima"


@pytest.fixture(scope="module")
def banco_do_recorte(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """O recorte inteiro num banco SQLite descartável."""
    banco = tmp_path_factory.mktemp("aba_de_modo_do_recorte") / "graphow.db"
    with SQLiteEventStore(banco) as store:
        store.append_eventos([_evento_de(registro) for registro in _ler_registros()])
    return banco


def test_a_aba_mostra_os_projetos_do_recorte_com_o_modo_convertido_nominal(banco_do_recorte: Path) -> None:
    """T4j2.3: um item por Projeto do manifesto (44), todos `autonomo` pela governança global em arbitragem; abrir não grava evento."""
    antes = _contar_eventos_sql(banco_do_recorte)
    store, kernel = abrir_kernel_sqlite(banco_do_recorte)
    try:
        resposta = ModoWebController(kernel).obter()
        projetos_do_grafo = {no.id for no in kernel.obter_view().listar_nos_por_tipo(TipoNo.PROJETO)}
    finally:
        store.fechar()

    itens = resposta.corpo["projetos"]
    assert len(itens) == len(projetos_do_grafo) == _ler_manifesto()["nos_por_tipo"]["Projeto"] == 44
    assert {item["id_projeto"] for item in itens} == projetos_do_grafo
    assert {(item["modo"], item["origem"], item["declarado"]) for item in itens} == {(MODO_AUTONOMO, DE_GLOBAL, False)}
    assert _contar_eventos_sql(banco_do_recorte) == antes


def test_a_aba_lista_so_goals_abertos_e_le_o_modo_dos_conduzidos_nominal(banco_do_recorte: Path) -> None:
    """T4j2.3: cada Goal listado está sob um Projeto da lista e não está concluído; o modo vem do que o laço gravou."""
    store, kernel = abrir_kernel_sqlite(banco_do_recorte)
    try:
        resposta = ModoWebController(kernel).obter()
        estado = kernel.obter_estado()
    finally:
        store.fechar()

    goals = [goal for item in resposta.corpo["projetos"] for goal in item["goals"]]
    assert all(estado.nos[goal["id"]].tipo == TipoNo.GOAL for goal in goals)
    assert all(estado.nos[goal["id"]].propriedades.get("status") != "concluido" for goal in goals)
    assert all(goal["modo"] in (None, "supervisionado", "autonomo") for goal in goals)
