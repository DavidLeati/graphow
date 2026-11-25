"""O `orquestrar --status` de um Goal não conta a sessão do humano que o hook deixa na telemetria (T4f5.4)."""

import io
import json
from pathlib import Path
import sqlite3

import pytest

from tests.compat.test_goals_conduzidos import _carregar_banco, _contar_eventos_sql, _rodar_cli

PAYLOAD_DO_HOOK: dict[str, str] = {"session_id": "sess-humana", "model": "claude-opus-5", "source": "startup"}


def _hook(fase: str, banco: Path, dados: Path, repositorio: Path) -> tuple[int, str]:
    """`graphow harness --fase <fase> --entrada-hook` sobre o banco do recorte, com o JSON na entrada padrão."""
    payload = json.dumps({**PAYLOAD_DO_HOOK, "cwd": str(repositorio)})
    with pytest.MonkeyPatch.context() as ambiente:
        ambiente.setattr("sys.stdin", io.StringIO(payload))
        return _rodar_cli(banco, dados, ["harness", "--fase", fase, "--entrada-hook"])


def test_status_do_goal_nao_muda_depois_do_hook_do_humano_nominal(tmp_path: Path) -> None:
    """A sessão do humano tem `id_goal` vazio: o status de goal-soma conta as sessões de papel dele, antes e depois."""
    banco, dados, total = _carregar_banco(tmp_path)
    repositorio = tmp_path / "repo"
    (repositorio / ".git").mkdir(parents=True)
    _, antes = _rodar_cli(banco, dados, ["orquestrar", "--goal", "goal-soma", "--status"])

    assert _hook("inicio", banco, dados, repositorio)[0] == 0
    assert _hook("fim", banco, dados, repositorio)[0] == 0
    codigo, depois = _rodar_cli(banco, dados, ["orquestrar", "--goal", "goal-soma", "--status"])

    assert codigo == 0 and depois == antes
    conexao = sqlite3.connect(banco)
    try:
        linhas = conexao.execute("SELECT papel, id_goal, session_id FROM telemetria_de_sessoes").fetchall()
    finally:
        conexao.close()
    assert linhas == [("humano", "", "sess-humana")]
    assert _contar_eventos_sql(banco) == total
