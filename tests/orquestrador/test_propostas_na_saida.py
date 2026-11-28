"""T5c: a saida do verificador do marco final propoe aprendizados, e a conferencia da saida recusa o que o Goal nao sustenta."""

from typing import Any

import pytest

from graphow.orquestrador.conferencia_das_propostas import conferir_propostas
from graphow.orquestrador.leitura_das_propostas import ContextoDasPropostas, NoCitavel
from graphow.orquestrador.propostas_de_aprendizado import LIMITE_DE_PROPOSTAS
from graphow.orquestrador.saida_do_verificador import Verificacao

from tests.orquestrador.apoio_laco import verificacao

PROPRIA: str = "ver-goal-soma-2"
COMMIT: str = "art-task-soma-f1-t1"
ACHADO: str = "achado-goal-soma-v1-1"
CONTEXTO: ContextoDasPropostas = ContextoDasPropostas(
    propria=PROPRIA, commits=(NoCitavel(COMMIT, "Commit abc da fatia F1"),), achados=(NoCitavel(ACHADO, "README sem exemplo"),),
    vigentes=(NoCitavel("apr-vigente", "Rode a suite com  python -m pytest"),),
    pendentes=(NoCitavel("apr-goal-soma-v1-1", "A suite so roda na raiz"),),
)


def _proposta(afirmacao: str = "Use o venv do repositorio", origem: str = COMMIT, como_aplicar: str = "ative antes de rodar") -> dict[str, str]:
    """Uma proposta como o verificador a devolve."""
    return {"afirmacao": afirmacao, "como_aplicar": como_aplicar, "origem": origem}


def _problemas(propostas: list[dict[str, str]], retirados: list[str] | None = None) -> tuple[str, ...]:
    """Os problemas que a conferencia acha na saida com as propostas e os retirados dados."""
    saida: dict[str, Any] = {**verificacao()["saida"], "aprendizados": propostas, "retirados": retirados or []}
    return conferir_propostas(Verificacao.de_json(saida), CONTEXTO)


def test_proposta_com_origem_de_dentro_do_goal_confere_nominal() -> None:
    """T5c.2: o commit, o achado e a propria verificacao sao origens validas."""
    propostas = [_proposta(origem=COMMIT), _proposta("Outra coisa", origem=ACHADO), _proposta("Mais uma", origem=PROPRIA)]

    assert len(propostas) == LIMITE_DE_PROPOSTAS and _problemas(propostas) == ()


@pytest.mark.parametrize(
    ("origem", "trecho"),
    [("art-task-outro-f1-t1", "cita a origem 'art-task-outro-f1-t1'"), ("", "esta com `origem` vazio"), ("goal-soma", "cita a origem 'goal-soma'")],
)
def test_origem_fora_do_goal_ou_ausente_e_recusada_com_a_saida_edge_case(origem: str, trecho: str) -> None:
    """T5c.2: a mensagem diz o que o codigo viu e as saidas: citar uma origem da lista ou tirar a proposta."""
    problemas = _problemas([_proposta(origem=origem)])

    assert len(problemas) == 1 and trecho in problemas[0] and "tire a proposta" in problemas[0]


@pytest.mark.parametrize("campo", ["afirmacao", "como_aplicar"])
def test_texto_vazio_e_recusado_edge_case(campo: str) -> None:
    """T5c.2: afirmacao ou como_aplicar so com espacos e texto vazio."""
    problemas = _problemas([{**_proposta(), campo: "   "}])

    assert problemas == (f"a proposta 1 de `aprendizados` esta com `{campo}` vazio: preencha o campo, ou tire a proposta",)


def test_repeticao_de_vigente_de_pendente_e_da_propria_saida_e_recusada_edge_case() -> None:
    """T5c.4: a afirmacao igual a de um vigente ou de uma pendente (sem diferenca de caixa e de espaco), e a repetida na saida."""
    vigente = _problemas([_proposta("RODE a suite com python -m   pytest")])
    pendente = _problemas([_proposta("a suite so roda na raiz")])
    repetida = _problemas([_proposta("Uma coisa"), _proposta("uma  COISA")])

    assert "repete a afirmacao do aprendizado vigente apr-vigente" in vigente[0]
    assert "repete a afirmacao da proposta pendente apr-goal-soma-v1-1" in pendente[0]
    assert repetida == ("a proposta 2 repete a afirmacao da proposta 1 desta saida: tire uma das duas",)


def test_a_quarta_proposta_e_recusada_edge_case() -> None:
    """T5c.4: o maximo e 3 por verificacao, e a mensagem diz quantas vieram."""
    problemas = _problemas([_proposta(f"Coisa {n}") for n in range(1, LIMITE_DE_PROPOSTAS + 2)])

    assert problemas == ("`aprendizados` traz 4 propostas, e o maximo e 3 por verificacao: "
                         "deixe so as 3 que mais valem para o proximo Goal deste repositorio",)


def test_retirado_so_de_proposta_pendente_do_goal_edge_case() -> None:
    """T5c.5: o id de uma pendente passa; o de um vigente, de outro nó ou inventado e recusado."""
    assert _problemas([], ["apr-goal-soma-v1-1"]) == ()
    problemas = _problemas([], ["apr-vigente", "apr-inventado"])

    assert len(problemas) == 2 and all("nao e proposta pendente deste Goal" in problema for problema in problemas)
