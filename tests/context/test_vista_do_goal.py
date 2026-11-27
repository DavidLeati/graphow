"""T4k1.2: a vista de um Goal traz os critérios, as decisões, as fatias, a última verificação, os achados e as dúvidas abertas."""

from graphow.context.materializer import MaterializadorContexto, RequisicaoVista
from graphow.context.vista_do_goal import (
    TITULO_DAS_DECISOES,
    TITULO_DAS_DUVIDAS,
    TITULO_DAS_FATIAS,
    TITULO_DA_VERIFICACAO,
    TITULO_DOS_ACHADOS,
    TITULO_DOS_CRITERIOS,
)
from graphow.core.types import PapelAutor
from graphow.kernel.write_kernel import WriteKernel
from tests.apoio_do_livro import (
    aresta,
    gravar_legado,
    kernel_com,
    lote_do_projeto_com_goal,
    lote_sob_o_goal,
    no,
)

COMMIT_DA_F1: str = "d1ac857fd296328492c51c5c5c5a89d529862fc0"
COMMIT_DA_VERIFICACAO: str = "355ca8a6c7b24080d7b9d2bdde8f86c03c15d706"
SEIS_BLOCOS: tuple[str, ...] = (
    TITULO_DOS_CRITERIOS, TITULO_DAS_DECISOES, TITULO_DAS_FATIAS, TITULO_DA_VERIFICACAO, TITULO_DOS_ACHADOS, TITULO_DAS_DUVIDAS,
)


def _vista(kernel: WriteKernel, id_alvo: str = "goal") -> str:
    """O texto da vista do humano sobre o alvo, com folga de orçamento."""
    requisicao = RequisicaoVista(id_alvo=id_alvo, papel=PapelAutor.HUMANO, orcamento_tokens=8000)
    return MaterializadorContexto().materializar(requisicao, kernel.obter_view()).conteudo_formatado


def _secao(conteudo: str, titulo: str) -> list[str]:
    """As linhas da seção, do título até o próximo `## `."""
    corpo = conteudo.split(f"## {titulo}\n", 1)[1]
    return corpo.split("\n## ", 1)[0].strip().splitlines()


def _goal_com_trabalho() -> WriteKernel:
    """Um Goal da forma nova com critérios, decisões, três fatias, duas verificações, dois achados e duas dúvidas."""
    kernel = kernel_com((
        *lote_do_projeto_com_goal(descricao="Validar o e-mail"),
        *lote_sob_o_goal("dec-1", "Decision", texto="so a biblioteca padrao", motivo="sem dependencia nova"),
        *lote_sob_o_goal("res-1", "Decision", tipo="restricao", texto="nao mexer no banco", motivo="o dono pediu"),
        *lote_sob_o_goal("f1", "Task", status="concluido", ordem=1, commit=COMMIT_DA_F1),
        *lote_sob_o_goal("f2", "Task", status="em_andamento", ordem=2),
        *lote_sob_o_goal("f3", "Task", status="pendente", ordem=3),
        *lote_sob_o_goal("q-aberta", "Question", pergunta="inteiros ou decimais?", status="aberta"),
        *lote_sob_o_goal("q-resp", "Question", pergunta="qual arquivo?", status="respondida"),
        aresta("q-aberta", "f2", "bloqueia"),
    ))
    gravar_legado(kernel, (
        *lote_sob_o_goal("c1", "Criterio", codigo="C1", texto="e-mail invalido nao grava", verificacao="teste", estado="atende"),
        *lote_sob_o_goal("c2", "Criterio", codigo="C2", texto="README com exemplo", verificacao="checagem", estado="parcial"),
        *lote_sob_o_goal("a-bloq", "Achado", titulo="README sem exemplo", gravidade="bloqueante", estado="aberto"),
        *lote_sob_o_goal("a-acomp", "Achado", titulo="nome pouco claro", gravidade="acompanhamento", estado="aberto"),
        *lote_sob_o_goal("a-resolvido", "Achado", titulo="ja corrigido", gravidade="bloqueante", estado="resolvido"),
        aresta("a-bloq", "c2", "fere"),
    ), PapelAutor.ORQUESTRADOR)
    gravar_legado(kernel, (
        no("ver-1", "Evidence", acao="verificacao_do_goal", veredito="rejeitado", ciclo=1, commit="a" * 40),
        aresta("ver-1", "goal", "deriva_de"),
        no("ver-2", "Evidence", acao="verificacao_do_goal", veredito="aprovado", ciclo=2, commit=COMMIT_DA_VERIFICACAO,
           tipo_da_verificacao="conferencia"),
        aresta("ver-2", "goal", "deriva_de"),
    ), PapelAutor.ORQUESTRADOR)
    return kernel


def test_goal_novo_traz_os_seis_blocos_na_ordem_nominal() -> None:
    """T4k1.2: os seis blocos aparecem, e na ordem em que o humano os lê."""
    conteudo = _vista(_goal_com_trabalho())

    posicoes = [conteudo.index(f"## {titulo}") for titulo in SEIS_BLOCOS]
    assert posicoes == sorted(posicoes)


def test_criterios_levem_o_estado_e_a_verificacao_nominal() -> None:
    """T4k1.2: cada critério sai com o estado que as verificações lhe deram e o tipo de verificação."""
    linhas = _secao(_vista(_goal_com_trabalho()), TITULO_DOS_CRITERIOS)

    assert any(linha.startswith("- [c1]") and "[atende, teste]" in linha for linha in linhas)
    assert any(linha.startswith("- [c2]") and "[parcial, checagem]" in linha for linha in linhas)


def test_decisoes_ficam_no_bloco_e_a_restricao_na_secao_das_restricoes_nominal() -> None:
    """T4k1.2: a decisão comum é do bloco das decisões; a restrição fica na seção das restrições, e só nela."""
    conteudo = _vista(_goal_com_trabalho())

    assert any(linha.startswith("- [dec-1]") for linha in _secao(conteudo, TITULO_DAS_DECISOES))
    assert not any("res-1" in linha for linha in _secao(conteudo, TITULO_DAS_DECISOES))
    assert any(linha.startswith("- [res-1]") for linha in _secao(conteudo, "Restricoes Inviolaveis"))


def test_fatias_levem_o_status_e_o_commit_com_as_abertas_primeiro_nominal() -> None:
    """T4k1.2: a fatia concluída leva o commit que a entregou, e as abertas vêm antes da concluída."""
    linhas = _secao(_vista(_goal_com_trabalho()), TITULO_DAS_FATIAS)

    assert [linha.split("]")[0] for linha in linhas] == ["- [f2", "- [f3", "- [f1"]
    assert linhas[2].endswith(f"[concluido] commit {COMMIT_DA_F1[:10]}")
    assert linhas[0].endswith("[em_andamento]")


def test_ultima_verificacao_e_so_a_mais_recente_nominal() -> None:
    """T4k1.2: das duas verificações do Goal, o bloco traz a segunda, com o tipo, o veredito e o commit."""
    linhas = _secao(_vista(_goal_com_trabalho()), TITULO_DA_VERIFICACAO)

    assert len(linhas) == 1
    assert linhas[0].startswith("- [ver-2]") and "conferencia (aprovado)" in linhas[0]
    assert f"no commit {COMMIT_DA_VERIFICACAO[:10]}" in linhas[0]


def test_achados_abertos_trazem_os_bloqueantes_primeiro_e_deixam_o_resolvido_de_fora_nominal() -> None:
    """T4k1.2: só o achado em estado `aberto` entra, o bloqueante antes do acompanhamento, com o critério que fere."""
    linhas = _secao(_vista(_goal_com_trabalho()), TITULO_DOS_ACHADOS)

    assert [linha.split("]")[0] for linha in linhas] == ["- [a-bloq", "- [a-acomp"]
    assert "(fere c2)" in linhas[0] and "[bloqueante]" in linhas[0]


def test_duvidas_abertas_trazem_so_a_que_espera_resposta_nominal() -> None:
    """T4k1.2: a dúvida respondida não entra."""
    linhas = _secao(_vista(_goal_com_trabalho()), TITULO_DAS_DUVIDAS)

    assert len(linhas) == 1 and linhas[0].startswith("- [q-aberta]")


def test_goal_sem_nada_diz_nenhum_em_cada_bloco_edge_case() -> None:
    """Caso de borda: o bloco vazio não some, diz `nenhum`: a ausência de achado aberto é uma resposta."""
    conteudo = _vista(kernel_com(lote_do_projeto_com_goal()))

    assert [_secao(conteudo, titulo) for titulo in SEIS_BLOCOS] == [["- nenhum"]] * 6
