"""T4g2.2: as dezessete ferramentas que sairam do servidor MCP sao desconhecidas para ele."""

import pytest

from tests.compat.ferramentas_removidas import AS_DEZESSETE_REMOVIDAS
from tests.mcp.apoio_memoria_da_sessao import banco_vazio


@pytest.mark.parametrize("nome", AS_DEZESSETE_REMOVIDAS)
def test_as_dezessete_removidas_sao_desconhecidas_edge_case(nome: str) -> None:
    """T4g2.2: chamar uma das que sairam devolve a recusa de ferramenta desconhecida."""
    servidor, _ = banco_vazio()

    resposta = servidor.executar_ferramenta(nome, {})

    assert resposta["sucesso"] is False
    assert "Ferramenta desconhecida" in resposta["erro"]
