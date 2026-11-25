"""O SessionStart sobre o recorte da T4b: imprime a memória do Projeto e não grava nada (T4f5.3)."""

from pathlib import Path

from graphow.context.memoria import aprendizados_vigentes
from graphow.kernel.composicao import abrir_kernel_sqlite
from graphow.storage.sqlite_store import SQLiteEventStore
from tests.compat.test_alcance_do_recorte import _projeto_dos_vigentes
from tests.compat.test_banco_real import _contar_eventos_sql, _evento_de, _ler_registros
from tests.harness.apoio_do_hook import banco_de, executar_hook

SEM_LIMITE_DE_VALIDADE: str = ""
SESSAO_NOVA: str = "sess-t4f5-recorte"


def _carregar_recorte(dados: Path) -> int:
    """O recorte inteiro no banco da pasta de dados; devolve quantos eventos ele tem."""
    banco_de(dados).parent.mkdir(parents=True, exist_ok=True)
    eventos = [_evento_de(registro) for registro in _ler_registros()]
    with SQLiteEventStore(banco_de(dados)) as store:
        store.append_eventos(eventos)
    return len(eventos)


def test_inicio_imprime_os_promovidos_como_valendo_para_o_projeto_e_nao_grava_nada_nominal(
    tmp_path: Path, monkeypatch
) -> None:
    """T4f5.3: com `GRAPHOW_PROJETO` no Projeto do Setor promovido, o início traz os 52 e a sessão anterior com trabalho."""
    total = _carregar_recorte(tmp_path)
    store, kernel = abrir_kernel_sqlite(banco_de(tmp_path))
    try:
        view = kernel.obter_view()
        vigentes = aprendizados_vigentes(view, SEM_LIMITE_DE_VALIDADE)
        projeto = _projeto_dos_vigentes(view, vigentes)
    finally:
        store.fechar()
    monkeypatch.setenv("GRAPHOW_PROJETO", projeto)
    pasta = tmp_path / "qualquer-pasta"
    pasta.mkdir()

    codigo, saida = executar_hook("inicio", tmp_path, {"session_id": SESSAO_NOVA, "cwd": str(pasta), "source": "startup"})

    assert codigo == 0
    assert projeto in saida
    assert f"herdados de {projeto}" in saida
    assert sum(f"[{aprendizado.id}]" in saida for aprendizado in vigentes) >= 1
    assert "### Sessao anterior" in saida
    assert "- nenhuma sessao anterior" not in saida
    assert SESSAO_NOVA in saida
    assert _contar_eventos_sql(banco_de(tmp_path)) == total
