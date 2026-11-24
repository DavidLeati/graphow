"""Compatibilidade do Projeto do repositório sobre os Goals conduzidos pelas fases 1 a 3 (ontologia 1.7.0)."""

from pathlib import Path

from graphow.core.types import TipoNo
from graphow.kernel.composicao import abrir_kernel_sqlite
from graphow.kernel.rastreio_projeto import RastreadorProjetoAncestral
from graphow.orquestrador import modelo_do_goal as m
from graphow.orquestrador.livro_razao import GoalNovo, LivroRazaoDoGoal
from graphow.projection.projeto_do_repositorio import projeto_do_caminho

from tests.compat.test_goals_conduzidos import _carregar_banco, _contar_eventos_sql

REPOSITORIO_DO_RECORTE: str = "/marcador/repos/soma"


def test_goal_novo_no_mesmo_repositorio_reusa_o_projeto_orq_que_ja_existe_nominal(tmp_path: Path) -> None:
    """T4f2.3: o `orq-soma` das fases 1 a 3 é achado pela propriedade, e o Goal novo mora nele sem nascer outro Projeto."""
    banco, _, total = _carregar_banco(tmp_path)
    store, kernel = abrir_kernel_sqlite(banco)
    try:
        antes = {no.id for no in kernel.obter_view().listar_nos_por_tipo(TipoNo.PROJETO)}
        setores_antes = len(kernel.obter_view().listar_nos_por_tipo(TipoNo.SETOR))
        projeto = projeto_do_caminho(Path(REPOSITORIO_DO_RECORTE), kernel.obter_view(), {})
        assert _contar_eventos_sql(banco) == total
        configuracao = m.ConfiguracaoDoGoal(
            modo=m.MODO_AUTONOMO, repositorio=projeto.repositorio, area="/marcador/areas/soma-2", ramo="graphow/soma-2",
            base="main", slug="soma-2", orcamento_usd=1.0,
        )

        LivroRazaoDoGoal(kernel, "goal-soma-2").criar_goal(GoalNovo("goal-soma-2", "soma-2", "# outra spec", configuracao, "soma", projeto))

        view = kernel.obter_view()
        assert (projeto.id, projeto.existe, projeto.gravar_repositorio) == ("orq-soma", True, False)
        assert {no.id for no in view.listar_nos_por_tipo(TipoNo.PROJETO)} == antes
        assert len(view.listar_nos_por_tipo(TipoNo.SETOR)) == setores_antes
        assert RastreadorProjetoAncestral().rastrear("goal-soma-2", view.estado) == "orq-soma"
    finally:
        store.fechar()
