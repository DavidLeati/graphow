"""T4k1.2: a vista de um Goal conduzido (eventos da T4c, ontologia 1.7.0) traz os seis blocos, lidos do livro-razão."""

from pathlib import Path

import pytest

from graphow.kernel.composicao import abrir_kernel_sqlite
from graphow.mcp.ferramentas_leitura import FerramentasLeitura
from graphow.mcp.identidade_sessao import IdentidadeSessaoMCP
from graphow.mcp.submissao import ContextoFerramentaMCP
from tests.compat.test_goals_conduzidos import GOALS, _carregar_banco, _contar_eventos_sql

SEIS_BLOCOS: tuple[str, ...] = (
    "Criterios de Aceite do Goal", "Decisoes do Goal", "Fatias do Goal (status e commit)",
    "Ultima Verificacao do Goal", "Achados Abertos do Goal", "Duvidas Abertas do Goal",
)


def _vistas(tmp_path: Path) -> tuple[dict[str, str], int, Path, int]:
    """A vista de cada Goal conduzido, lida pela sessão do humano, e o total de eventos do banco antes de abrir."""
    banco, _, total = _carregar_banco(tmp_path)
    store, kernel = abrir_kernel_sqlite(banco)
    try:
        contexto = ContextoFerramentaMCP(kernel=kernel, identidade=IdentidadeSessaoMCP.criar("compat", "humano"))
        leitura = FerramentasLeitura(contexto)
        vistas = {goal: str(leitura.ler_vista({"id_alvo": goal, "orcamento_tokens": 8000})["conteudo"]) for goal in GOALS}
    finally:
        store.fechar()
    return vistas, total, banco, len(vistas)


def _secao(conteudo: str, titulo: str) -> list[str]:
    """As linhas da seção, do título até o próximo `## `."""
    return conteudo.split(f"## {titulo}\n", 1)[1].split("\n## ", 1)[0].strip().splitlines()


@pytest.mark.parametrize("id_goal", GOALS)
def test_goal_conduzido_traz_os_seis_blocos_sem_gravar_evento_nominal(tmp_path: Path, id_goal: str) -> None:
    """T4k1.2: cada Goal dos eventos da T4c traz os seis blocos, e abrir o banco não grava evento."""
    vistas, total, banco, _ = _vistas(tmp_path)

    assert all(f"## {titulo}\n" in vistas[id_goal] for titulo in SEIS_BLOCOS)
    assert _contar_eventos_sql(banco) == total


def test_goal_soma_le_criterios_fatias_e_verificacao_do_livro_razao_nominal(tmp_path: Path) -> None:
    """T4k1.2: o goal-soma tem dois critérios atendidos, três fatias com commit e a conferência aprovada como última verificação."""
    vista = _vistas(tmp_path)[0]["goal-soma"]

    criterios = _secao(vista, SEIS_BLOCOS[0])
    assert [linha.split("]")[0] for linha in criterios] == ["- [crit-soma-c1", "- [crit-soma-c2"]
    assert all("[atende," in linha for linha in criterios)
    fatias = _secao(vista, SEIS_BLOCOS[2])
    assert len(fatias) == 3 and all("[concluido] commit " in linha for linha in fatias)
    assert "conferencia (aprovado)" in _secao(vista, SEIS_BLOCOS[3])[0]
    assert _secao(vista, SEIS_BLOCOS[4]) == ["- nenhum"]
