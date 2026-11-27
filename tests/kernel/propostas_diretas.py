"""Gesto dos testes que propõem a política de governança direto aos portões, sob o humano.

O servidor MCP só abre com o papel humano, e as ferramentas de patch e de posse
saíram dele (T4g2). Os papéis de agente e a posse da Task saíram do kernel
(T4i1): ficou só o gesto do humano que grava a política, como a tela de
Governança o faz.
"""

from typing import Any

from graphow.core.types import PapelAutor
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, PropostaPatch
from graphow.kernel.planejamento_governanca import planejar_configuracao
from graphow.kernel.write_kernel import WriteKernel


def _submeter(kernel: WriteKernel, operacoes: list[ItemPatch]) -> dict[str, Any]:
    """O lote do humano aos portões, e o recibo no formato que o teste lê."""
    dados = DadosPropostaPatch(autor="david", papel=PapelAutor.HUMANO, operacoes=operacoes, justificativa="teste")
    recibo = kernel.submeter_patch(PropostaPatch.criar(dados))
    resposta: dict[str, Any] = {"sucesso": recibo.sucesso, "mensagem": recibo.mensagem}
    if recibo.modo_de_falha is not None:
        resposta["modo_de_falha"] = recibo.modo_de_falha
    return resposta


def configurar_governanca(kernel: WriteKernel, argumentos: dict[str, Any]) -> bool:
    """O humano grava a política do escopo, como a tela de Governança faz."""
    plano = planejar_configuracao(str(argumentos["escopo"]), argumentos, kernel.obter_estado("main"))
    return bool(_submeter(kernel, list(plano))["sucesso"])
