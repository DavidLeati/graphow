"""T4j1.2 sobre o recorte do banco real (T4b): a governança global em arbitragem converte todo Projeto para `autonomo`."""

from __future__ import annotations

from pathlib import Path

import pytest

from graphow.core.modo_do_projeto import MODO_AUTONOMO, ModoEscolhido, converter_governanca, escolher_modo
from graphow.core.types import TipoNo
from graphow.kernel.composicao import abrir_kernel_sqlite
from graphow.projection.graph_view import GrafoView
from graphow.storage.sqlite_store import SQLiteEventStore

from tests.compat.test_banco_real import _contar_eventos_sql, _evento_de, _ler_registros

DE_GLOBAL: str = "convertido de governanca-global: arbitragem_maxima"


@pytest.fixture(scope="module")
def banco_do_recorte(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """O recorte inteiro num banco SQLite descartável."""
    banco = tmp_path_factory.mktemp("modo_do_banco_real") / "graphow.db"
    with SQLiteEventStore(banco) as store:
        store.append_eventos([_evento_de(registro) for registro in _ler_registros()])
    return banco


def _abrir(banco: Path) -> tuple[SQLiteEventStore, GrafoView]:
    """O banco aberto como o código abre (replay), e a vista dele."""
    store, kernel = abrir_kernel_sqlite(banco)
    return store, kernel.obter_view()


def test_global_em_arbitragem_do_recorte_converte_todo_projeto_para_autonomo_nominal(banco_do_recorte: Path) -> None:
    """T4j1.2: o nó Governanca do recorte (preset de arbitragem) e cada Projeto dão `autonomo` e a origem do global."""
    antes = _contar_eventos_sql(banco_do_recorte)
    store, view = _abrir(banco_do_recorte)
    try:
        globais = view.listar_nos_por_tipo(TipoNo.GOVERNANCA)
        projetos = view.listar_nos_por_tipo(TipoNo.PROJETO)
        assert len(globais) == 1 and projetos
        no_global = globais[0].propriedades
        convertidos = {no.id: converter_governanca(no_global, no.propriedades, id_projeto=no.id) for no in projetos}
        escolhidos = {no.id: escolher_modo(None, no.propriedades, no_global, id_projeto=no.id) for no in projetos}
    finally:
        store.fechar()

    assert no_global["preset"] == "arbitragem_maxima"
    assert set(convertidos.values()) == {ModoEscolhido(MODO_AUTONOMO, DE_GLOBAL)}
    assert escolhidos == convertidos
    assert _contar_eventos_sql(banco_do_recorte) == antes


def test_o_recorte_nao_tem_projeto_com_governanca_propria_nem_modo_nominal(banco_do_recorte: Path) -> None:
    """O que o cartão afirma do banco real, conferido no recorte: nenhum Projeto traz `governanca` nem `modo`."""
    store, view = _abrir(banco_do_recorte)
    try:
        projetos = view.listar_nos_por_tipo(TipoNo.PROJETO)
        com_governanca = [no.id for no in projetos if "governanca" in no.propriedades or "modo" in no.propriedades]
    finally:
        store.fechar()

    assert com_governanca == []
