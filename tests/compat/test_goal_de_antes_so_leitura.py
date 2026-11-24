"""T4f4.4: o Goal conduzido antes da ontologia 2.0 fica só para leitura: o que escreve para com a mensagem, sem evento novo."""

from pathlib import Path

import pytest

from tests.compat.test_goals_conduzidos import DADOS_DIR, GOALS, _carregar_banco, _contar_eventos_sql, _rodar_cli

CODIGO_PARADO: int = 3
OPCOES_QUE_ESCREVEM: tuple[tuple[str, ...], ...] = (
    (),
    ("--aprovar-plano",),
    ("--cancelar", "--motivo", "nao quero mais"),
    ("--mais-ciclos", "1", "--motivo", "mais um"),
    ("--descartar-achado", "achado-qualquer", "--motivo", "aceito"),
    ("--modo", "autonomo"),
    ("--repo", "."),
)


@pytest.mark.parametrize("opcoes", OPCOES_QUE_ESCREVEM, ids=lambda opcoes: " ".join(opcoes) or "so --goal")
@pytest.mark.parametrize("id_goal", GOALS)
def test_orquestrar_no_goal_de_antes_para_com_a_mensagem_e_nao_grava_nada_edge_case(tmp_path: Path, id_goal: str, opcoes: tuple[str, ...]) -> None:
    """T4f4.4: `--goal` do Goal de antes, com qualquer opção que escreva, sai com 3 e diz que ele é de antes; o log fica como estava."""
    banco, dados, total = _carregar_banco(tmp_path)

    codigo, saida = _rodar_cli(banco, dados, ["orquestrar", "--goal", id_goal, *opcoes])

    assert codigo == CODIGO_PARADO, saida
    assert "antes da ontologia 2.0" in saida and "--status" in saida and "--rastro" in saida and id_goal in saida
    assert _contar_eventos_sql(banco) == total
    assert not (dados / "orquestrar" / id_goal).exists(), "nem a trava nem a pasta de estado do Goal nascem"


@pytest.mark.parametrize("id_goal", GOALS)
def test_status_e_rastro_do_goal_de_antes_seguem_iguais_aos_gravados_nominal(tmp_path: Path, id_goal: str) -> None:
    """T4f4.4: depois da recusa de escrever, `--status` e `--rastro` saem iguais aos gravados na T4c."""
    banco, dados, total = _carregar_banco(tmp_path)
    _rodar_cli(banco, dados, ["orquestrar", "--goal", id_goal, "--cancelar", "--motivo", "x"])

    codigo_st, saida_st = _rodar_cli(banco, dados, ["orquestrar", "--goal", id_goal, "--status"])
    codigo_ra, saida_ra = _rodar_cli(banco, dados, ["orquestrar", "--goal", id_goal, "--rastro"])

    assert (codigo_st, codigo_ra) == (0, 0)
    assert saida_st == (DADOS_DIR / f"status_{id_goal}.txt").read_text(encoding="utf-8")
    assert saida_ra == (DADOS_DIR / f"rastro_{id_goal}.txt").read_text(encoding="utf-8")
    assert _contar_eventos_sql(banco) == total
