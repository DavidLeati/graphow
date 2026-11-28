"""O arquivo de conhecimento sobre o recorte: os promovidos ao Setor valem como do Projeto, e gerar nao grava (T5h.6)."""

from pathlib import Path

from graphow.context.memoria import aprendizados_vigentes
from graphow.kernel.composicao import abrir_kernel_sqlite
from graphow.notas.conhecimento import LIMITE_DO_ARQUIVO_EM_BYTES, texto_do_conhecimento
from tests.compat.test_alcance_do_recorte import SEM_LIMITE_DE_VALIDADE, _carregar, _projeto_dos_vigentes
from tests.compat.test_banco_real import _contar_eventos_sql

VIGENTES_DO_PROJETO_DO_SETOR: int = 52


def test_o_arquivo_do_projeto_traz_os_vigentes_do_setor_dele_e_gerar_nao_grava_evento(tmp_path: Path) -> None:
    """T5h.6: os 52 promovidos ao Setor sao do Projeto que o contem; o arquivo cabe no limite e abrir nao grava."""
    banco, total = _carregar(tmp_path)
    store, kernel = abrir_kernel_sqlite(banco)
    try:
        view = kernel.obter_view()
        vigentes = aprendizados_vigentes(view, SEM_LIMITE_DE_VALIDADE)
        projeto = _projeto_dos_vigentes(view, vigentes)

        texto = texto_do_conhecimento(view, projeto)
        sem_dono = texto_do_conhecimento(view, "proj-que-nao-existe")
    finally:
        store.fechar()

    inteiras = texto.count("- Como aplicar:")
    resumidas = texto.count("\n- ") - inteiras * 3
    ficaram = int(texto.rstrip().rsplit("e mais ", 1)[1].split()[0]) if "\ne mais " in texto else 0
    assert len(vigentes) == VIGENTES_DO_PROJETO_DO_SETOR
    assert len(texto.encode("utf-8")) <= LIMITE_DO_ARQUIVO_EM_BYTES
    assert inteiras + resumidas + ficaram == VIGENTES_DO_PROJETO_DO_SETOR
    assert "## " not in sem_dono
    assert _contar_eventos_sql(banco) == total
