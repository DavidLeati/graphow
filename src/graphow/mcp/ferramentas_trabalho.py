"""Ferramenta MCP da camada de trabalho que ficou: responder a dúvida que a pessoa tem aberta."""

from collections.abc import Callable, Mapping
from typing import Any

from graphow.core.types import StatusQuestion
from graphow.mcp.construcao_operacoes import montar_operacao_definir_propriedade
from graphow.mcp.submissao import (
    ContextoFerramentaMCP,
    PedidoSubmissaoMCP,
    SubmissorPatchMCP,
    extrair_ramo,
)


class FerramentasTrabalho:
    """A resposta da pessoa a uma Question: ela destrava o que a dúvida bloqueava."""

    def __init__(self, contexto: ContextoFerramentaMCP) -> None:
        self._contexto: ContextoFerramentaMCP = contexto
        self._submissor: SubmissorPatchMCP = SubmissorPatchMCP(contexto)

    def obter_manipuladores(self) -> Mapping[str, Callable[[Mapping[str, Any]], dict[str, Any]]]:
        """Mapeia o nome da ferramenta de trabalho ao seu executor."""
        return {"responder_questao": self.responder_questao}

    def responder_questao(self, argumentos: Mapping[str, Any]) -> dict[str, Any]:
        """Registra a resposta da pessoa e destrava o que a Question bloqueava."""
        id_questao = str(argumentos["id_questao"])
        resposta = str(argumentos["resposta"])
        operacoes = (
            montar_operacao_definir_propriedade(id_questao, "status", StatusQuestion.RESPONDIDA.value),
            montar_operacao_definir_propriedade(id_questao, "resposta", resposta),
            montar_operacao_definir_propriedade(id_questao, "respondida_por", self._contexto.identidade.autor),
            montar_operacao_definir_propriedade(
                id_questao, "respondida_por_papel", self._contexto.identidade.papel.value
            ),
        )
        pedido = PedidoSubmissaoMCP(
            operacoes=operacoes,
            justificativa=f"Resposta a questao: {resposta}",
            ramo_id=extrair_ramo(dict(argumentos)),
            identificadores_criados={"id_questao": id_questao},
        )
        return self._submissor.submeter_e_relatar(pedido)
