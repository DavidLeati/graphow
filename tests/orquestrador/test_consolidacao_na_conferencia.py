"""T5g.3: a conferencia da saida recusa a consolidacao que o Projeto nao sustenta, antes de o kernel ver o lote."""

from typing import Any

from graphow.orquestrador.conferencia_das_propostas import conferir_propostas
from graphow.orquestrador.consolidacao_do_projeto import ConsolidacaoPedida, VigenteDoProjeto
from graphow.orquestrador.leitura_das_propostas import ContextoDasPropostas
from graphow.orquestrador.saida_do_verificador import Verificacao

from tests.orquestrador.apoio_laco import verificacao

PROPRIA: str = "ver-goal-soma-2"
VIGENTES: tuple[VigenteDoProjeto, ...] = (
    VigenteDoProjeto("apr-a", "A", "x", ("dec-a",)), VigenteDoProjeto("apr-b", "B", "x", ("dec-b",)),
    VigenteDoProjeto("apr-c", "C", "x", ("dec-c",)), VigenteDoProjeto("apr-sem-origem", "D", "x", ()),
)
CONTEXTO: ContextoDasPropostas = ContextoDasPropostas(propria=PROPRIA, consolidacao=ConsolidacaoPedida(True, "o Projeto tem 13", VIGENTES))


def _consolidacao(*absorvidos: str, afirmacao: str = "Tudo o que A e B diziam") -> dict[str, Any]:
    """Uma proposta que consolida os vigentes dados, com a propria verificacao como origem."""
    return {"afirmacao": afirmacao, "como_aplicar": "aplique junto", "origem": PROPRIA, "substitui": list(absorvidos)}


def _problemas(*propostas: dict[str, Any]) -> tuple[str, ...]:
    """Os problemas que a conferencia acha na saida com as propostas dadas."""
    saida = {**verificacao()["saida"], "aprendizados": list(propostas)}
    return conferir_propostas(Verificacao.de_json(saida), CONTEXTO)


def test_a_consolidacao_de_tres_vigentes_do_projeto_confere_nominal() -> None:
    """T5g.2: tres vigentes livres, sem repeticao, todos com origem: nada a recusar."""
    assert _problemas(_consolidacao("apr-a", "apr-b", "apr-c")) == ()


def test_o_global_o_de_outro_projeto_o_ja_substituido_e_o_inventado_sao_recusados_edge_case() -> None:
    """T5g.3: so entra o vigente da lista do Projeto; o que a lista nao traz e recusado com o id e as saidas."""
    problemas = _problemas(_consolidacao("apr-a", "apr-global", "apr-de-outro", "apr-substituido", "apr-inventado"))

    assert len(problemas) == 4
    for id_ in ("apr-global", "apr-de-outro", "apr-substituido", "apr-inventado"):
        assert any(f"absorve '{id_}', que nao e um aprendizado vigente do Projeto deste Goal" in problema for problema in problemas)
    assert all("tire o id de `substitui`" in problema for problema in problemas)


def test_a_consolidacao_pede_ao_menos_dois_sem_repeticao_edge_case() -> None:
    """T5g.3: um absorvido so, ou o mesmo id duas vezes, nao e consolidar."""
    um = _problemas(_consolidacao("apr-a"))
    repetido = _problemas(_consolidacao("apr-a", "apr-a"))

    assert len(um) == 1 and "absorve ao menos 2 vigentes do Projeto" in um[0]
    assert any("repete ids em `substitui`" in problema for problema in repetido)


def test_o_absorvido_sem_origem_registrada_recusa_a_consolidacao_edge_case() -> None:
    """T5g.3: a consolidacao deriva de todas as origens dos absorvidos; sem origem a derivar, o id sai."""
    problemas = _problemas(_consolidacao("apr-a", "apr-sem-origem"))

    assert len(problemas) == 1 and "'apr-sem-origem', que nao tem origem registrada" in problemas[0]


def test_duas_propostas_da_mesma_saida_nao_absorvem_o_mesmo_vigente_edge_case() -> None:
    """T5g.3: o vigente absorvido por uma proposta nao entra em outra da mesma saida."""
    problemas = _problemas(_consolidacao("apr-a", "apr-b"), _consolidacao("apr-b", "apr-c", afirmacao="Outro resumo"))

    assert problemas == ("a proposta 2 absorve 'apr-b', que a proposta 1 desta saida ja absorve: tire de uma das duas",)


def test_sem_substitui_a_proposta_confere_como_antes_nominal() -> None:
    """T5g.3, contraprova: a proposta comum nao e tocada pela regra da consolidacao."""
    comum = {"afirmacao": "Algo", "como_aplicar": "x", "origem": PROPRIA}

    assert _problemas(comum) == ()
