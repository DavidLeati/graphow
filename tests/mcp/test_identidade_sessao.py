"""Testes unitários para a identidade fixada por sessão MCP: só o humano abre sessão."""

import pytest

from graphow.core.exceptions import ErroPermissaoPapel
from graphow.core.types import PapelAutor
from graphow.mcp.identidade_sessao import PAPEIS_VALIDOS_EM_SESSAO, IdentidadeSessaoMCP


def test_cria_identidade_humana_nominal() -> None:
    """Autor e papel humano produzem uma identidade congelada."""
    identidade = IdentidadeSessaoMCP.criar("david", "humano")
    assert identidade.autor == "david"
    assert identidade.papel == PapelAutor.HUMANO
    assert identidade.eh_humano is True


def test_normaliza_papel_com_espacos_e_caixa_nominal() -> None:
    """O papel é normalizado antes da conversão para o enum."""
    identidade = IdentidadeSessaoMCP.criar("  david  ", "  HUMANO ")
    assert identidade.autor == "david"
    assert identidade.eh_humano is True


@pytest.mark.parametrize("papel", ["executor", "planejador", "revisor", "arbitro", "orquestrador", "sistema"])
def test_so_o_humano_abre_sessao_edge_case(papel: str) -> None:
    """T4g2.3: caso de borda: papel que existe na ontologia, mas não é o humano, é recusado."""
    with pytest.raises(ErroPermissaoPapel) as capturado:
        IdentidadeSessaoMCP.criar("x", papel)
    assert "nao pode ser atribuido" in capturado.value.mensagem
    assert PAPEIS_VALIDOS_EM_SESSAO == frozenset({PapelAutor.HUMANO})


def test_recusa_papel_inexistente_edge_case() -> None:
    """Caso de borda: papel fora da ontologia é recusado com erro de domínio."""
    with pytest.raises(ErroPermissaoPapel) as capturado:
        IdentidadeSessaoMCP.criar("agente", "administrador")
    assert "invalido" in capturado.value.mensagem


def test_recusa_autor_vazio_edge_case() -> None:
    """Caso de borda: sessão sem autor identificável é recusada."""
    with pytest.raises(ErroPermissaoPapel):
        IdentidadeSessaoMCP.criar("   ", "humano")
