"""Os aprendizados do recorte, promovidos ao Setor, seguem vigentes e valem para o Projeto que o contém (T4o1.3)."""

from pathlib import Path

from graphow.context.aprendizados_aplicaveis import PedidoDeMemoria, montar_secao_de_aprendizados
from graphow.context.memoria import aprendizados_vigentes, alcances_de
from graphow.core.models import NoGrafo
from graphow.core.types import TipoNo
from graphow.kernel.composicao import abrir_kernel_sqlite
from graphow.kernel.rastreio_projeto import RastreadorProjetoAncestral
from graphow.mcp.ferramentas_leitura import FerramentasLeitura
from graphow.mcp.identidade_sessao import IdentidadeSessaoMCP
from graphow.mcp.submissao import ContextoFerramentaMCP
from graphow.projection.graph_view import GrafoView
from graphow.storage.sqlite_store import SQLiteEventStore
from tests.compat.test_banco_real import _contar_eventos_sql, _evento_de, _ler_manifesto, _ler_registros
from tests.kernel.lotes_sob_o_projeto import aresta, no, submeter

SEM_LIMITE_DE_VALIDADE: str = ""


def _carregar(tmp_path: Path) -> tuple[Path, int]:
    """Um banco descartável com o recorte inteiro e o total de eventos que ele tem."""
    banco = tmp_path / "graphow.db"
    eventos = [_evento_de(registro) for registro in _ler_registros()]
    with SQLiteEventStore(banco) as store:
        store.append_eventos(eventos)
    return banco, len(eventos)


def _projeto_dos_vigentes(view: GrafoView, vigentes: tuple[NoGrafo, ...]) -> str:
    """O único Projeto que contém o Setor para o qual os aprendizados valem."""
    setores = {destino for aprendizado in vigentes for destino in alcances_de(aprendizado, view)}
    projetos = {projeto for setor in setores for projeto in RastreadorProjetoAncestral().rastrear_todos(setor, view.estado)}
    assert {view.obter_no(setor).tipo for setor in setores} == {TipoNo.SETOR}  # type: ignore[union-attr]
    assert len(projetos) == 1
    return next(iter(projetos))


def test_aprendizados_com_vale_para_seguem_vigentes_na_contagem_do_manifesto_nominal(tmp_path: Path) -> None:
    """T4o1.3: os promovidos do recorte são tantos quantos `vale_para` o manifesto conta, e todos vigentes."""
    banco, total = _carregar(tmp_path)
    store, kernel = abrir_kernel_sqlite(banco)
    try:
        view = kernel.obter_view()
        vigentes = aprendizados_vigentes(view, SEM_LIMITE_DE_VALIDADE)
        assert len(vigentes) == _ler_manifesto()["arestas_por_tipo"]["vale_para"]
        assert all(len(alcances_de(aprendizado, view)) == 1 for aprendizado in vigentes)
        _projeto_dos_vigentes(view, vigentes)
    finally:
        store.fechar()
    assert _contar_eventos_sql(banco) == total


def test_vista_do_projeto_que_contem_o_setor_traz_os_vigentes_por_heranca_nominal(tmp_path: Path) -> None:
    """T4o1.3: o Projeto herda tudo o que foi promovido ao Setor dele, e `ler_vista` o diz no título da seção."""
    banco, total = _carregar(tmp_path)
    store, kernel = abrir_kernel_sqlite(banco)
    try:
        view = kernel.obter_view()
        vigentes = aprendizados_vigentes(view, SEM_LIMITE_DE_VALIDADE)
        projeto = _projeto_dos_vigentes(view, vigentes)
        alvo = view.obter_no(projeto)
        assert alvo is not None

        secao = montar_secao_de_aprendizados(PedidoDeMemoria(alvo=alvo, view=view))
        identidade = IdentidadeSessaoMCP.criar("compat", "humano")
        vista = FerramentasLeitura(ContextoFerramentaMCP(kernel=kernel, identidade=identidade)).ler_vista({"id_alvo": projeto})

        assert set(secao.ids_incluidos) == {aprendizado.id for aprendizado in vigentes}
        assert f"herdados de {projeto}" in secao.titulo
        assert f"herdados de {projeto}" in vista["conteudo"]
    finally:
        store.fechar()
    assert _contar_eventos_sql(banco) == total


def test_goal_pendurado_no_projeto_do_setor_herda_os_vigentes_nominal(tmp_path: Path) -> None:
    """T4o1.3 e T4o1.1: o Goal sob o Projeto, sem Setor, herda o que o recorte promoveu ao Setor do Projeto."""
    banco, _ = _carregar(tmp_path)
    store, kernel = abrir_kernel_sqlite(banco)
    try:
        vigentes = aprendizados_vigentes(kernel.obter_view(), SEM_LIMITE_DE_VALIDADE)
        projeto = _projeto_dos_vigentes(kernel.obter_view(), vigentes)
        recibo = submeter(kernel, (no("goal-t4o1", "Goal", descricao="qualquer"), aresta(projeto, "goal-t4o1", "contem")))
        assert recibo.sucesso, recibo.mensagem
        view = kernel.obter_view()
        goal = view.obter_no("goal-t4o1")
        assert goal is not None

        secao = montar_secao_de_aprendizados(PedidoDeMemoria(alvo=goal, view=view))

        assert set(secao.ids_incluidos) == {aprendizado.id for aprendizado in vigentes}
    finally:
        store.fechar()
