"""A dúvida (Question) como a ferramenta MCP a devolve."""

from dataclasses import dataclass

from graphow.core.models import NoGrafo
from graphow.core.types import StatusQuestion


@dataclass(frozen=True)
class DescricaoQuestao:
    """Instantâneo de uma dúvida aberta pelo agente e do que houve com ela."""

    id: str
    titulo: str
    pergunta: str
    status: str
    resposta: str
    respondida_por: str

    @classmethod
    def de_no(cls, no: NoGrafo) -> "DescricaoQuestao":
        """Projeta o nó Question na forma que a ferramenta devolve.

        Dúvidas abertas antes da separação entre título e corpo não têm a
        propriedade `pergunta`: nelas o rótulo ainda é o texto inteiro.
        """
        corpo = str(no.obter_propriedade("pergunta", ""))
        return cls(
            id=no.id,
            titulo=no.rotulo,
            pergunta=corpo or no.rotulo,
            status=str(no.obter_propriedade("status", StatusQuestion.ABERTA.value)),
            resposta=str(no.obter_propriedade("resposta", "")),
            respondida_por=str(no.obter_propriedade("respondida_por", "")),
        )

    def em_dicionario(self) -> dict[str, str]:
        """Forma serializável para a resposta MCP."""
        return {
            "id": self.id,
            "titulo": self.titulo,
            "pergunta": self.pergunta,
            "status": self.status,
            "resposta": self.resposta,
            "respondida_por": self.respondida_por,
        }

    @property
    def foi_encerrada(self) -> bool:
        """Uma dúvida deixa de bloquear quando sai do status 'aberta'."""
        return self.status != StatusQuestion.ABERTA.value
