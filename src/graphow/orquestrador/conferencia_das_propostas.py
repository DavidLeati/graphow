"""A conferência das propostas de aprendizado: o que o código recusa antes de o kernel ver o lote.

Recusa, e devolve à mesma sessão, retomada, a proposta cuja origem não é um
Achado de verificação anterior do Goal, o Artifact de um commit dele ou a
própria verificação; a de texto vazio; a que repete um vigente que alcança o
Goal, uma proposta pendente do Goal ou outra da mesma saída; a quarta; e o id
em `retirados` que não é de uma proposta pendente do Goal. A mensagem diz só o
que o código observou e dá as saídas possíveis: citar uma origem da lista,
preencher o campo, dizer outra coisa, ou tirar a proposta.

Só vale no marco final. Fora dele as propostas não são conferidas: o laço as
descarta e conta (orquestrador/gravacao_das_propostas.py).
"""

from graphow.orquestrador.leitura_das_propostas import ContextoDasPropostas
from graphow.orquestrador.propostas_de_aprendizado import LIMITE_DE_PROPOSTAS, PropostaDeAprendizado
from graphow.orquestrador.saida_do_verificador import Verificacao

CAMPOS_DA_PROPOSTA: tuple[str, ...] = ("afirmacao", "como_aplicar", "origem")


def conferir_propostas(verificacao: Verificacao, contexto: ContextoDasPropostas) -> tuple[str, ...]:
    """Os problemas das propostas e dos retirados da saída; vazio quando nada a recusar."""
    propostas = verificacao.propostas
    excedentes = len(propostas) - LIMITE_DE_PROPOSTAS
    return (
        *((f"`aprendizados` traz {len(propostas)} propostas, e o maximo e {LIMITE_DE_PROPOSTAS} por verificacao: "
           f"deixe so as {LIMITE_DE_PROPOSTAS} que mais valem para o proximo Goal deste repositorio",) if excedentes > 0 else ()),
        *(problema for n, proposta in enumerate(propostas, start=1) for problema in _da_proposta(n, proposta, contexto)),
        *_repetidas_na_saida(propostas),
        *(f"`retirados` cita {id_}, que nao e proposta pendente deste Goal: cite um dos ids da lista de propostas "
          f"pendentes do pedido, ou tire o id de `retirados`" for id_ in verificacao.retirados if id_ not in contexto.ids_pendentes),
    )


def _da_proposta(n: int, proposta: PropostaDeAprendizado, contexto: ContextoDasPropostas) -> tuple[str, ...]:
    """Os problemas de uma proposta: campo vazio, origem fora do que o Goal tem, repetição de vigente ou de pendente."""
    vazios = tuple(campo for campo in CAMPOS_DA_PROPOSTA if not getattr(proposta, campo))
    if vazios:
        return (f"a proposta {n} de `aprendizados` esta com {', '.join(f'`{campo}`' for campo in vazios)} vazio: "
                "preencha o campo, ou tire a proposta",)
    return (*_da_origem(n, proposta, contexto), *_da_repeticao(n, proposta, contexto))


def _da_origem(n: int, proposta: PropostaDeAprendizado, contexto: ContextoDasPropostas) -> tuple[str, ...]:
    """A origem tem de ser um Achado de verificação anterior do Goal, o Artifact de um commit dele ou a própria verificação."""
    if proposta.origem in contexto.ids_de_origem:
        return ()
    return (f"a proposta {n} cita a origem '{proposta.origem}', que nao e um Achado de verificacao anterior deste Goal, "
            f"o Artifact de um commit dele nem a propria verificacao ({contexto.propria}): cite um dos ids da lista de "
            "origens do pedido, ou tire a proposta",)


def _da_repeticao(n: int, proposta: PropostaDeAprendizado, contexto: ContextoDasPropostas) -> tuple[str, ...]:
    """A afirmação igual à de um vigente que alcança o Goal ou à de uma proposta pendente dele."""
    vigente, pendente = contexto.vigente_com(proposta.chave), contexto.pendente_com(proposta.chave)
    return (
        *((f"a proposta {n} repete a afirmacao do aprendizado vigente {vigente}: diga o que ele ainda nao diz, ou tire a proposta",)
          if vigente else ()),
        *((f"a proposta {n} repete a afirmacao da proposta pendente {pendente} deste Goal: diga o que ela ainda nao diz, "
           "ou tire a proposta",) if pendente else ()),
    )


def _repetidas_na_saida(propostas: tuple[PropostaDeAprendizado, ...]) -> tuple[str, ...]:
    """Duas propostas da mesma saída com a mesma afirmação."""
    chaves = [proposta.chave for proposta in propostas]
    return tuple(f"a proposta {n} repete a afirmacao da proposta {chaves.index(chave) + 1} desta saida: tire uma das duas"
                 for n, chave in enumerate(chaves, start=1) if chave and chaves.index(chave) + 1 < n)
