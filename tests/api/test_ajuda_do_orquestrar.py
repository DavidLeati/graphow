"""A ajuda do `graphow orquestrar` diz como o Projeto do Goal é escolhido e como declará-lo."""

import pytest

from graphow.api.cli_parser import construir_parser


def test_ajuda_do_orquestrar_documenta_o_projeto_e_a_variavel_nominal(capsys: pytest.CaptureFixture[str]) -> None:
    """T4f2.4: o `--help` cita `GRAPHOW_PROJETO`, a propriedade `repositorio` e o id `proj-<pasta>`."""
    with pytest.raises(SystemExit):
        construir_parser().parse_args(["orquestrar", "--help"])

    ajuda = " ".join(capsys.readouterr().out.split())

    assert "GRAPHOW_PROJETO=<id>" in ajuda and "`repositorio`" in ajuda and "proj-<pasta>" in ajuda
