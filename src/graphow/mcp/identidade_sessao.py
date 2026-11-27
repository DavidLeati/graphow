"""Identidade imutável de uma sessão MCP: o papel é do humano que abre o servidor.

O papel do autor é propriedade da conexão, fixado quando o servidor MCP é aberto
pelo humano que o configura. Nenhum argumento de chamada de ferramenta pode
alterá-lo. Só o humano abre sessão: o fluxo de agentes por MCP saiu com o
orquestrador em código, e os contratos dos outros papéis valem no kernel para o
log e para as sessões que o orquestrador conduz, não aqui.
"""

from dataclasses import dataclass

from graphow.core.exceptions import ErroPermissaoPapel
from graphow.core.types import PapelAutor

PAPEIS_VALIDOS_EM_SESSAO: frozenset[PapelAutor] = frozenset({PapelAutor.HUMANO})


@dataclass(frozen=True)
class IdentidadeSessaoMCP:
    """Autor e papel fixados para toda a duração de uma sessão MCP."""

    autor: str
    papel: PapelAutor

    @classmethod
    def criar(cls, autor: str, papel_declarado: str) -> "IdentidadeSessaoMCP":
        """Valida e congela a identidade da sessão a partir da configuração do servidor."""
        autor_normalizado = autor.strip()
        if not autor_normalizado:
            raise ErroPermissaoPapel(
                "Uma sessao MCP exige um autor identificavel",
                {"autor_recebido": repr(autor)},
            )
        return cls(autor=autor_normalizado, papel=cls._converter_papel(papel_declarado))

    @staticmethod
    def _converter_papel(papel_declarado: str) -> PapelAutor:
        """Converte o texto do papel, recusando valores fora do contrato de sessão."""
        try:
            papel = PapelAutor(papel_declarado.strip().lower())
        except ValueError as erro:
            raise ErroPermissaoPapel(
                f"Papel de sessao invalido: '{papel_declarado}'",
                {"papeis_aceitos": ", ".join(sorted(p.value for p in PAPEIS_VALIDOS_EM_SESSAO))},
            ) from erro
        if papel not in PAPEIS_VALIDOS_EM_SESSAO:
            raise ErroPermissaoPapel(
                f"O papel '{papel.value}' nao pode ser atribuido a uma sessao MCP",
                {"papeis_aceitos": ", ".join(sorted(p.value for p in PAPEIS_VALIDOS_EM_SESSAO))},
            )
        return papel

    @property
    def eh_humano(self) -> bool:
        """Indica se a sessão foi aberta sob a identidade humana."""
        return self.papel == PapelAutor.HUMANO
