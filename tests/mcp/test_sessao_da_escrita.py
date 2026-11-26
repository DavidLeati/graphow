"""T4o2.1 e T4o2.2: a funcao que garante a Sessao de uma escrita (o lote leva a Sessao e o Projeto quando faltam)."""

from pathlib import Path

import pytest

from graphow.core.exceptions import GraphowError
from graphow.core.types import PapelAutor, StatusSessao, TipoAresta, TipoNo
from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, PropostaPatch
from graphow.kernel.write_kernel import WriteKernel
from graphow.mcp.sessao_da_escrita import operacoes_da_sessao
from graphow.orquestrador.livro_razao import no


def _gravar(kernel: WriteKernel, operacoes: list[ItemPatch]) -> None:
    """Submete o lote como o humano; o teste so segue se o kernel o aceita."""
    dados = DadosPropostaPatch(autor="david", papel=PapelAutor.HUMANO, operacoes=tuple(operacoes), justificativa="teste")
    recibo = kernel.submeter_patch(PropostaPatch.criar(dados))
    assert recibo.sucesso, recibo.mensagem


def test_num_banco_vazio_o_lote_leva_o_projeto_e_a_sessao_ativa_sob_ele_nominal(tmp_path: Path) -> None:
    """T4o2.1: o Projeto do repositorio, a Sessao `ativa` e o `contem`, num lote que o kernel aceita e sem Setor."""
    kernel = montar_kernel_em_memoria()

    _gravar(kernel, operacoes_da_sessao(kernel.obter_view(), "sess-1", str(tmp_path)))

    view = kernel.obter_view()
    (projeto,) = view.listar_nos_por_tipo(TipoNo.PROJETO)
    assert projeto.obter_propriedade("repositorio") == tmp_path.resolve().as_posix()
    assert view.obter_no("sess-1").obter_propriedade("status") == StatusSessao.ATIVA.value
    assert [a.destino_id for a in view.obter_arestas_saida(projeto.id, TipoAresta.CONTEM)] == ["sess-1"]
    assert view.listar_nos_por_tipo(TipoNo.SETOR) == []


def test_a_sessao_que_existe_nao_leva_nada_ao_lote_nominal(tmp_path: Path) -> None:
    """T4o2.2: a segunda escrita da mesma sessao acha a Sessao e o lote dela nao a recria."""
    kernel = montar_kernel_em_memoria()
    _gravar(kernel, operacoes_da_sessao(kernel.obter_view(), "sess-1", str(tmp_path)))

    assert operacoes_da_sessao(kernel.obter_view(), "sess-1", str(tmp_path)) == []
    assert operacoes_da_sessao(kernel.obter_view(), "sess-1", "") == []


def test_outra_sessao_do_mesmo_repositorio_usa_o_projeto_que_ja_existe_nominal(tmp_path: Path) -> None:
    """Um Projeto por repositorio: a segunda Sessao pende do mesmo Projeto, sem criar outro."""
    kernel = montar_kernel_em_memoria()
    _gravar(kernel, operacoes_da_sessao(kernel.obter_view(), "sess-1", str(tmp_path)))

    _gravar(kernel, operacoes_da_sessao(kernel.obter_view(), "sess-2", str(tmp_path)))

    view = kernel.obter_view()
    (projeto,) = view.listar_nos_por_tipo(TipoNo.PROJETO)
    assert {a.destino_id for a in view.obter_arestas_saida(projeto.id, TipoAresta.CONTEM)} == {"sess-1", "sess-2"}


@pytest.mark.parametrize("sufixo", ["", "   ", "pasta-que-nao-existe"], ids=["vazio", "so espacos", "inexistente"])
def test_repositorio_que_nao_e_pasta_e_recusado_com_o_campo_edge_case(tmp_path: Path, sufixo: str) -> None:
    """Caso de borda: sem pasta nao ha Projeto a achar, e a recusa nomeia o campo."""
    kernel = montar_kernel_em_memoria()
    repositorio = sufixo if not sufixo.strip() else str(tmp_path / sufixo)

    with pytest.raises(GraphowError) as recusa:
        operacoes_da_sessao(kernel.obter_view(), "sess-1", repositorio)

    assert recusa.value.contexto["campo"] == "repositorio"


def test_id_que_ja_e_de_outro_tipo_e_recusado_com_o_campo_edge_case(tmp_path: Path) -> None:
    """Caso de borda: `proj` e um Projeto; nao ha Sessao a achar nem a criar."""
    kernel = montar_kernel_em_memoria()
    _gravar(kernel, [no("proj", TipoNo.PROJETO, "P")])

    with pytest.raises(GraphowError) as recusa:
        operacoes_da_sessao(kernel.obter_view(), "proj", str(tmp_path))

    assert recusa.value.contexto == {"campo": "id_sessao", "valor": "proj"}
