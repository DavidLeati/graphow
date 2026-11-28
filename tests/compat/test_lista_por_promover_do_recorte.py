"""A lista do que espera promocao sobre o recorte: a da tela, e abrir nao grava evento (T5j.3)."""

from pathlib import Path

from graphow.context.lista_por_promover import listar_por_promover
from graphow.kernel.composicao import abrir_kernel_sqlite
from graphow.web.memoria_do_projeto import montar_pendencias
from tests.compat.test_alcance_do_recorte import _carregar
from tests.compat.test_banco_real import _contar_eventos_sql


def test_a_lista_do_recorte_tem_os_ids_da_tela_e_nao_grava_evento_nominal(tmp_path: Path) -> None:
    """T5j.3: os ids da lista por Projeto sao os de `montar_pendencias`, e a contagem de eventos nao muda."""
    banco, total = _carregar(tmp_path)
    store, kernel = abrir_kernel_sqlite(banco)
    try:
        view = kernel.obter_view()
        da_lista = {item.id for grupo in listar_por_promover(view, "") for item in grupo.itens}
        da_tela = set(montar_pendencias("", view).aprendizados_por_promover)
    finally:
        store.fechar()

    assert da_lista == da_tela
    assert da_lista
    assert _contar_eventos_sql(banco) == total
