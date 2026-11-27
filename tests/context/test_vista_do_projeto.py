"""T4k1.1: a vista do Projeto lista os Goals e as sessões com memória, da mais recente para a mais antiga, e conta o legado."""

from graphow.context.materializer import MaterializadorContexto, RequisicaoVista
from graphow.context.vista_do_projeto import TITULO_DAS_SESSOES, TITULO_DOS_GOALS
from graphow.core.types import PapelAutor
from graphow.kernel.write_kernel import WriteKernel
from tests.apoio_do_livro import (
    aresta,
    gravar_legado,
    kernel_com,
    legado_produzido_pela_sessao,
    lote_da_memoria,
    lote_da_sessao,
    lote_do_goal,
    lote_do_projeto,
    no,
)

TITULO_DO_LEGADO: str = "Legado no log (fora desta vista)"


def _vista(kernel: WriteKernel) -> str:
    """O texto da vista do humano sobre o Projeto."""
    requisicao = RequisicaoVista(id_alvo="proj", papel=PapelAutor.HUMANO, orcamento_tokens=8000)
    return MaterializadorContexto().materializar(requisicao, kernel.obter_view()).conteudo_formatado


def _secao(conteudo: str, titulo: str) -> list[str]:
    """As linhas da seção, do título até o próximo `## `."""
    return conteudo.split(f"## {titulo}\n", 1)[1].split("\n## ", 1)[0].strip().splitlines()


def _projeto() -> WriteKernel:
    """Dois Goals, duas sessões com memória (uma sob um Setor antigo), uma só com telemetria e legado a contar."""
    kernel = kernel_com((
        *lote_do_projeto(),
        *lote_do_goal("goal-velho", status="concluido"),
        *lote_da_sessao("sess-antiga"),
        *lote_da_memoria("ev-1", "Evidence", sessao="sess-antiga", fonte="chamado 1", trecho="x"),
        *lote_do_goal("goal-novo", status="em_andamento"),
        *lote_da_sessao("sess-so-telemetria"),
        *lote_da_sessao("sess-nova"),
        *lote_da_memoria("apr-1", "Aprendizado", sessao="sess-nova", afirmacao="validar na borda", como_aplicar="valide"),
        *lote_da_memoria("dec-1", "Decision", sessao="sess-nova", texto="usar a biblioteca padrao"),
        aresta("apr-1", "ev-1", "deriva_de"),
    ))
    gravar_legado(kernel, (
        no("setor-1", "Setor"), aresta("proj", "setor-1", "contem"),
        no("sess-no-setor", "Sessao"), aresta("setor-1", "sess-no-setor", "contem"),
        *legado_produzido_pela_sessao("sess-no-setor", "dec-do-setor", "Decision", texto="decisao antiga"),
        *legado_produzido_pela_sessao("sess-so-telemetria", "run-1", "Run"),
        *legado_produzido_pela_sessao("sess-so-telemetria", "run-2", "Run"),
        *legado_produzido_pela_sessao("sess-no-setor", "run-3", "Run"),
        *legado_produzido_pela_sessao("sess-no-setor", "nota-1", "Note"),
    ))
    return kernel


def test_goals_vem_do_mais_recente_para_o_mais_antigo_com_o_estado_nominal() -> None:
    """T4k1.1: o Goal novo vem antes do velho, cada um com o estado."""
    linhas = _secao(_vista(_projeto()), TITULO_DOS_GOALS)

    assert [linha.split("]")[0] for linha in linhas] == ["- [goal-novo", "- [goal-velho"]
    assert "em_andamento" in linhas[0] and "concluido" in linhas[1]


def test_sessoes_com_memoria_vem_da_mais_recente_e_inclui_a_do_setor_antigo_nominal() -> None:
    """T4k1.1: a sessão do Projeto e a que pende de um Setor antigo entram; a que só tem telemetria, não."""
    linhas = [linha for linha in _secao(_vista(_projeto()), TITULO_DAS_SESSOES) if linha.startswith("- [")]

    assert [linha.split("]")[0] for linha in linhas] == ["- [sess-no-setor", "- [sess-nova", "- [sess-antiga"]
    assert "1 aprendizados, 1 decisoes" in linhas[1]
    assert "1 evidencias" in linhas[2]


def test_legado_vira_uma_linha_de_contagem_sem_listar_nenhum_nominal() -> None:
    """T4k1.1: Setor, Run e Note viram contagem; nenhum aparece por id."""
    conteudo = _vista(_projeto())

    assert _secao(conteudo, TITULO_DO_LEGADO)[0].startswith("- 1 Setor, 3 Run, 1 Note ")
    assert not any(f"[{id_no}]" in conteudo for id_no in ("setor-1", "run-1", "run-2", "run-3", "nota-1"))


def test_projeto_sem_legado_nao_ganha_a_linha_edge_case() -> None:
    """Caso de borda: sem nó legado, a seção do legado não aparece."""
    conteudo = _vista(kernel_com((*lote_do_projeto(), *lote_do_goal())))

    assert TITULO_DO_LEGADO not in conteudo
