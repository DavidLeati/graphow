"""Apoio dos testes das ferramentas do gerente: o servidor do humano sobre o kernel da bancada e os argumentos de um Goal."""

from typing import Any

from graphow.kernel.write_kernel import WriteKernel
from graphow.mcp.identidade_sessao import IdentidadeSessaoMCP
from graphow.mcp.server import GraphowMCPServer

CRITERIOS: list[dict[str, str]] = [
    {"codigo": "C1", "texto": "somar(2, 3) devolve 5", "verificacao": "teste"},
    {"codigo": "C2", "texto": "o README explica como usar somar", "verificacao": "checagem"},
]
DECISOES: list[dict[str, str]] = [
    {"texto": "so a biblioteca padrao", "motivo": "o repositorio nao tem dependencias", "tipo": "decisao"},
    {"texto": "nao mexer em verificar.py", "motivo": "e o script de verificacao do dono", "tipo": "restricao"},
]


def servidor_do_humano(kernel: WriteKernel) -> GraphowMCPServer:
    """O servidor MCP sob a sessao humana, como o `graphow mcp --papel humano` o abre."""
    return GraphowMCPServer(kernel, IdentidadeSessaoMCP.criar("david", "humano"))


def argumentos_do_goal(repositorio: str, **campos: Any) -> dict[str, Any]:
    """O `definir_goal` de um Goal novo com dois criterios, uma decisao e uma restricao."""
    base: dict[str, Any] = {
        "repositorio": repositorio,
        "titulo": "Soma",
        "descricao": "O time quer somar dois inteiros.",
        "criterios": CRITERIOS,
        "decisoes": DECISOES,
        "fora_do_escopo": ["somar decimais: ninguem pediu"],
        "em_aberto": "negativos entram?",
    }
    return {**base, **campos}
