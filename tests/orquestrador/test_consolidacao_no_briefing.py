"""T5g.1 e T5g.4: a cacada final pede a consolidacao quando o Projeto passa de 12 vigentes ou o arquivo passaria de 8 KB."""

from pathlib import Path

from graphow.context.pendencias_de_memoria import LIMITE_DE_VIGENTES_POR_ALCANCE, alcances_por_consolidar

from tests.orquestrador.apoio_das_propostas import AUTONOMO_COM_ORCAMENTO, projeto_do_goal, semear_vigentes
from tests.orquestrador.apoio_laco import Bancada, montar_bancada, roteiro_completo

TITULO_DA_CONSOLIDACAO: str = "## Consolidacao dos aprendizados vigentes do Projeto"


def _caca(tmp_path: Path, vigentes: int, **campos: object) -> tuple[Bancada, str, list[str]]:
    """O Projeto com os vigentes dados, o Goal rodado ate fechar, e o briefing da primeira verificacao final."""
    bancada = montar_bancada(tmp_path, roteiro_completo())
    ids = semear_vigentes(bancada, vigentes, **campos)  # type: ignore[arg-type]
    parada = bancada.orquestrador().rodar("goal-soma", AUTONOMO_COM_ORCAMENTO)
    assert parada.fechou, parada.mensagem
    return bancada, bancada.chamadas("verificador")[0]["stdin"], ids


def test_com_13_vigentes_a_cacada_pede_a_consolidacao_com_os_13_nominal(tmp_path: Path) -> None:
    """T5g.1: acima do limite, o briefing traz o pedido e, de cada vigente, o id, a afirmacao, o como aplicar e as origens."""
    bancada, caca, ids = _caca(tmp_path, LIMITE_DE_VIGENTES_POR_ALCANCE + 1, outro_projeto=2)

    assert len(ids) == 13 and TITULO_DA_CONSOLIDACAO in caca
    assert all(f"- {id_}: Vigente {id_} | como aplicar: confira antes de gravar | origens: dec-{id_}" in caca for id_ in ids)
    assert "`substitui`" in caca and "13 aprendizados vigentes, e o limite e 12" in caca
    assert "apr-o0" not in caca and "De outro" not in caca
    assert [lotado.id for lotado in alcances_por_consolidar(projeto_do_goal(bancada), bancada.kernel.obter_view())] == [projeto_do_goal(bancada)]


def test_com_12_vigentes_a_cacada_nao_pede_a_consolidacao_edge_case(tmp_path: Path) -> None:
    """T5g.1: no limite, o pedido de propostas segue como era e nao fala de consolidar."""
    _, caca, ids = _caca(tmp_path, LIMITE_DE_VIGENTES_POR_ALCANCE)

    assert len(ids) == 12 and TITULO_DA_CONSOLIDACAO not in caca
    assert "## Aprendizados para o proximo Goal" in caca and "| origens:" not in caca


def test_abaixo_de_12_vigentes_e_com_o_arquivo_acima_de_8_kb_o_pedido_vai_nominal(tmp_path: Path) -> None:
    """T5g.4: seis vigentes de 2 KB cada passam do limite do arquivo de conhecimento, e o gatilho da consolidacao dispara."""
    _, caca, ids = _caca(tmp_path, 6, como_aplicar="longo " * 400)

    assert len(ids) == 6 and TITULO_DA_CONSOLIDACAO in caca and all(f"- {id_}:" in caca for id_ in ids)
    assert "8 KB" in caca


def test_a_conferencia_nao_repete_o_pedido_de_consolidar_edge_case(tmp_path: Path) -> None:
    """T5g.1: so a cacada (a primeira verificacao final) leva o pedido; a conferencia dos ciclos nao."""
    bancada = montar_bancada(tmp_path, roteiro_completo())
    semear_vigentes(bancada, 13)

    parada = bancada.orquestrador().rodar("goal-soma", AUTONOMO_COM_ORCAMENTO)

    assert parada.fechou, parada.mensagem
    conferencias = bancada.chamadas("conferencia")
    assert conferencias and all(TITULO_DA_CONSOLIDACAO not in chamada["stdin"] for chamada in conferencias)


def test_o_global_promovido_nao_conta_nem_aparece_entre_os_absorviveis_edge_case(tmp_path: Path) -> None:
    """T5o1.1: 12 vigentes do Projeto mais 1 que o dono promoveu ao global (e segue com o `vale_para`): o pedido nao dispara."""
    _, caca, ids = _caca(tmp_path, LIMITE_DE_VIGENTES_POR_ALCANCE, globais=1)

    assert len(ids) == 12 and TITULO_DA_CONSOLIDACAO not in caca


def test_com_13_do_projeto_o_pedido_nao_lista_o_global_como_absorvivel_edge_case(tmp_path: Path) -> None:
    """T5o1.1: o pedido dispara pelos 13 do Projeto e traz so eles; o global fica de fora e a contagem e 13, nao 14."""
    _, caca, ids = _caca(tmp_path, LIMITE_DE_VIGENTES_POR_ALCANCE + 1, globais=1)

    assert TITULO_DA_CONSOLIDACAO in caca and "13 aprendizados vigentes, e o limite e 12" in caca
    assert all(f"- {id_}: Vigente {id_} |" in caca for id_ in ids)
    assert "- apr-g01:" not in caca
