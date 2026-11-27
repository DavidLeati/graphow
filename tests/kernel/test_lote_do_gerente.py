"""O lote que a skill graphow-gerente manda gravar passa pelos quatro portões.

A skill ensina, em prosa, a forma da definição de uma demanda: o Goal sob o
Projeto, o Criterio que o escopa, a Decision que o orienta e a Evidence que a
justifica, os três pendurados no Goal. Se um portão passar a recusar essa
forma, a skill ensinaria a gravar o que o kernel não aceita; este teste avisa
antes.
"""

from graphow.core.types import PapelAutor
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, PropostaPatch
from graphow.kernel.write_kernel import WriteKernel
from tests.apoio_do_livro import aresta, kernel_com, lote_do_goal, lote_do_projeto, lote_sob_o_goal


def _kernel_com_projeto() -> WriteKernel:
    """O Projeto em que o gerente grava a definição."""
    return kernel_com(lote_do_projeto())


def _definicao_da_demanda(*, trecho: bool = True) -> tuple[ItemPatch, ...]:
    """Goal, Criterio, Decision e Evidence como a skill descreve, num lote só."""
    goal = {"descricao": "Validar o e-mail do cliente", "em_aberto": [], "fora_do_escopo": []}
    fonte = {"fonte": "chamado 75666", "local": "interacao de 04/09"}
    if trecho:
        fonte["trecho"] = "campo E-mail NF-e preenchido com caracteres especiais"
    return (
        *lote_do_goal(**goal),
        *lote_sob_o_goal("criterio", "Criterio", codigo="C1", texto="e-mail invalido nao grava", verificacao="teste"),
        aresta("criterio", "goal", "escopa"),
        *lote_sob_o_goal("decisao", "Decision", motivo="remover grava um valor valido e errado"),
        aresta("decisao", "goal", "orienta"),
        *lote_sob_o_goal("evidencia", "Evidence", **fonte),
        aresta("evidencia", "decisao", "justifica"),
    )


def test_definicao_da_demanda_passa_como_humano_nominal() -> None:
    """O gerente grava pela conexão humana, e a definição inteira entra num lote."""
    kernel = _kernel_com_projeto()
    dados = DadosPropostaPatch(autor="humano", papel=PapelAutor.HUMANO, operacoes=_definicao_da_demanda())

    resultado = kernel.submeter_patch(PropostaPatch.criar(dados))

    assert resultado.sucesso is True, resultado
    estado = kernel.obter_estado()
    assert estado.nos["criterio"].propriedades["texto"] == "e-mail invalido nao grava"
    assert {"escopa-criterio-goal", "orienta-decisao-goal", "justifica-evidencia-decisao"} <= set(estado.arestas)


def test_evidencia_com_local_sem_trecho_derruba_a_definicao_edge_case() -> None:
    """Caso de borda: a Evidence que aponta o local na fonte sem o trecho literal não ganha autoridade de fato."""
    kernel = _kernel_com_projeto()
    dados = DadosPropostaPatch(autor="humano", papel=PapelAutor.HUMANO, operacoes=_definicao_da_demanda(trecho=False))

    resultado = kernel.submeter_patch(PropostaPatch.criar(dados))

    assert resultado.sucesso is False
    assert "goal" not in kernel.obter_estado().nos


def test_definicao_da_demanda_e_recusada_ao_planejador_edge_case() -> None:
    """Caso de borda: o mesmo lote vindo de um agente cai, porque o Goal e a Decision seguem do humano."""
    kernel = _kernel_com_projeto()
    dados = DadosPropostaPatch(autor="condutor", papel=PapelAutor.PLANEJADOR, operacoes=_definicao_da_demanda())

    resultado = kernel.submeter_patch(PropostaPatch.criar(dados))

    assert resultado.sucesso is False
    assert "goal" not in kernel.obter_estado().nos
