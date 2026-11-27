"""T4k1.4: o `print` lista por extenso os tipos da escrita, conta o legado por tipo, e com `--legado` lista tudo como antes."""

from graphow.api.cli import GraphowCLI
from graphow.api.cli_execucao import CODIGO_SUCESSO, ExecutorLinhaDeComando
from graphow.api.cli_parser import construir_parser
from graphow.api.console import EscritorConsoleEmMemoria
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
)


def _kernel() -> WriteKernel:
    """Projeto, Goal, Sessao com uma Evidence, e o que o banco antigo tem: um Setor, dois Runs e uma Constraint."""
    kernel = kernel_com((
        *lote_do_projeto(), *lote_do_goal(), *lote_da_sessao(),
        *lote_da_memoria("ev-1", "Evidence", fonte="chamado", trecho="x"),
    ))
    gravar_legado(kernel, (
        *legado_produzido_pela_sessao("sess", "run-1", "Run"),
        *legado_produzido_pela_sessao("sess", "run-2", "Run"),
        *legado_produzido_pela_sessao("sess", "restr-1", "Constraint"),
        *legado_produzido_pela_sessao("sess", "setor-1", "Setor"),
        aresta("restr-1", "goal", "escopa"),
    ))
    return kernel


def _sumario(com_legado: bool) -> list[str]:
    """As linhas do sumário do grafo de teste."""
    return GraphowCLI(_kernel(), EscritorConsoleEmMemoria()).montar_sumario_grafo(com_legado=com_legado).splitlines()


def test_print_sem_a_opcao_lista_a_escrita_e_conta_o_legado_por_tipo_nominal() -> None:
    """T4k1.4: o Goal e a Evidence saem por extenso; Setor, Run e Constraint, só na contagem."""
    linhas = _sumario(com_legado=False)

    assert "  - [Goal] goal (id: goal)" in linhas and "  - [Evidence] ev-1 (id: ev-1)" in linhas
    assert not any("run-1" in linha or "restr-1" in linha or "setor-1" in linha for linha in linhas)
    assert "  Legado, nao listado (use --legado): 1 Setor, 2 Run, 1 Constraint" in linhas
    assert any("arestas tocam um no legado" in linha for linha in linhas)


def test_print_com_legado_lista_todo_no_e_toda_aresta_nominal() -> None:
    """T4k1.4: com a opção, o sumário é o de antes: todos os nós e todas as arestas, sem linha de contagem."""
    linhas = _sumario(com_legado=True)

    assert "  - [Run] run-1 (id: run-1)" in linhas and "  - [Constraint] restr-1 (id: restr-1)" in linhas
    assert "  - (restr-1) --[escopa]--> (goal)" in linhas
    assert not any("Legado, nao listado" in linha for linha in linhas)


def test_comando_print_aceita_a_opcao_legado_nominal(tmp_path) -> None:  # type: ignore[no-untyped-def]
    """T4k1.4: `graphow print --legado` é aceito pela linha de comando, e o `print` sozinho segue valendo."""
    parser = construir_parser()
    console = EscritorConsoleEmMemoria()

    assert parser.parse_args(["print"]).legado is False
    argumentos = parser.parse_args(["--db", str(tmp_path / "g.db"), "print", "--legado"])
    assert argumentos.legado is True
    assert ExecutorLinhaDeComando(console).executar(argumentos) == CODIGO_SUCESSO
