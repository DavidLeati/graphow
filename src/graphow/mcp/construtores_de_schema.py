"""Construtores do schema das ferramentas MCP de schema completo: tipo e descrição em cada propriedade.

Todo objeto é fechado (`additionalProperties: false`): o servidor confere os
argumentos contra o `inputSchema` antes do manipulador, e o campo a mais volta
recusado com o nome dele e a lista dos aceitos (mcp/validacao_dos_argumentos.py).
"""

from collections.abc import Mapping
from typing import Any

Definicao = dict[str, Any]


def texto(descricao: str) -> dict[str, Any]:
    """Propriedade de texto livre."""
    return {"type": "string", "description": descricao}


def texto_cheio(descricao: str) -> dict[str, Any]:
    """Texto que nao pode ser vazio nem so espacos (o validador confere o `minLength` sem as pontas)."""
    return {"type": "string", "minLength": 1, "description": descricao}


def inteiro(descricao: str) -> dict[str, Any]:
    """Propriedade inteira."""
    return {"type": "integer", "description": descricao}


def escolha(valores: tuple[str, ...], descricao: str) -> dict[str, Any]:
    """Propriedade de texto que so aceita um dos valores."""
    return {"type": "string", "enum": list(valores), "description": descricao}


def lista(item: Mapping[str, Any], descricao: str) -> dict[str, Any]:
    """Propriedade de lista, com o schema de cada item."""
    return {"type": "array", "items": dict(item), "description": descricao}


def objeto(propriedades: Mapping[str, Any], obrigatorias: tuple[str, ...] = ()) -> dict[str, Any]:
    """Objeto fechado: so as propriedades declaradas, e as obrigatorias presentes."""
    return {"type": "object", "additionalProperties": False, "required": list(obrigatorias), "properties": dict(propriedades)}


def ferramenta(nome: str, descricao: str, propriedades: Mapping[str, Any], *, obrigatorias: tuple[str, ...] = ()) -> Definicao:
    """A definicao MCP de uma ferramenta: nome, descricao e o `inputSchema` fechado."""
    return {"name": nome, "description": descricao, "inputSchema": objeto(propriedades, obrigatorias)}
