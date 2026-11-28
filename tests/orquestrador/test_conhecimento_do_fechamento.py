"""T5i.7: o arquivo do fechamento usa a funcao da T5d para o que o Goal promove, e tira o que as propostas absorvem."""

import pytest

from graphow.orquestrador import commit_do_conhecimento, modelo_do_goal as m
from graphow.orquestrador.commit_do_conhecimento import conhecimento_do_fechamento
from graphow.orquestrador.promocao_do_goal import aprendizados_a_promover

from tests.kernel.lotes_sob_o_projeto import aresta, no, submeter
from tests.notas.cenario_de_conhecimento import PROJETO, kernel_do_cenario, substitui

GOAL: str = "goal-x"
PROPOSTA: str = "apr-proposta"
ABSORVIDO: str = "apr-1"


def _kernel_com_a_proposta_que_substitui():
    """O cenario da T5h (vigentes apr-1, apr-2 e apr-3 no Projeto) com um Goal dele e uma proposta que substitui o apr-1."""
    kernel = kernel_do_cenario()
    recibo = submeter(kernel, (
        no(GOAL, "Goal", descricao="melhorar"),
        aresta(PROJETO, GOAL, "contem"),
        no(PROPOSTA, "Aprendizado", como_aplicar="aplique a proposta"),
        aresta(GOAL, PROPOSTA, "contem"),
        aresta(PROPOSTA, "dec-1", "deriva_de"),
        *substitui(PROPOSTA, ABSORVIDO),
    ))
    assert recibo.sucesso, recibo.mensagem
    return kernel


def test_no_autonomo_a_proposta_entra_e_o_vigente_que_ela_absorve_sai_nominal() -> None:
    """T5i.7: com `substitui` no grafo montado direto, o arquivo traz a proposta, os outros vigentes e nao o absorvido."""
    view = _kernel_com_a_proposta_que_substitui().obter_view()

    conhecimento = conhecimento_do_fechamento(view, GOAL, m.MODO_AUTONOMO)

    assert conhecimento is not None
    assert f"## {PROPOSTA}\n" in conhecimento.texto and f"## {ABSORVIDO}\n" not in conhecimento.texto
    assert "## apr-2\n" in conhecimento.texto and "## apr-3\n" in conhecimento.texto and conhecimento.entradas == 3


def test_no_supervisionado_nada_entra_a_mais_nominal() -> None:
    """T5i.7: a promocao e do dono, na tela: o arquivo so leva o que ja vale, com o absorvido ainda la."""
    view = _kernel_com_a_proposta_que_substitui().obter_view()

    conhecimento = conhecimento_do_fechamento(view, GOAL, m.MODO_SUPERVISIONADO)

    assert conhecimento is not None
    assert f"## {PROPOSTA}\n" not in conhecimento.texto and f"## {ABSORVIDO}\n" in conhecimento.texto and conhecimento.entradas == 3


def test_o_que_entra_a_mais_vem_da_funcao_do_fechamento_da_t5d_nominal(monkeypatch: pytest.MonkeyPatch) -> None:
    """T5i.7: o calculo chama `aprendizados_a_promover`, a mesma funcao que escolhe as operacoes do lote que fecha o Goal."""
    view = _kernel_com_a_proposta_que_substitui().obter_view()
    chamadas: list[tuple[str, str]] = []

    def espiar(view_lida, id_goal, modo):  # type: ignore[no-untyped-def]
        chamadas.append((id_goal, modo))
        return aprendizados_a_promover(view_lida, id_goal, modo)

    monkeypatch.setattr(commit_do_conhecimento, "aprendizados_a_promover", espiar)

    conhecimento_do_fechamento(view, GOAL, m.MODO_AUTONOMO)

    assert chamadas == [(GOAL, m.MODO_AUTONOMO)]


def test_o_goal_que_o_grafo_nao_tem_nao_tem_arquivo_edge_case() -> None:
    """Caso de borda: sem Projeto acima do Goal nao ha para onde promover, e o laco nao gera arquivo."""
    view = kernel_do_cenario().obter_view()

    assert conhecimento_do_fechamento(view, "goal-que-nao-existe", m.MODO_AUTONOMO) is None
