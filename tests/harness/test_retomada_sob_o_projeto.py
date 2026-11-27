"""A vista de retomada traz o que foi promovido, com a sessão pendurada no Projeto ou sob um Setor (T4o1.4, leitor da promoção)."""

from graphow.harness.retomada import LIMITE_DE_PENDENCIAS, PedidoDeRetomada, montar_vista_de_retomada
from graphow.kernel.write_kernel import WriteKernel
from tests.apoio_do_livro import gravar_legado
from tests.kernel.lotes_sob_o_projeto import aresta, kernel_com, no, submeter


def _kernel() -> WriteKernel:
    """Projeto e o aprendizado promovido a ele; o Setor com o outro aprendizado entra como o banco antigo o guarda."""
    kernel = kernel_com(
        (
            no("proj", "Projeto"),
            no("sess-antes", "Sessao", status="concluida"),
            aresta("proj", "sess-antes", "contem"),
            no("dec-1", "Decision"),
            aresta("sess-antes", "dec-1", "produz"),
            no("apr-do-projeto", "Aprendizado", como_aplicar="aplique no projeto"),
            aresta("sess-antes", "apr-do-projeto", "produz"),
            aresta("apr-do-projeto", "dec-1", "deriva_de"),
            aresta("apr-do-projeto", "proj", "vale_para"),
        )
    )
    gravar_legado(
        kernel,
        (
            no("setor-1", "Setor"),
            aresta("proj", "setor-1", "contem"),
            no("setor-2", "Setor"),
            aresta("proj", "setor-2", "contem"),
            no("apr-do-setor", "Aprendizado", como_aplicar="aplique no setor"),
            aresta("sess-antes", "apr-do-setor", "produz"),
            aresta("apr-do-setor", "dec-1", "deriva_de"),
            aresta("apr-do-setor", "setor-1", "vale_para"),
        ),
    )
    return kernel


def _vista(kernel: WriteKernel, id_sessao: str, id_projeto: str) -> str:
    """A vista de retomada da sessão, dita a partir do Projeto do repositório."""
    pedido = PedidoDeRetomada(view=kernel.obter_view(), id_sessao=id_sessao, id_projeto=id_projeto)
    return "\n".join(montar_vista_de_retomada(pedido))


def test_sessao_pendurada_no_projeto_recebe_o_promovido_ao_setor_e_ao_projeto_nominal() -> None:
    """A sessão da forma C pende do Projeto: o alvo da vista é o Projeto, e o promovido ao Setor chega por herança."""
    kernel = _kernel()
    assert submeter(kernel, (no("sess-nova", "Sessao"), aresta("proj", "sess-nova", "contem"))).sucesso

    texto = _vista(kernel, "sess-nova", "proj")

    assert "[apr-do-projeto]" in texto
    assert "[apr-do-setor]" in texto


def test_sessao_sob_outro_setor_do_projeto_recebe_o_promovido_ao_setor_vizinho_nominal() -> None:
    """A promoção para o Setor vale para o Projeto que o contém: um Setor irmão a herda."""
    kernel = _kernel()
    gravar_legado(kernel, (no("sess-nova", "Sessao"), aresta("setor-2", "sess-nova", "contem")))

    texto = _vista(kernel, "sess-nova", "proj")

    assert "[apr-do-setor]" in texto


def test_linha_de_onde_da_sessao_pendurada_no_projeto_nao_inventa_setor_nominal() -> None:
    """A linha de onde diz o Projeto e a sessão; antes saía `Sem projeto | Setor <Projeto>` para a Sessao sob o Projeto."""
    kernel = _kernel()
    assert submeter(kernel, (no("sess-nova", "Sessao"), aresta("proj", "sess-nova", "contem"))).sucesso

    linhas = _vista(kernel, "sess-nova", "proj").splitlines()

    assert linhas[1] == "Projeto proj (proj) | Sessao sess-nova"
    assert "Sem projeto" not in "\n".join(linhas)


def test_goals_abertos_e_duvidas_abertas_do_projeto_aparecem_e_os_fechados_nao_nominal() -> None:
    """O Goal sob o Projeto e a Question que pende do Goal entram; o Goal concluído e a dúvida respondida ficam de fora."""
    kernel = _kernel()
    lote = (
        no("goal-aberto", "Goal", status="em_andamento"),
        aresta("proj", "goal-aberto", "contem"),
        no("goal-feito", "Goal", status="concluido"),
        aresta("proj", "goal-feito", "contem"),
        no("q-aberta", "Question", status="aberta", pergunta="Qual o formato?"),
        aresta("goal-aberto", "q-aberta", "contem"),
        no("q-respondida", "Question", status="respondida", pergunta="Ja resolvida"),
        aresta("goal-aberto", "q-respondida", "contem"),
    )
    assert submeter(kernel, lote).sucesso

    texto = _vista(kernel, "sess-nova", "proj")

    assert "- [goal-aberto] goal-aberto (status em_andamento)" in texto
    assert "- [q-aberta] Qual o formato?" in texto
    assert "goal-feito" not in texto and "q-respondida" not in texto


def test_goals_alem_do_limite_sao_contados_nao_escondidos_edge_case() -> None:
    """Caso de borda: a lista tem teto, e o que passou dele vira uma linha que diz quantos ficaram de fora."""
    kernel = _kernel()
    lote = tuple(
        item
        for numero in range(LIMITE_DE_PENDENCIAS + 3)
        for item in (no(f"goal-{numero:02d}", "Goal"), aresta("proj", f"goal-{numero:02d}", "contem"))
    )
    assert submeter(kernel, lote).sucesso

    linhas = _vista(kernel, "sess-nova", "proj").splitlines()

    assert sum(1 for linha in linhas if linha.startswith("- [goal-")) == LIMITE_DE_PENDENCIAS
    assert any(linha.startswith("- ... e mais 3") for linha in linhas)


def test_goal_cancelado_nao_e_goal_aberto_na_retomada_edge_case() -> None:
    """T4n3.1: o Goal que o `--retirar-criterio` cancelou não volta ao SessionStart como aberto."""
    kernel = _kernel()
    lote = (
        no("goal-aberto", "Goal", status="em_andamento"),
        aresta("proj", "goal-aberto", "contem"),
        no("goal-cancelado", "Goal", status="cancelado"),
        aresta("proj", "goal-cancelado", "contem"),
    )
    assert submeter(kernel, lote).sucesso

    texto = _vista(kernel, "sess-nova", "proj")

    assert "goal-aberto" in texto
    assert "goal-cancelado" not in texto
