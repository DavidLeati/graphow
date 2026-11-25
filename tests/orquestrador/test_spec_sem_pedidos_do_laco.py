"""A spec do Goal do gerente não junta o que o laço grava sob o Goal: o pedido do humano e a decisão do agente."""

from collections.abc import Iterator
import copy
from contextlib import contextmanager
from pathlib import Path

import pytest

from graphow.orquestrador.contexto_do_laco import MotivoDaParada, OpcoesDoLaco
from graphow.orquestrador.decisoes_do_agente import operacoes_das_decisoes
from graphow.orquestrador.laco import Orquestrador
from graphow.orquestrador.livro_razao import LivroRazaoDoGoal
from graphow.orquestrador.pedidos_do_humano import PEDIDO_RECUSAR_PLANO, NovoPedido
from graphow.orquestrador.spec_do_goal import montar_spec_do_goal
from graphow.kernel.write_kernel import WriteKernel

from tests.orquestrador.apoio_laco import PLANO, Bancada, autor_de_aceite, montar_bancada, roteiro_completo
from tests.orquestrador.test_adocao_sem_sessao import _goal_do_gerente_na_forma_nova, _kernel_com_o_gerente_dos_eventos_da_t4c

FORMAS: tuple[str, str] = ("nova", "t4c")


@contextmanager
def _goal_no_portao(tmp_path: Path, forma: str, *, plano_a_mais: bool) -> Iterator[tuple[Bancada, WriteKernel, Orquestrador]]:
    """O Goal `goal-calc` do gerente (na forma nova ou nos eventos da T4c), adotado e parado no portão do plano."""
    roteiro = roteiro_completo()
    if plano_a_mais:
        # Sobram respostas para o planejador tentar de novo: a mensagem que sobe é a da conferência, não a do roteiro vazio.
        roteiro["planejador"] += [{"saida": copy.deepcopy(PLANO), "custo": 0.4} for _ in range(3)]
        roteiro["aceite"].append(autor_de_aceite())
    bancada = montar_bancada(tmp_path, roteiro)
    store = None
    kernel = bancada.kernel
    if forma == "t4c":
        store, kernel = _kernel_com_o_gerente_dos_eventos_da_t4c(tmp_path)
    else:
        _goal_do_gerente_na_forma_nova(kernel)
    try:
        orquestrador = bancada.orquestrador(kernel=kernel)
        assert orquestrador.rodar("goal-calc", OpcoesDoLaco(), bancada.repositorio).motivo == MotivoDaParada.AGUARDANDO_APROVACAO
        yield bancada, kernel, orquestrador
    finally:
        if store is not None:
            store.fechar()


def _grava_o_que_o_laco_grava(kernel: WriteKernel, orquestrador: Orquestrador) -> None:
    """O pedido de recusar o plano (humano) e uma decisão do agente (orquestrador), os dois contidos no Goal."""
    orquestrador.pedir("goal-calc", NovoPedido(PEDIDO_RECUSAR_PLANO, "o README fica para outro Goal", "david"))
    livro = LivroRazaoDoGoal(kernel, "goal-calc")
    decisoes = [{"questao": "inteiros ou decimais?", "decisao": "so inteiros", "motivo": "a spec diz inteiros"}]
    livro.gravar(operacoes_das_decisoes(livro, "task-calc-f1", 1, decisoes=decisoes), "decisao do agente")


@pytest.mark.parametrize("forma", FORMAS)
def test_spec_nao_traz_o_pedido_do_humano_nem_a_decisao_do_agente_nominal(tmp_path: Path, forma: str) -> None:
    """O pedido `recusar_plano` e a Decision do agente pendem do Goal por `contem` e não são decisão do humano na spec."""
    with _goal_no_portao(tmp_path, forma, plano_a_mais=False) as (_, kernel, orquestrador):
        _grava_o_que_o_laco_grava(kernel, orquestrador)
        view = kernel.obter_view()
        assert view.contem_no("pedido-goal-calc-1") and view.contem_no("dec-agente-task-calc-f1-t1-1")

        spec = montar_spec_do_goal(view, "goal-calc")

        assert spec.fixados.decisoes == ("D1",), spec.texto
        assert "O humano pede" not in spec.texto and "so inteiros" not in spec.texto and "pedido-goal-calc-1" not in spec.nos_fixados.values()


@pytest.mark.parametrize("forma", FORMAS)
def test_recusar_o_plano_do_goal_do_gerente_replaneja_e_passa_da_conferencia_nominal(tmp_path: Path, forma: str) -> None:
    """`--recusar-plano` no Goal do gerente: o plano novo confere com as decisões fixadas e volta ao portão."""
    with _goal_no_portao(tmp_path, forma, plano_a_mais=True) as (bancada, kernel, orquestrador):
        _grava_o_que_o_laco_grava(kernel, orquestrador)

        parada = orquestrador.rodar("goal-calc", OpcoesDoLaco())

        assert "nao conferiu" not in parada.mensagem, parada.mensagem
        assert parada.motivo == MotivoDaParada.AGUARDANDO_APROVACAO, parada.mensagem
        assert len(bancada.chamadas("planejador")) == 2
