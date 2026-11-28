"""A lista do que espera promocao, por Projeto, com a mesma noção da tela (T5j.1 e T5j.2)."""

from graphow.context.lista_por_promover import AprendizadoPorPromover, listar_por_promover, texto_da_lista
from graphow.context.pendencias_de_memoria import aprendizados_por_promover
from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.kernel.write_kernel import WriteKernel
from graphow.web.memoria_do_projeto import montar_pendencias
from tests.kernel.lotes_sob_o_projeto import aresta, no, submeter
from tests.notas.cenario_de_conhecimento import OUTRO_PROJETO, PROJETO, aprendizado, promovido_a


def _kernel() -> WriteKernel:
    """Dois Projetos: o primeiro com dois esperando, um promovido e um de Goal; o segundo com um esperando."""
    kernel = montar_kernel_em_memoria()
    base = (
        no(PROJETO, "Projeto"),
        no(OUTRO_PROJETO, "Projeto"),
        no("sess-a", "Sessao", status="concluida"),
        aresta(PROJETO, "sess-a", "contem"),
        no("sess-b", "Sessao", status="concluida"),
        aresta(OUTRO_PROJETO, "sess-b", "contem"),
        no("dec-1", "Decision", motivo="m"),
        aresta("sess-a", "dec-1", "produz"),
        no("dec-2", "Decision", motivo="m"),
        aresta("sess-b", "dec-2", "produz"),
        *aprendizado("apr-1"),
        *aprendizado("apr-2"),
        *aprendizado("apr-ja", ),
        *promovido_a("apr-ja"),
        no("apr-b", "Aprendizado", como_aplicar="x"),
        aresta("sess-b", "apr-b", "produz"),
        aresta("apr-b", "dec-2", "deriva_de"),
    )
    assert submeter(kernel, base).sucesso
    return kernel


def _com_o_goal(kernel: WriteKernel) -> WriteKernel:
    """O Aprendizado pendurado no Goal por `contem`, derivado da Decision do Goal."""
    lote = (
        no("goal-x", "Goal"),
        aresta(PROJETO, "goal-x", "contem"),
        no("dec-g", "Decision", motivo="m"),
        aresta("goal-x", "dec-g", "contem"),
        no("apr-g", "Aprendizado", como_aplicar="x"),
        aresta("goal-x", "apr-g", "contem"),
        aresta("apr-g", "dec-g", "deriva_de"),
    )
    recibo = submeter(kernel, lote)
    assert recibo.sucesso, recibo.mensagem
    return kernel


def _ids(itens: tuple[AprendizadoPorPromover, ...]) -> list[str]:
    return [item.id for item in itens]


def test_agrupa_por_projeto_e_o_filtro_mostra_so_o_dado_nominal() -> None:
    """T5j.1: dois Projetos com aprendizados esperando saem em grupos; o filtro devolve um grupo só."""
    view = _kernel().obter_view()

    todos = listar_por_promover(view, "")
    so_o_outro = listar_por_promover(view, OUTRO_PROJETO)

    assert [(grupo.id, _ids(grupo.itens)) for grupo in todos] == [(PROJETO, ["apr-2", "apr-1"]), (OUTRO_PROJETO, ["apr-b"])]
    assert [(grupo.id, _ids(grupo.itens)) for grupo in so_o_outro] == [(OUTRO_PROJETO, ["apr-b"])]


def test_e_a_mesma_nocao_de_por_promover_da_tela_nominal() -> None:
    """T5j.1: a lista tem os mesmos ids que `montar_pendencias`, a função da tela."""
    view = _com_o_goal(_kernel()).obter_view()

    da_lista = {item.id for grupo in listar_por_promover(view, "") for item in grupo.itens}
    da_tela = set(montar_pendencias("", view).aprendizados_por_promover)

    assert da_lista == da_tela
    assert {no_.id for no_ in aprendizados_por_promover(PROJETO, view)} <= da_lista


def test_o_aprendizado_do_goal_aparece_como_do_goal_nominal() -> None:
    """T5j.2: quem registrou é o Goal que o contém; o da sessão aparece como da Sessao."""
    view = _com_o_goal(_kernel()).obter_view()

    itens = {item.id: item for grupo in listar_por_promover(view, PROJETO) for item in grupo.itens}
    texto = "\n".join(texto_da_lista(listar_por_promover(view, PROJETO)))

    assert itens["apr-g"].registrado_por == "do Goal goal-x"
    assert itens["apr-1"].registrado_por == "da Sessao sess-a"
    assert "do Goal goal-x" in texto
    assert "dec-g" in texto


def test_sem_nada_esperando_a_lista_diz_e_nao_inventa_edge_case() -> None:
    """Caso de borda: sem pendência o texto diz que não há, e o filtro de um Projeto sem nada devolve vazio."""
    view = montar_kernel_em_memoria().obter_view()

    assert listar_por_promover(view, "") == ()
    assert "Nenhum aprendizado espera promocao" in "\n".join(texto_da_lista(()))


def test_o_retirado_na_verificacao_sai_da_lista_e_da_tela_edge_case() -> None:
    """T5o1.3: a lista e a tela (`montar_pendencias`) deixam de mostrar a proposta que a conferencia retirou."""
    kernel = _kernel()
    lote = (no("apr-falso", "Aprendizado", como_aplicar="x", retirado_na_verificacao="2"), aresta("sess-a", "apr-falso", "produz"),
            aresta("apr-falso", "dec-1", "deriva_de"))
    assert submeter(kernel, lote).sucesso
    view = kernel.obter_view()

    da_lista = {item.id for grupo in listar_por_promover(view, "") for item in grupo.itens}
    da_tela = set(montar_pendencias("", view).aprendizados_por_promover)

    assert "apr-falso" not in da_lista and "apr-falso" not in da_tela
    assert {"apr-1", "apr-2"} <= da_lista
