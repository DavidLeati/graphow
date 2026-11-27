"""T4j3.3 sobre o recorte do banco real (T4b): o banco guarda a governança que o código já não lê.

O recorte traz o nó `Governanca` global e Projetos com `nivel_autonomia`. A
política que os lia saiu na T4j3: o replay segue lendo os dois, a vista de um
Goal antigo não tem mais a seção `Governanca`, e o humano edita o nó antigo
sem que a forma da configuração seja conferida.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from graphow.core.types import PapelAutor, TipoNo
from graphow.kernel.composicao import abrir_kernel_sqlite
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.kernel.write_kernel import WriteKernel
from graphow.mcp.submissao import ContextoFerramentaMCP
from graphow.mcp.ferramentas_leitura import FerramentasLeitura
from graphow.mcp.identidade_sessao import IdentidadeSessaoMCP
from graphow.storage.sqlite_store import SQLiteEventStore
from tests.compat.test_banco_real import _contar_eventos_sql, _evento_de, _ler_manifesto, _ler_registros

TITULO_DA_SECAO: re.Pattern[str] = re.compile(r"^#+ Governanca\b", re.MULTILINE)
PRESET_QUE_A_FORMA_RECUSAVA: str = "preset-que-nao-existe"


@pytest.fixture(scope="module")
def banco_do_recorte(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """O recorte inteiro num banco SQLite descartável."""
    banco = tmp_path_factory.mktemp("governanca_apagada") / "graphow.db"
    with SQLiteEventStore(banco) as store:
        store.append_eventos([_evento_de(registro) for registro in _ler_registros()])
    return banco


def _vista(kernel: WriteKernel, id_alvo: str) -> str:
    """O texto de `ler_vista` do alvo, sob o humano."""
    identidade = IdentidadeSessaoMCP(autor="compat", papel=PapelAutor.HUMANO)
    resposta = FerramentasLeitura(ContextoFerramentaMCP(kernel=kernel, identidade=identidade)).ler_vista({"id_alvo": id_alvo})
    assert resposta.get("sucesso") is True, resposta
    return str(resposta.get("conteudo") or "")


def test_o_replay_le_o_no_global_e_os_projetos_com_nivel_de_autonomia_nominal(banco_do_recorte: Path) -> None:
    """T4j3.3: o nó `Governanca` (o global, de id anonimizado no recorte) e o `nivel_autonomia` dos Projetos estão no grafo, e abrir o banco não grava evento."""
    antes = _contar_eventos_sql(banco_do_recorte)
    store, kernel = abrir_kernel_sqlite(banco_do_recorte)
    try:
        nos = kernel.obter_view("main").listar_todos_os_nos()
        globais = [no.id for no in nos if no.tipo == TipoNo.GOVERNANCA]
        com_nivel = [no.id for no in nos if no.tipo == TipoNo.PROJETO and "nivel_autonomia" in no.propriedades]
    finally:
        store.fechar()

    assert len(globais) == 1
    assert com_nivel
    assert _contar_eventos_sql(banco_do_recorte) == antes


def test_a_vista_de_um_goal_antigo_nao_traz_a_secao_de_governanca_nominal(banco_do_recorte: Path) -> None:
    """T4j3.3: o Goal do recorte materializa, e nenhuma seção se chama `Governanca`."""
    id_goal = str(_ler_manifesto()["goals"][0]["id"])
    store, kernel = abrir_kernel_sqlite(banco_do_recorte)
    try:
        conteudo = _vista(kernel, id_goal)
    finally:
        store.fechar()

    assert conteudo.strip()
    assert TITULO_DA_SECAO.search(conteudo) is None


def test_o_humano_edita_o_no_antigo_sem_recusa_de_forma_nominal(banco_do_recorte: Path, tmp_path: Path) -> None:
    """T4j3.3: uma propriedade do nó `Governanca` que a validação antiga recusava passa, e fica gravada."""
    copia = tmp_path / "copia.db"
    copia.write_bytes(banco_do_recorte.read_bytes())
    store, kernel = abrir_kernel_sqlite(copia)
    try:
        id_do_no = kernel.obter_view("main").listar_nos_por_tipo(TipoNo.GOVERNANCA)[0].id
        edicao = ItemPatch(
            op=OperacaoPatch.REPLACE,
            path=f"/nos/{id_do_no}/propriedades/preset",
            value=PRESET_QUE_A_FORMA_RECUSAVA,
        )
        dados = DadosPropostaPatch(autor="david", papel=PapelAutor.HUMANO, operacoes=[edicao], justificativa="compat")
        recibo = kernel.submeter_patch(PropostaPatch.criar(dados))
        gravado = kernel.obter_estado("main").nos[id_do_no].propriedades["preset"]
    finally:
        store.fechar()

    assert recibo.sucesso, recibo.mensagem
    assert gravado == PRESET_QUE_A_FORMA_RECUSAVA
