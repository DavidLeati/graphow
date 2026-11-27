"""Apoio dos testes de registro da sessao: o servidor do humano sobre um banco vazio e as evidencias de exemplo."""

from typing import Any

from graphow.core.models import NoGrafo
from graphow.core.types import TipoNo
from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.kernel.write_kernel import WriteKernel
from graphow.mcp.identidade_sessao import IdentidadeSessaoMCP
from graphow.mcp.server import GraphowMCPServer

COMMIT: str = "c0ffee0000000000000000000000000000000000"
EVIDENCIA_DE_ARQUIVO: dict[str, Any] = {
    "afirmacao": "somar devolve a soma",
    "arquivo": "src/soma.py",
    "linhas": "1-2",
    "trecho": "def somar(a, b):\n    return a + b",
    "commit": COMMIT,
}
EVIDENCIA_DE_FONTE: dict[str, Any] = {
    "afirmacao": "a diretoria pediu a soma",
    "fonte": "ata de 12/11 com a diretoria",
    "trecho": "vamos somar dois inteiros",
}


def banco_vazio(papel: str = "humano") -> tuple[GraphowMCPServer, WriteKernel]:
    """O servidor MCP sob o papel, sobre um kernel sem nenhum no."""
    kernel = montar_kernel_em_memoria()
    return GraphowMCPServer(kernel, IdentidadeSessaoMCP.criar("david", papel)), kernel


def nos_do_tipo(kernel: WriteKernel, tipo: TipoNo) -> list[NoGrafo]:
    """Os nos do tipo no ramo principal."""
    return list(kernel.obter_view().listar_nos_por_tipo(tipo))


def total_de_nos(kernel: WriteKernel) -> int:
    """Quantos nos o grafo tem."""
    return len(kernel.obter_estado("main").nos)
