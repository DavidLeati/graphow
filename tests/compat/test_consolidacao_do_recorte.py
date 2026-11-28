"""O pedido de consolidacao sobre o recorte: os 52 vigentes do Projeto do Setor passam do limite, e ler nao grava (T5g.6)."""

from pathlib import Path

from graphow.context.memoria import aprendizados_vigentes
from graphow.context.pendencias_de_memoria import alcances_por_consolidar
from graphow.kernel.composicao import abrir_kernel_sqlite
from graphow.orquestrador.consolidacao_do_projeto import consolidacao_do_projeto
from tests.compat.test_alcance_do_recorte import SEM_LIMITE_DE_VALIDADE, _carregar, _projeto_dos_vigentes
from tests.compat.test_banco_real import _contar_eventos_sql

VIGENTES_DO_PROJETO_DO_SETOR: int = 52


def test_o_projeto_do_recorte_segue_por_consolidar_e_o_pedido_traz_os_52_sem_gravar_evento(tmp_path: Path) -> None:
    """T5g.6: `alcances_por_consolidar` le como antes, o pedido lista os 52 com as origens, e abrir o recorte nao grava."""
    banco, total = _carregar(tmp_path)
    store, kernel = abrir_kernel_sqlite(banco)
    try:
        view = kernel.obter_view()
        projeto = _projeto_dos_vigentes(view, aprendizados_vigentes(view, SEM_LIMITE_DE_VALIDADE))

        lotados = alcances_por_consolidar(projeto, view)
        consolidacao = consolidacao_do_projeto(view, projeto)
    finally:
        store.fechar()

    assert [(alcance.id, len(alcance.vigentes)) for alcance in lotados] == [(projeto, VIGENTES_DO_PROJETO_DO_SETOR)]
    assert consolidacao.pedida and len(consolidacao.vigentes) == VIGENTES_DO_PROJETO_DO_SETOR
    assert f"{VIGENTES_DO_PROJETO_DO_SETOR} aprendizados vigentes" in consolidacao.motivo
    assert all(vigente.origens for vigente in consolidacao.vigentes)
    assert _contar_eventos_sql(banco) == total
