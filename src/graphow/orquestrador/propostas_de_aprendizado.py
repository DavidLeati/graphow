"""A proposta de aprendizado que o verificador do marco final devolve: o que vale para o proximo Goal do repositorio.

A caçada e a conferência do marco final podem propor até `LIMITE_DE_PROPOSTAS`
aprendizados por verificação, cada um com a `afirmacao`, o `como_aplicar` e a
`origem`: um Achado de verificação anterior do Goal, o Artifact de um commit
dele ou a própria verificação (o id dela nasce no lote que a grava, então a
proposta a cita pelo número). A proposta que consolida
traz também `substitui`, os ids de pelo menos dois vigentes do Projeto que ela
absorve (T5g). A conferência pode também retirar, em `retirados`, a proposta
pendente que as correções tornaram falsa.

Aqui mora só a forma tipada. Quem confere é orquestrador/conferencia_das_propostas.py,
e quem grava, orquestrador/gravacao_das_propostas.py. Nenhum agente escreve no
grafo: o laço grava o que sobrou da conferência.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

CAMPO_APRENDIZADOS: str = "aprendizados"
CAMPO_RETIRADOS: str = "retirados"
CAMPO_SUBSTITUI: str = "substitui"
MINIMO_DE_ABSORVIDOS: int = 2
LIMITE_DE_PROPOSTAS: int = 3


def chave_da_afirmacao(texto: str) -> str:
    """A afirmação sem diferença de caixa nem de espaço: a repetição se confere por ela."""
    return " ".join(texto.casefold().split())


@dataclass(frozen=True)
class PropostaDeAprendizado:
    """Uma proposta como o verificador a devolveu: o que vale, como aplicar e de onde saiu."""

    afirmacao: str
    como_aplicar: str
    origem: str
    substitui: tuple[str, ...] = ()

    @classmethod
    def de_json(cls, item: Mapping[str, Any]) -> "PropostaDeAprendizado":
        """A proposta do JSON; o campo que falta fica vazio, e a conferência o acusa."""
        absorvidos = item.get(CAMPO_SUBSTITUI)
        ids = tuple(str(id_).strip() for id_ in absorvidos) if isinstance(absorvidos, list) else ()
        return cls(*(str(item.get(campo) or "").strip() for campo in ("afirmacao", "como_aplicar", "origem")), ids)

    @property
    def chave(self) -> str:
        """A afirmação normalizada, para comparar com os vigentes e com as pendentes."""
        return chave_da_afirmacao(self.afirmacao)


def propostas_do_json(dados: Mapping[str, Any]) -> tuple[PropostaDeAprendizado, ...]:
    """As propostas da saída; vazio quando o papel não as tem no schema."""
    itens = dados.get(CAMPO_APRENDIZADOS)
    return tuple(PropostaDeAprendizado.de_json(item) for item in itens if isinstance(item, Mapping)) if isinstance(itens, list) else ()


def retirados_do_json(dados: Mapping[str, Any]) -> tuple[str, ...]:
    """Os ids que a conferência retira; vazio quando o papel não os tem no schema."""
    itens = dados.get(CAMPO_RETIRADOS)
    return tuple(str(item).strip() for item in itens) if isinstance(itens, list) else ()
