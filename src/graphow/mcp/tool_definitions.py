"""As doze ferramentas MCP do graphow, todas com o schema completo que o servidor confere.

As oito do gerente e do humano estão em `definicoes_do_gerente_e_do_humano.py`
e as quatro da memória (registrar evidência e aprendizado, condensar a sessão e
promover) em `definicoes_da_memoria.py`.
"""

from typing import Any

from graphow.mcp.definicoes_da_memoria import DEFINICOES_DA_MEMORIA
from graphow.mcp.definicoes_do_gerente_e_do_humano import DEFINICOES_DO_GERENTE_E_DO_HUMANO

DEFINICOES_FERRAMENTAS_MCP: list[dict[str, Any]] = [*DEFINICOES_DO_GERENTE_E_DO_HUMANO, *DEFINICOES_DA_MEMORIA]
