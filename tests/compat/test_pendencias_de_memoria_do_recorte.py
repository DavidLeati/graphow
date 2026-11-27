"""O pedido de memória calculado sobre o recorte do banco real (T4f6.4).

As sessões antigas encerradas com trabalho e sem Note de condensação são
pendência, as que têm a Note não são, e o Projeto que contém o Setor com os 52
promovidos é alcance por consolidar. As Tasks antigas de condensar que o recorte
guarda não entram na conta, e abrir o banco não grava evento.
"""

from pathlib import Path

from graphow.context.fechamento import ACAO_DE_CONDENSACAO
from graphow.context.memoria import aprendizados_vigentes
from graphow.context.pendencias_de_memoria import alcances_por_consolidar, sessoes_por_condensar
from graphow.core.models import NoGrafo
from graphow.core.types import TipoAresta, TipoNo
from graphow.kernel.composicao import abrir_kernel_sqlite
from graphow.kernel.rastreio_projeto import RastreadorProjetoAncestral
from graphow.projection.graph_view import GrafoView
from tests.compat.test_alcance_do_recorte import SEM_LIMITE_DE_VALIDADE, _carregar, _projeto_dos_vigentes
from tests.compat.test_banco_real import _contar_eventos_sql

TIPOS_COM_CONHECIMENTO: frozenset[str] = frozenset({"Goal", "Task", "Decision", "Question", "Artifact", "Evidence", "Note"})
ACOES_DAS_TASKS_ANTIGAS: frozenset[str] = frozenset({"condensar_sessao", "consolidar_aprendizados"})
VIGENTES_DO_PROJETO_DO_SETOR: int = 52


def _produzidos(sessao: NoGrafo, view: GrafoView) -> tuple[NoGrafo, ...]:
    """Os nós que a sessão produziu."""
    destinos = (view.obter_no(aresta.destino_id) for aresta in view.obter_arestas_saida(sessao.id, TipoAresta.PRODUZ))
    return tuple(no for no in destinos if no is not None)


def _tem_trabalho(sessao: NoGrafo, view: GrafoView) -> bool:
    """Produziu conhecimento, sem contar as Tasks antigas de condensar e de consolidar."""
    return any(
        no.tipo.value in TIPOS_COM_CONHECIMENTO and str(no.obter_propriedade("acao", "")) not in ACOES_DAS_TASKS_ANTIGAS
        for no in _produzidos(sessao, view)
    )


def _tem_a_note(sessao: NoGrafo, view: GrafoView) -> bool:
    """Produziu a Note de condensação de si mesma."""
    return any(
        no.tipo == TipoNo.NOTE and no.obter_propriedade("acao") == ACAO_DE_CONDENSACAO
        for no in _produzidos(sessao, view)
    )


def _esperadas(view: GrafoView) -> tuple[set[str], set[str]]:
    """As sessões sob algum Projeto, encerradas e com trabalho: as sem a Note e as com a Note, de forma independente."""
    rastreador = RastreadorProjetoAncestral()
    sob_projeto = (
        sessao
        for sessao in view.listar_nos_por_tipo(TipoNo.SESSAO)
        if rastreador.rastrear_todos(sessao.id, view.estado)
        and sessao.obter_propriedade("status") == "concluida"
        and _tem_trabalho(sessao, view)
    )
    candidatas = tuple(sob_projeto)
    return (
        {sessao.id for sessao in candidatas if not _tem_a_note(sessao, view)},
        {sessao.id for sessao in candidatas if _tem_a_note(sessao, view)},
    )


def test_sessoes_antigas_sem_condensacao_sao_pendencia_e_as_com_a_note_nao_nominal(tmp_path: Path) -> None:
    """T4f6.4: as pendências de todos os Projetos do recorte são as encerradas com trabalho e sem Note."""
    banco, total = _carregar(tmp_path)
    store, kernel = abrir_kernel_sqlite(banco)
    try:
        view = kernel.obter_view()
        sem_a_note, com_a_note = _esperadas(view)
        pendentes = {
            sessao.id
            for projeto in view.listar_nos_por_tipo(TipoNo.PROJETO)
            for sessao in sessoes_por_condensar(projeto.id, view)
        }

        assert sem_a_note and com_a_note
        assert pendentes == sem_a_note
        assert pendentes.isdisjoint(com_a_note)
    finally:
        store.fechar()
    assert _contar_eventos_sql(banco) == total


def test_o_projeto_do_setor_com_52_vigentes_e_alcance_por_consolidar_nominal(tmp_path: Path) -> None:
    """T4f6.4: as 52 promoções ao Setor contam para o Projeto que o contém, e só ele passa do limite."""
    banco, total = _carregar(tmp_path)
    store, kernel = abrir_kernel_sqlite(banco)
    try:
        view = kernel.obter_view()
        projeto = _projeto_dos_vigentes(view, aprendizados_vigentes(view, SEM_LIMITE_DE_VALIDADE))
        lotados = {
            alcance.id: len(alcance.vigentes)
            for candidato in view.listar_nos_por_tipo(TipoNo.PROJETO)
            for alcance in alcances_por_consolidar(candidato.id, view)
        }

        assert lotados == {projeto: VIGENTES_DO_PROJETO_DO_SETOR}
    finally:
        store.fechar()
    assert _contar_eventos_sql(banco) == total
