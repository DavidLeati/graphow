"""Os nomes das dezessete ferramentas MCP que a T4g2 apagou: o log antigo as cita, e o servidor nao as conhece mais.

A lista mora em `documentacao/ambiente.py`, onde a mescla do settings.json a usa.
"""

from graphow.documentacao.ambiente import FERRAMENTAS_REMOVIDAS_DO_SERVIDOR

AS_DEZESSETE_REMOVIDAS: tuple[str, ...] = FERRAMENTAS_REMOVIDAS_DO_SERVIDOR

# Os dois comandos da CLI que a T4n1 tirou (`task-create` e `task-list`): a escrita 2.0.0 nao os serve.
OS_DOIS_COMANDOS_REMOVIDOS: tuple[str, ...] = ("task-create", "task-list")
