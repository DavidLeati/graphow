"""Gesto dos testes que propõem a política de governança direto aos portões, sob o humano.

O servidor MCP só abre com o papel humano, e as ferramentas de patch e de posse
saíram dele (T4g2). Os papéis de agente e a posse da Task saíram do kernel
(T4i1): ficou só o gesto do humano que grava a política, como a tela de
Governança o fazia.
"""

from typing import Any

from graphow.core.governanca import ID_GOVERNANCA_GLOBAL
from graphow.core.types import PapelAutor, TipoNo
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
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
    """O humano grava a política global (`preset` e `personalizada`), no nó que a guarda."""
    configuracao = {chave: valor for chave, valor in argumentos.items() if chave in ("preset", "personalizada")}
    if ID_GOVERNANCA_GLOBAL not in kernel.obter_estado("main").nos:
        no = {"id": ID_GOVERNANCA_GLOBAL, "tipo": TipoNo.GOVERNANCA.value, "rotulo": "Governanca global", "propriedades": configuracao}
        plano = [ItemPatch(op=OperacaoPatch.ADD, path=f"/nos/{ID_GOVERNANCA_GLOBAL}", value=no)]
    else:
        plano = [
            ItemPatch(op=OperacaoPatch.REPLACE, path=f"/nos/{ID_GOVERNANCA_GLOBAL}/propriedades/{chave}", value=valor)
            for chave, valor in configuracao.items()
        ]
    return bool(_submeter(kernel, plano)["sucesso"])
