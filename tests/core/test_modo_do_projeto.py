"""O modo do Projeto e a conversão da governança antiga: função pura sobre as propriedades, sem gravar nada (T4j1.2)."""

from collections.abc import Mapping
from typing import Any

import pytest

from graphow.core.modo_do_projeto import (
    MODO_AUTONOMO,
    MODO_SUPERVISIONADO,
    ORIGEM_DO_PEDIDO,
    ORIGEM_PADRAO,
    ModoEscolhido,
    converter_governanca,
    escolher_modo,
    validar_modo_do_projeto,
)

GLOBAL_ARBITRAGEM: dict[str, Any] = {"preset": "arbitragem_maxima"}
DE_GLOBAL: str = "convertido de governanca-global: "


def _global(preset: str) -> dict[str, Any]:
    """As propriedades do nó `governanca-global` com o preset dado."""
    return {"preset": preset}


def _projeto(**campos: Any) -> dict[str, Any]:
    """As propriedades de um Projeto."""
    return dict(campos)


CASOS: list[tuple[str, Mapping[str, Any] | None, Mapping[str, Any] | None, str, str]] = [
    ("sem no global", None, None, MODO_SUPERVISIONADO, ORIGEM_PADRAO),
    ("global em governanca_maxima", _global("governanca_maxima"), None, MODO_SUPERVISIONADO, DE_GLOBAL + "governanca_maxima"),
    ("global em arbitragem_maxima", GLOBAL_ARBITRAGEM, None, MODO_AUTONOMO, DE_GLOBAL + "arbitragem_maxima"),
    ("global em personalizada", _global("personalizada"), None, MODO_SUPERVISIONADO, DE_GLOBAL + "personalizada"),
    ("global em arbitragem com acao_externa executor", {**GLOBAL_ARBITRAGEM, "acao_externa": "executor"}, None,
     MODO_AUTONOMO, DE_GLOBAL + "arbitragem_maxima"),
    ("projeto em arbitragem contra global em governanca_maxima", _global("governanca_maxima"),
     _projeto(governanca={"preset": "arbitragem_maxima"}), MODO_AUTONOMO,
     "convertido de governanca do Projeto proj-x: arbitragem_maxima"),
    ("projeto em governanca_maxima contra global em arbitragem", GLOBAL_ARBITRAGEM,
     _projeto(governanca={"preset": "governanca_maxima"}), MODO_SUPERVISIONADO,
     "convertido de governanca do Projeto proj-x: governanca_maxima"),
    ("projeto que herda vale o global", GLOBAL_ARBITRAGEM, _projeto(governanca={"preset": "herdar"}), MODO_AUTONOMO,
     DE_GLOBAL + "arbitragem_maxima"),
    ("nivel_autonomia ilimitado sozinho", None, _projeto(nivel_autonomia="ilimitado"), MODO_SUPERVISIONADO, ORIGEM_PADRAO),
    ("nivel_autonomia ilimitado com o global em arbitragem", GLOBAL_ARBITRAGEM, _projeto(nivel_autonomia="ilimitado"),
     MODO_AUTONOMO, DE_GLOBAL + "arbitragem_maxima"),
]


@pytest.mark.parametrize(("caso", "no_global", "projeto", "modo", "origem"), CASOS, ids=[caso[0] for caso in CASOS])
def test_conversao_da_governanca_antiga_tabela_nominal(
    caso: str, no_global: Mapping[str, Any] | None, projeto: Mapping[str, Any] | None, modo: str, origem: str
) -> None:
    """T4j1.2: só o preset de arbitragem vira autônomo; o do Projeto vence o global; o resto é supervisionado."""
    assert converter_governanca(no_global, projeto, id_projeto="proj-x") == ModoEscolhido(modo, origem), caso


def test_a_conversao_nao_muda_o_que_recebe_nominal() -> None:
    """Função pura: as propriedades de entrada ficam como estavam."""
    no_global, projeto = {"preset": "arbitragem_maxima"}, {"governanca": {"preset": "herdar"}}

    converter_governanca(no_global, projeto, id_projeto="proj-x")

    assert no_global == {"preset": "arbitragem_maxima"} and projeto == {"governanca": {"preset": "herdar"}}


def test_a_ordem_pedido_projeto_conversao_padrao_nominal() -> None:
    """T4j1.2: o `--modo` vence o `modo` do Projeto, que vence a conversão, que vence o padrão."""
    pedido = escolher_modo(MODO_SUPERVISIONADO, {"modo": MODO_AUTONOMO}, GLOBAL_ARBITRAGEM, id_projeto="proj-x")
    do_projeto = escolher_modo(None, {"modo": MODO_SUPERVISIONADO}, GLOBAL_ARBITRAGEM, id_projeto="proj-x")
    convertido = escolher_modo(None, {}, GLOBAL_ARBITRAGEM, id_projeto="proj-x")
    padrao = escolher_modo(None, None, None, id_projeto="proj-x")

    assert pedido == ModoEscolhido(MODO_SUPERVISIONADO, ORIGEM_DO_PEDIDO)
    assert do_projeto == ModoEscolhido(MODO_SUPERVISIONADO, "modo do Projeto proj-x")
    assert convertido == ModoEscolhido(MODO_AUTONOMO, DE_GLOBAL + "arbitragem_maxima")
    assert padrao == ModoEscolhido(MODO_SUPERVISIONADO, ORIGEM_PADRAO)


def test_modo_do_projeto_fora_dos_dois_nao_vale_edge_case() -> None:
    """Caso de borda: um `modo` que o log guardou fora dos dois valores não decide; vale a conversão."""
    escolhido = escolher_modo(None, {"modo": "turbo"}, GLOBAL_ARBITRAGEM, id_projeto="proj-x")

    assert escolhido == ModoEscolhido(MODO_AUTONOMO, DE_GLOBAL + "arbitragem_maxima")


@pytest.mark.parametrize("valor", [MODO_SUPERVISIONADO, MODO_AUTONOMO])
def test_modo_valido_nao_tem_problema_nominal(valor: str) -> None:
    """Os dois modos passam na validação do SchemaGate."""
    assert validar_modo_do_projeto(valor) == []


@pytest.mark.parametrize("valor", ["turbo", "", "AUTONOMO", None, 1, ["autonomo"]])
def test_modo_fora_dos_dois_e_recusado_edge_case(valor: Any) -> None:
    """Caso de borda: qualquer valor fora dos dois modos vira problema, e o texto diz os aceitos."""
    problemas = validar_modo_do_projeto(valor)

    assert len(problemas) == 1 and "supervisionado" in problemas[0] and "autonomo" in problemas[0]
