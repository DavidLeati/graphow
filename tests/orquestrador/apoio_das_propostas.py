"""Apoio dos testes das propostas de aprendizado da verificacao final (T5c): as ids, a proposta e o que o grafo guarda dela."""

from typing import Any

from graphow.core.types import TipoAresta, TipoNo
from graphow.orquestrador.contexto_do_laco import OpcoesDoLaco
from graphow.orquestrador.leitura_do_goal import EstadoDoGoal, ler_estado

from tests.orquestrador.apoio_laco import Bancada

AUTONOMO: OpcoesDoLaco = OpcoesDoLaco(modo="autonomo")
COMMIT: str = "art-task-soma-f1-t1"
PRIMEIRA: str = "ver-goal-soma-1"
APR_1: str = "apr-goal-soma-v1-1"
APR_2: str = "apr-goal-soma-v1-2"


def proposta(afirmacao: str, origem: str) -> dict[str, str]:
    """Uma proposta de aprendizado como o verificador a devolve."""
    return {"afirmacao": afirmacao, "como_aplicar": "confira antes de gravar", "origem": origem}


def com(resposta: dict[str, Any], **campos: Any) -> dict[str, Any]:
    """A resposta do verificador com os campos a mais na saida."""
    return {**resposta, "saida": {**resposta["saida"], **campos}}


def estado_do_goal(bancada: Bancada) -> EstadoDoGoal:
    """O estado do Goal da bancada."""
    estado = ler_estado(bancada.kernel.obter_view(), "goal-soma")
    assert estado is not None
    return estado


def origens_de(bancada: Bancada, id_aprendizado: str) -> set[str]:
    """Os nos de que o aprendizado deriva."""
    return {a.destino_id for a in bancada.kernel.obter_view().obter_arestas_saida(id_aprendizado, TipoAresta.DERIVA_DE)}


def ids_dos_aprendizados(bancada: Bancada) -> list[str]:
    """Os ids dos Aprendizados do grafo, em ordem de criacao."""
    return [no.id for no in sorted(bancada.kernel.obter_view().listar_nos_por_tipo(TipoNo.APRENDIZADO), key=lambda no: no.ordem.seq_criacao)]
