"""T4k2.1 sobre o recorte da T4b: o canvas sem parametro deixa o legado fora e conta o que ficou; com `legado=1` traz tudo."""

from collections import Counter
from pathlib import Path

from graphow.core.ontologia import TIPOS_LEGADOS
from graphow.core.types import TipoAresta, TipoNo
from graphow.kernel.composicao import abrir_kernel_sqlite
from graphow.projection.graph_view import GrafoView
from graphow.web.rest_canvas_controller import CanvasWebController
from tests.compat.test_alcance_do_recorte import _carregar
from tests.compat.test_banco_real import _contar_eventos_sql, _ler_manifesto

TIPOS_QUE_A_TELA_NAO_DESENHA: frozenset[str] = frozenset({TipoNo.RUN.value, TipoNo.SETOR.value, TipoNo.NOTE.value, TipoNo.CONSTRAINT.value})


def _descendentes_dos_setores(view: GrafoView) -> set[str]:
    """Os ids que pendem de um Setor por `contem` ou `produz`, achados aqui por busca em largura (e nao pelo mapeador da web)."""
    achados = {no.id for no in view.listar_nos_por_tipo(TipoNo.SETOR)}
    fila = list(achados)
    while fila:
        for aresta in view.listar_todas_as_arestas():
            if aresta.origem_id == fila[0] and aresta.tipo in (TipoAresta.CONTEM, TipoAresta.PRODUZ) and aresta.destino_id not in achados:
                achados.add(aresta.destino_id)
                fila.append(aresta.destino_id)
        fila.pop(0)
    return achados


def test_canvas_sem_legado_nao_traz_run_setor_note_constraint_nem_o_que_pende_de_setor_nominal(tmp_path: Path) -> None:
    """T4k2.1: nenhum no de tipo legado nem descendente de Setor sai; o `recorte` conta o que ficou de fora; abrir o banco nao grava evento."""
    banco, total = _carregar(tmp_path)
    store, kernel = abrir_kernel_sqlite(banco)
    try:
        view = kernel.obter_view()
        sob_setor = _descendentes_dos_setores(view)
        legados = {no.id for no in view.listar_todos_os_nos() if no.tipo in TIPOS_LEGADOS and no.tipo != TipoNo.GOVERNANCA}
        canvas = CanvasWebController(kernel).obter_canvas()
        ids = {no.id for no in canvas.nos}

        assert not ids & (sob_setor | legados)
        assert not {no.tipo for no in canvas.nos} & TIPOS_QUE_A_TELA_NAO_DESENHA
        assert canvas.recorte["legado"]["total_oculto"] == len(sob_setor | legados)
        assert canvas.recorte["legado"]["por_tipo"] == len(legados)
        assert sob_setor - legados, "o recorte tem de ter Sessao antiga sob Setor"
        assert ids, "o livro-razao e as Sessoes sob o Projeto seguem na tela"
    finally:
        store.fechar()
    assert _contar_eventos_sql(banco) == total


def test_canvas_com_legado_tem_o_total_de_nos_do_manifesto_nominal(tmp_path: Path) -> None:
    """T4k2.1: com `legado=True` o canvas traz todos os nos do manifesto, menos o `Governanca`, que nunca se desenha."""
    banco, _ = _carregar(tmp_path)
    manifesto = _ler_manifesto()
    store, kernel = abrir_kernel_sqlite(banco)
    try:
        canvas = CanvasWebController(kernel).obter_canvas(legado=True)
        governanca = manifesto["nos_por_tipo"].get(TipoNo.GOVERNANCA.value, 0)

        assert canvas.total_nos + governanca == manifesto["total_nos"]
        assert dict(Counter(no.tipo for no in canvas.nos)) == {
            tipo: quantos for tipo, quantos in manifesto["nos_por_tipo"].items() if tipo != TipoNo.GOVERNANCA.value
        }
        assert canvas.recorte["legado"]["total_oculto"] == 0
    finally:
        store.fechar()
