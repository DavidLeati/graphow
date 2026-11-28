"""T5d.7: a funcao unica diz o que o fechamento promove, e a proposta que a conferencia retirou fica de fora."""

from pathlib import Path

import pytest

from graphow.orquestrador.livro_razao import LivroRazaoDoGoal
from graphow.orquestrador.promocao_do_goal import aprendizados_a_promover

from tests.orquestrador.apoio_das_propostas import APR_1, AUTONOMO, COMMIT, PRIMEIRA, com, promovidos_ao_projeto, proposta
from tests.orquestrador.apoio_laco import montar_bancada, roteiro_completo

NOVA: str = "apr-goal-soma-v2-1"


def test_a_proposta_retirada_nao_e_promovida_e_a_funcao_da_o_mesmo_conjunto_do_lote_nominal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """T5d.7: a funcao, lida logo antes do lote do fechamento, da o conjunto que o lote grava; a retirada fica fora."""
    roteiro = roteiro_completo()
    roteiro["verificador"][0] = com(roteiro["verificador"][0], aprendizados=[proposta("O README nao tem exemplo", PRIMEIRA)])
    roteiro["verificador"][1] = com(roteiro["verificador"][1], retirados=[APR_1], aprendizados=[proposta("Rode verificar.py na raiz", COMMIT)])
    bancada = montar_bancada(tmp_path, roteiro)
    lidos: list[list[str]] = []
    fechar = LivroRazaoDoGoal.fechar

    def fechar_lendo(livro: LivroRazaoDoGoal, commit: str, **campos: object) -> None:
        lidos.append([no.id for no in aprendizados_a_promover(livro.view(), livro.id_goal, "autonomo")])
        fechar(livro, commit, **campos)  # type: ignore[arg-type]

    monkeypatch.setattr(LivroRazaoDoGoal, "fechar", fechar_lendo)

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    assert lidos == [[NOVA]] and promovidos_ao_projeto(bancada) == lidos[0]


def test_no_supervisionado_a_funcao_nao_da_nada_edge_case(tmp_path: Path) -> None:
    """T5d.2 e T5d.7: com propostas pendentes, o modo supervisionado promove o conjunto vazio."""
    roteiro = roteiro_completo()
    roteiro["verificador"][0] = com(roteiro["verificador"][0], aprendizados=[proposta("O README nao tem exemplo", PRIMEIRA)])
    bancada = montar_bancada(tmp_path, roteiro)
    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)
    assert parada.fechou, parada.mensagem
    view = bancada.kernel.obter_view()

    assert aprendizados_a_promover(view, "goal-soma", "supervisionado") == ()
