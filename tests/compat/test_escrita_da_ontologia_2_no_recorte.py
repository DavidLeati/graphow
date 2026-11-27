"""T4i2.2, T4i2.4 e T4i2.9: a escrita recusa o legado e o banco do dono segue lido, editado e removido (recorte da T4b)."""

from pathlib import Path

from graphow.context.memoria import aprendizados_vigentes, alcances_de
from graphow.core.ontologia import VERSAO_ONTOLOGIA
from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.kernel.composicao import abrir_kernel_sqlite
from graphow.kernel.write_kernel import WriteKernel
from graphow.storage.sqlite_store import SQLiteEventStore
from graphow.web.dto import RequisicaoExclusaoProjeto
from graphow.web.rest_canvas_controller import CanvasWebController
from tests.apoio_do_livro import aresta, no, propriedade, submeter
from tests.compat.test_alcance_do_recorte import SEM_LIMITE_DE_VALIDADE, _carregar, _projeto_dos_vigentes
from tests.compat.test_banco_real import _contar_eventos_sql

REPLAY_DO_RECORTE: str = "tests/compat/test_banco_real.py::test_replay_completo_e_contagens_batem_com_manifesto_nominal"


def _sessao_antiga_sob_um_setor(kernel: WriteKernel) -> str:
    """O id de uma Sessao do recorte que o Setor contém, como o hook as deixava."""
    view = kernel.obter_view()
    for sessao in view.listar_nos_por_tipo(TipoNo.SESSAO):
        for contem in view.obter_arestas_entrada(sessao.id, TipoAresta.CONTEM):
            if view.obter_no(contem.origem_id).tipo == TipoNo.SETOR:  # type: ignore[union-attr]
                return sessao.id
    raise AssertionError("o recorte nao tem Sessao sob um Setor")


def _evidencia_produzida_por(kernel: WriteKernel, sessao: str) -> str | None:
    """Uma Evidence que a Sessao produziu, ou None."""
    view = kernel.obter_view()
    for producao in view.obter_arestas_saida(sessao, TipoAresta.PRODUZ):
        destino = view.obter_no(producao.destino_id)
        if destino is not None and destino.tipo == TipoNo.EVIDENCE:
            return destino.id
    return None


def _projeto_do_hook(kernel: WriteKernel) -> str:
    """O primeiro Projeto que o hook criou (papel `sistema`), com Setor e Sessoes sob ele."""
    for projeto in kernel.obter_view().listar_nos_por_tipo(TipoNo.PROJETO):
        if projeto.proveniencia.papel == PapelAutor.SISTEMA.value:
            return projeto.id
    raise AssertionError("o recorte nao tem Projeto do hook")


def test_humano_edita_a_sessao_antiga_e_remove_em_cascata_o_projeto_do_hook_nominal(tmp_path: Path) -> None:
    """T4i2.2: editar `pos_x` de uma Sessao sob Setor e remover um Projeto do hook com tudo o que ele contem sao aceitos."""
    banco, total = _carregar(tmp_path)
    store, kernel = abrir_kernel_sqlite(banco)
    try:
        sessao = _sessao_antiga_sob_um_setor(kernel)
        edicao = submeter(kernel, (propriedade(sessao, "pos_x", 120),))
        projeto = _projeto_do_hook(kernel)
        antes = len(kernel.obter_view().listar_todos_os_nos())

        remocao = CanvasWebController(kernel).remover_projeto_completo(RequisicaoExclusaoProjeto(id_projeto=projeto))

        assert edicao.sucesso, edicao.mensagem
        assert remocao.sucesso, remocao.mensagem
        depois = kernel.obter_view().listar_todos_os_nos()
        assert projeto not in {n.id for n in depois} and len(depois) < antes
    finally:
        store.fechar()
    assert _contar_eventos_sql(banco) > total


def test_memoria_antiga_segue_lida_e_a_sessao_antiga_aceita_aprendizado_novo_nominal(tmp_path: Path) -> None:
    """T4i2.9: os `vale_para` a Setor seguem vigentes e valendo para o Projeto; uma Sessao sob Setor aceita um Aprendizado novo."""
    banco, total = _carregar(tmp_path)
    store, kernel = abrir_kernel_sqlite(banco)
    try:
        view = kernel.obter_view()
        vigentes = aprendizados_vigentes(view, SEM_LIMITE_DE_VALIDADE)
        assert vigentes and all(len(alcances_de(a, view)) == 1 for a in vigentes)
        _projeto_dos_vigentes(view, vigentes)
        sessao = _sessao_com_evidencia(kernel)[0]
        evidencia = _evidencia_produzida_por(kernel, sessao)
        assert evidencia is not None

        recibo = submeter(kernel, (
            no("apr-novo", "Aprendizado", afirmacao="a regra vale", como_aplicar="aplique"),
            aresta(sessao, "apr-novo", "produz"),
            aresta("apr-novo", evidencia, "deriva_de"),
        ))

        assert recibo.sucesso, recibo.mensagem
        depois = kernel.obter_view()
        assert {a.origem_id for a in depois.obter_arestas_entrada("apr-novo", TipoAresta.PRODUZ)} == {sessao}
        assert len(aprendizados_vigentes(depois, SEM_LIMITE_DE_VALIDADE)) == len(vigentes)  # o novo ainda nao foi promovido
    finally:
        store.fechar()
    assert _contar_eventos_sql(banco) > total


def _sessao_com_evidencia(kernel: WriteKernel) -> list[str]:
    """As Sessoes sob um Setor que produziram uma Evidence, a primeira primeiro."""
    view = kernel.obter_view()
    achadas = []
    for sessao in view.listar_nos_por_tipo(TipoNo.SESSAO):
        sob_setor = any(
            view.obter_no(c.origem_id).tipo == TipoNo.SETOR  # type: ignore[union-attr]
            for c in view.obter_arestas_entrada(sessao.id, TipoAresta.CONTEM)
        )
        if sob_setor and _evidencia_produzida_por(kernel, sessao.id):
            achadas.append(sessao.id)
    return achadas


def test_o_evento_novo_sai_com_a_versao_2_0_0_e_o_replay_segue_lendo_as_antigas_nominal(tmp_path: Path) -> None:
    """T4i2.4: o replay do recorte abre (REPLAY_DO_RECORTE confere as contagens do manifesto), e um evento novo leva 2.0.0."""
    banco, total = _carregar(tmp_path)
    store, kernel = abrir_kernel_sqlite(banco)
    try:
        sessao = _sessao_antiga_sob_um_setor(kernel)
        recibo = submeter(kernel, (propriedade(sessao, "pos_y", 7),))
        assert recibo.sucesso, recibo.mensagem
    finally:
        store.fechar()
    with SQLiteEventStore(banco) as armazem:
        eventos = armazem.ler_eventos()
    assert VERSAO_ONTOLOGIA == "2.0.0"
    assert len(eventos) > total
    assert {e.versao_ontologia for e in eventos[total:]} == {"2.0.0"}
    assert {e.versao_ontologia for e in eventos[:total]} != {"2.0.0"}
