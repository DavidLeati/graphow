"""A tela de Memória sobre o recorte do banco real (T4o4.2).

O Projeto que contém o Setor dos aprendizados promovidos os mostra como valendo
para ele, sem filtro a tela traz todos os aprendizados do manifesto, e abrir o
banco para ler não grava evento.
"""

from pathlib import Path

from graphow.context.memoria import aprendizados_vigentes
from graphow.core.types import TipoNo
from graphow.kernel.composicao import abrir_kernel_sqlite
from graphow.web.rest_memoria_controller import MemoriaWebController
from tests.compat.test_alcance_do_recorte import SEM_LIMITE_DE_VALIDADE, _carregar, _projeto_dos_vigentes
from tests.compat.test_banco_real import _contar_eventos_sql, _ler_manifesto


def test_sem_filtro_a_tela_traz_todos_os_aprendizados_do_manifesto_nominal(tmp_path: Path) -> None:
    """T4o4.2: o total sem filtro é a contagem de `Aprendizado` do manifesto, e cada Sessao com trabalho está nele."""
    banco, total = _carregar(tmp_path)
    store, kernel = abrir_kernel_sqlite(banco)
    try:
        resposta = MemoriaWebController(kernel).obter_memoria(com_telemetria=True)
        sessoes = kernel.obter_view().listar_nos_por_tipo(TipoNo.SESSAO)

        assert len(resposta.aprendizados) == _ler_manifesto()["nos_por_tipo"]["Aprendizado"]
        assert len(resposta.sessoes) == len(sessoes) == _ler_manifesto()["nos_por_tipo"]["Sessao"]
        padrao = MemoriaWebController(kernel).obter_memoria()
        assert len(padrao.sessoes) + padrao.sessoes_so_com_telemetria == len(sessoes)
        assert padrao.sessoes_so_com_telemetria > 0
    finally:
        store.fechar()
    assert _contar_eventos_sql(banco) == total


def test_o_projeto_do_setor_mostra_os_promovidos_como_valendo_para_ele_nominal(tmp_path: Path) -> None:
    """T4o4.2: o alcance gravado segue o Setor, e o alcance efetivo de cada promovido é o Projeto que o contém."""
    banco, total = _carregar(tmp_path)
    store, kernel = abrir_kernel_sqlite(banco)
    try:
        view = kernel.obter_view()
        promovidos = {no.id for no in aprendizados_vigentes(view, SEM_LIMITE_DE_VALIDADE)}
        projeto = _projeto_dos_vigentes(view, aprendizados_vigentes(view, SEM_LIMITE_DE_VALIDADE))

        resposta = MemoriaWebController(kernel).obter_memoria(projeto_id=projeto)

        mostrados = {item.id: item for item in resposta.aprendizados}
        assert promovidos <= set(mostrados)
        assert len(promovidos) == _ler_manifesto()["arestas_por_tipo"]["vale_para"]
        assert all(mostrados[id_apr].alcances_efetivos == (projeto,) for id_apr in promovidos)
        assert all(mostrados[id_apr].projetos == (projeto,) for id_apr in promovidos)
        assert [alcance.id for alcance in resposta.pendencias.alcances_por_consolidar] == [projeto]
    finally:
        store.fechar()
    assert _contar_eventos_sql(banco) == total
