"""T4f4 (achado 3 da T4f3): a propriedade reservada de um nó criado no mesmo lote, por outra operação, também é recusada."""

from collections.abc import Sequence
from typing import Any

import pytest

from graphow.core.falhas import ModoFalhaMAST
from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.kernel.papel_do_orquestrador import validar_escrita_do_orquestrador
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch, ResultadoValidacao

CONDUCAO: dict[str, Any] = {"orquestracao": {"modo": "autonomo"}}


def _no(id_no: str, tipo: TipoNo, propriedades: dict[str, Any] | None = None) -> ItemPatch:
    """A criação de um nó."""
    return ItemPatch(OperacaoPatch.ADD, f"/nos/{id_no}", {"id": id_no, "tipo": tipo.value, "rotulo": id_no, "propriedades": propriedades or {}})


def _aresta(origem: str, destino: str, tipo: TipoAresta) -> ItemPatch:
    """A criação de uma aresta."""
    id_aresta = f"{tipo.value}-{origem}-{destino}"
    return ItemPatch(OperacaoPatch.ADD, f"/arestas/{id_aresta}", {"id": id_aresta, "origem_id": origem, "destino_id": destino, "tipo": tipo.value})


def _escrita(operacao: OperacaoPatch, id_no: str, chave: str, valor: object) -> ItemPatch:
    """A escrita de uma propriedade do nó."""
    return ItemPatch(operacao, f"/nos/{id_no}/propriedades/{chave}", valor)


def _contrato(operacoes: Sequence[ItemPatch]) -> ResultadoValidacao:
    """O veredito do contrato do orquestrador sobre o lote, num grafo vazio."""
    dados = DadosPropostaPatch(autor="graphow-orquestrar", papel=PapelAutor.ORQUESTRADOR, operacoes=tuple(operacoes),
                               justificativa="teste", goal_conduzido="goal")
    return validar_escrita_do_orquestrador(PropostaPatch.criar(dados), montar_kernel_em_memoria().obter_estado())


ABERTURA: list[ItemPatch] = [_no("proj", TipoNo.PROJETO), _no("goal", TipoNo.GOAL, CONDUCAO), _aresta("proj", "goal", TipoAresta.CONTEM)]


@pytest.mark.parametrize(
    ("operacoes", "trecho"),
    [
        pytest.param([*ABERTURA, _escrita(OperacaoPatch.ADD, "goal", "aprovacao_do_plano", {"papel": "humano"})], "aprovacao_do_plano", id="goal-criado-com-aprovacao"),
        pytest.param([*ABERTURA, _escrita(OperacaoPatch.REPLACE, "goal", "aprovacao_do_plano", {"papel": "humano"})], "aprovacao_do_plano", id="goal-criado-troca-aprovacao"),
        pytest.param(
            [*ABERTURA, _no("q", TipoNo.QUESTION, {"status": "aberta"}), _aresta("goal", "q", TipoAresta.CONTEM),
             _escrita(OperacaoPatch.REPLACE, "q", "status", "respondida")], "responder", id="question-criada-e-encerrada",
        ),
    ],
)
def test_propriedade_reservada_de_no_criado_no_lote_e_recusada_edge_case(operacoes: list[ItemPatch], trecho: str) -> None:
    """A reserva do humano vale também para o nó que o próprio lote criou, quando a propriedade vem em outra operação."""
    resultado = _contrato(operacoes)

    assert not resultado.aprovado, "o contrato aceitou o lote"
    assert resultado.modo == ModoFalhaMAST.VIOLACAO_PERMISSAO_PAPEL and trecho in (resultado.mensagem_erro or ""), resultado.mensagem_erro


def test_propriedade_comum_de_no_criado_no_lote_segue_aceita_nominal() -> None:
    """O laço grava propriedades comuns do nó que acabou de criar, no mesmo lote, e o contrato as aceita."""
    resultado = _contrato([*ABERTURA, _escrita(OperacaoPatch.REPLACE, "goal", "status", "em_andamento")])

    assert resultado.aprovado, resultado.mensagem_erro
