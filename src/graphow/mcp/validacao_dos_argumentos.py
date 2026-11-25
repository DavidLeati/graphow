"""Os argumentos de uma chamada, conferidos contra o `inputSchema` da ferramenta antes do manipulador.

O servidor lia só o que cada manipulador esperava, e o campo a mais passava
calado (`origem` no lugar de `origem_id` virava um lote que o agente cria ter
gravado de outro jeito). A recusa nomeia o campo e, no campo desconhecido,
lista os aceitos. O validador é o mesmo dos schemas dos papéis do
orquestrador (orquestrador/validacao_json.py).
"""

from collections.abc import Mapping
from typing import Any

from graphow.orquestrador.validacao_json import validar_contra_esquema

RAIZ_DOS_ARGUMENTOS: str = "argumentos"


def recusa_dos_argumentos(nome_ferramenta: str, argumentos: Mapping[str, Any], esquema: Mapping[str, Any]) -> str:
    """O que está errado nos argumentos, campo a campo; vazio quando eles conferem."""
    problemas = validar_contra_esquema(dict(argumentos), esquema, RAIZ_DOS_ARGUMENTOS)
    if not problemas:
        return ""
    return f"Argumentos invalidos em '{nome_ferramenta}': " + "; ".join(problemas)
