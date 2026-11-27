"""T4j1.4: os portões humanos que o kernel impõe, um teste com nome próprio cada, e iguais no modo autônomo.

Dos quatro portões de `fase-4.md`, o kernel guarda três: a aprovação do plano e dos testes, a resposta a dúvida e a escrita
sobre Decisão e Critério do humano. A integração na base é do laço (tests/orquestrador/test_portoes_humanos.py). O Goal
destes testes é conduzido no autônomo, porque nenhum desses portões se abre com o modo.
"""

import pytest

from graphow.core.falhas import ModoFalhaMAST
from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.kernel.write_kernel import WriteKernel

from tests.kernel.test_papel_do_orquestrador import (
    ORQUESTRADOR,
    _adocao,
    _aresta,
    _kernel_com_goal_e_fatias,
    _kernel_com_nos_do_humano,
    _no,
    _produzido,
    _propriedade,
    _submeter,
)

HUMANO: PapelAutor = PapelAutor.HUMANO
RECUSA: str = ModoFalhaMAST.VIOLACAO_PERMISSAO_PAPEL.value
APROVACAO: dict[str, str] = {"papel": "humano", "por": "david", "documento": "abc123"}


def _goal_autonomo_com_o_humano() -> WriteKernel:
    """O Goal do gerente, com a Decision e o Criterio que o humano gravou, adotado e conduzido no modo autônomo."""
    kernel = _kernel_com_nos_do_humano()
    criterio = {"codigo": "C1", "texto": "somar", "verificacao": "teste", "estado": "pendente"}
    humano = [_no("crit-c", TipoNo.CRITERIO, criterio), _aresta("sess-h", "crit-c", TipoAresta.PRODUZ), _aresta("crit-c", "goal", TipoAresta.ESCOPA)]
    assert _submeter(kernel, humano, HUMANO).sucesso
    adocao = _submeter(kernel, _adocao())
    assert adocao.sucesso, adocao.mensagem
    return kernel


def test_portao_da_aprovacao_do_plano_e_dos_testes_so_o_humano_grava_nominal() -> None:
    """O orquestrador do Goal autônomo não escreve a aprovação do plano; o humano a escreve."""
    kernel = _kernel_com_goal_e_fatias()

    do_laco = _submeter(kernel, [_propriedade("goal", "aprovacao_do_plano", {**APROVACAO, "papel": "orquestrador"})])
    do_humano = _submeter(kernel, [_propriedade("goal", "aprovacao_do_plano", APROVACAO)], HUMANO)

    assert not do_laco.sucesso and do_laco.modo_de_falha == RECUSA and "aprovacao_do_plano" in do_laco.mensagem
    assert do_humano.sucesso, do_humano.mensagem


def test_portao_da_resposta_a_duvida_e_sempre_humana_nominal() -> None:
    """A dúvida que o laço abriu só se encerra pelo humano: o orquestrador não a responde nem a descarta, no autônomo também."""
    kernel = _kernel_com_goal_e_fatias()
    abertura = _submeter(kernel, [*_produzido("q-1", TipoNo.QUESTION, {"status": "aberta"}), _aresta("q-1", "f1", TipoAresta.BLOQUEIA)])

    respondida = _submeter(kernel, [_propriedade("q-1", "status", "respondida")])
    descartada = _submeter(kernel, [_propriedade("q-1", "status", "descartada")])
    do_executor = _submeter(kernel, [_propriedade("q-1", "status", "respondida")], PapelAutor.EXECUTOR)
    do_humano = _submeter(kernel, [_propriedade("q-1", "status", "respondida")], HUMANO)

    assert abertura.sucesso, abertura.mensagem
    assert not respondida.sucesso and not descartada.sucesso and not do_executor.sucesso
    assert respondida.modo_de_falha == descartada.modo_de_falha == RECUSA
    assert do_humano.sucesso, do_humano.mensagem


def test_portao_da_escrita_sobre_a_decisao_do_humano_nominal() -> None:
    """O orquestrador do Goal autônomo não reescreve a Decision do humano nem liga outra ao Goal; o humano o faz."""
    kernel = _goal_autonomo_com_o_humano()
    reescritas = [_propriedade("dec-h", "motivo", "outro motivo"), _aresta("dec-h", "goal", TipoAresta.ORIENTA)]

    recusas = [_submeter(kernel, [escrita]) for escrita in reescritas]
    do_humano = _submeter(kernel, [_propriedade("dec-h", "motivo", "motivo revisto")], HUMANO)

    assert all(not recibo.sucesso and recibo.modo_de_falha == RECUSA for recibo in recusas)
    assert do_humano.sucesso, do_humano.mensagem


def test_portao_da_escrita_sobre_o_criterio_do_humano_nominal() -> None:
    """O orquestrador do Goal autônomo não reescreve o texto do Critério do humano, mas grava o estado dele, que é derivado."""
    kernel = _goal_autonomo_com_o_humano()

    texto = _submeter(kernel, [_propriedade("crit-c", "texto", "somar tudo")])
    verificacao = _submeter(kernel, [_propriedade("crit-c", "verificacao", "checagem")])
    estado = _submeter(kernel, [_propriedade("crit-c", "estado", "atende")])
    do_humano = _submeter(kernel, [_propriedade("crit-c", "texto", "somar dois numeros")], HUMANO)

    assert not texto.sucesso and not verificacao.sucesso
    assert texto.modo_de_falha == verificacao.modo_de_falha == RECUSA
    assert estado.sucesso, estado.mensagem
    assert do_humano.sucesso, do_humano.mensagem


@pytest.mark.parametrize("papel", [PapelAutor.EXECUTOR, ORQUESTRADOR])
def test_criterio_do_humano_nao_se_remove_edge_case(papel: PapelAutor) -> None:
    """Caso de borda: nem o orquestrador do autônomo nem um agente apagam o Critério do humano."""
    from graphow.kernel.patch_models import ItemPatch, OperacaoPatch

    kernel = _goal_autonomo_com_o_humano()

    recibo = _submeter(kernel, [ItemPatch(OperacaoPatch.REMOVE, "/nos/crit-c")], papel)

    assert not recibo.sucesso
    assert kernel.obter_view().obter_no("crit-c") is not None
