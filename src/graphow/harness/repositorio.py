"""Do diretório de trabalho ao nome do projeto: o repositório é a unidade natural da memória.

O hook do ambiente roda dentro de uma pasta, e essa pasta diz em que projeto a
sessão aconteceu. A resolução da raiz do repositório (o worktree segue o
repositório principal; sem git, a própria pasta) mora em `core.repositorio`,
porque o orquestrador e o MCP a usam também.
"""

from pathlib import Path

from graphow.core.repositorio import NOME_DE_PROJETO_RESERVA, localizar_raiz_do_repositorio, nome_da_raiz

__all__ = ["NOME_DE_PROJETO_RESERVA", "localizar_raiz_do_repositorio", "nome_do_projeto"]


def nome_do_projeto(caminho: Path) -> str:
    """O nome da pasta do repositório, que é o nome natural do projeto."""
    return nome_da_raiz(localizar_raiz_do_repositorio(caminho))
