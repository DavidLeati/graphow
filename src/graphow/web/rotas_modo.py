"""As rotas HTTP do modo, fora do roteador para ele continuar do tamanho de um roteador.

Como as de memória, recebem o próprio manipulador. A leitura lista todos os
Projetos em `/api/modos`; a escrita tem o id no caminho
(`/api/projetos/<id>/modo`), que o despacho por caminho exato do roteador não
alcança.
"""

from collections.abc import Mapping
from http import HTTPStatus
import re
from typing import Any, Protocol
import urllib.parse

from graphow.web.conversao_requisicoes import extrair_ramo
from graphow.web.dto import RequisicaoModo
from graphow.web.rest_modo_controller import ModoWebController

CAMINHO_DA_LEITURA: str = "/api/modos"
ROTA_DO_PROJETO: re.Pattern[str] = re.compile(r"^/api/projetos/([^/]+)/modo$")
CAMPOS_DA_ESCRITA: frozenset[str] = frozenset({"modo", "ramo_id"})
RAMO_PADRAO: str = "main"


class ManipuladorComModo(Protocol):
    """O que estas rotas usam do manipulador HTTP: o servidor, o corpo e as respostas padrão."""

    server: Any

    def _responder_json(self, conteudo: Mapping[str, Any], status: HTTPStatus) -> None:
        """Envia a resposta JSON com o status informado."""

    def _ler_payload_json(self) -> dict[str, Any]:
        """Lê o corpo da requisição e o desserializa em dicionário."""

    def _recusar_identidade_declarada(self, payload: Mapping[str, Any]) -> bool:
        """Recusa o corpo que tenta declarar autor ou papel; True quando recusou."""


def tratar_get_modo(manipulador: ManipuladorComModo, caminho: str, params: Mapping[str, list[str]]) -> bool:
    """Atende a leitura do modo; False quando o caminho não é dela."""
    if caminho != CAMINHO_DA_LEITURA:
        return False
    controlador: ModoWebController = manipulador.server.modo_ctrl
    resposta = controlador.obter(params.get("ramo", [RAMO_PADRAO])[0])
    manipulador._responder_json(resposta.corpo, resposta.status)
    return True


def tratar_put_modo(manipulador: ManipuladorComModo, caminho: str) -> bool:
    """Atende a escrita do modo do Projeto; False quando o caminho não é dela."""
    correspondencia = ROTA_DO_PROJETO.match(caminho)
    if not correspondencia:
        return False
    payload = manipulador._ler_payload_json()
    if _recusou_o_corpo(manipulador, payload):
        return True
    requisicao = RequisicaoModo(modo=payload.get("modo"), ramo_id=extrair_ramo(payload))
    controlador: ModoWebController = manipulador.server.modo_ctrl
    resposta = controlador.gravar(urllib.parse.unquote(correspondencia.group(1)), requisicao)
    manipulador._responder_json(resposta.corpo, resposta.status)
    return True


def _recusou_o_corpo(manipulador: ManipuladorComModo, payload: Any) -> bool:
    """Responde 400 e devolve True quando o corpo não é objeto, declara identidade ou traz campo desconhecido."""
    if not isinstance(payload, Mapping):
        return _responder_recusa(manipulador, ["O corpo deve ser um objeto JSON"])
    if manipulador._recusar_identidade_declarada(payload):
        return True
    desconhecidos = sorted(set(payload) - CAMPOS_DA_ESCRITA)
    problemas = [f"campo desconhecido {campo!r}: use {', '.join(sorted(CAMPOS_DA_ESCRITA))}" for campo in desconhecidos]
    return bool(problemas) and _responder_recusa(manipulador, problemas)


def _responder_recusa(manipulador: ManipuladorComModo, problemas: list[str]) -> bool:
    """Envia o 400 com cada problema do corpo; sempre True, para o chamador encerrar."""
    corpo = {"sucesso": False, "mensagem": "Corpo invalido: " + "; ".join(problemas), "problemas": problemas}
    manipulador._responder_json(corpo, HTTPStatus.BAD_REQUEST)
    return True
