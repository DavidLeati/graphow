"""Interface abstrata para adaptadores de ciclo de vida do harness."""

from abc import ABC, abstractmethod


class AdaptadorDeHarness(ABC):
    """Contrato das duas escritas que o hook faz, e só sobre a Sessao que já existe no grafo.

    O hook não cria nó: a Sessao nasce na primeira escrita de memória da sessão.
    """

    @abstractmethod
    def registrar_fim_sessao(self, id_sessao: str, resumo: str = "") -> bool:
        """Marca a conclusão de uma sessão no grafo compartilhado."""
        raise NotImplementedError

    @abstractmethod
    def registrar_reabertura_sessao(self, id_sessao: str) -> bool:
        """Devolve a `ativa` uma sessão que o fim já encerrou e o ambiente retomou."""
        raise NotImplementedError
