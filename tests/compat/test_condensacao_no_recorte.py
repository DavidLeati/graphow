"""T4o3.3: sobre o recorte da T4b, as Notes de condensacao antigas seguem achadas e `condensar_sessao` mostra a nova numa sessao antiga."""

from pathlib import Path

from graphow.context.fechamento import ACAO_DE_CONDENSACAO, esta_encerrada, localizar_condensacao
from graphow.context.pendencias_de_memoria import produzidos_pela_sessao, tem_trabalho_a_condensar
from graphow.core.models import NoGrafo
from graphow.core.types import TipoNo
from graphow.kernel.composicao import abrir_kernel_sqlite
from graphow.kernel.write_kernel import WriteKernel
from graphow.mcp.identidade_sessao import IdentidadeSessaoMCP
from graphow.mcp.server import GraphowMCPServer
from graphow.projection.graph_view import GrafoView
from tests.compat.test_alcance_do_recorte import _carregar
from tests.compat.test_banco_real import _contar_eventos_sql

CORPO_NOVO: str = "Condensacao nova, escrita pela ferramenta."


def _notas_de_condensacao(view: GrafoView) -> list[NoGrafo]:
    """As Notes do recorte que se declaram condensacao de uma sessao que existe."""
    notas = (no for no in view.listar_nos_por_tipo(TipoNo.NOTE) if no.obter_propriedade("acao") == ACAO_DE_CONDENSACAO)
    return [no for no in notas if view.obter_no(str(no.obter_propriedade("id_alvo"))) is not None]


def _sessao_encerrada_com_trabalho_sem_a_note(kernel: WriteKernel) -> NoGrafo:
    """Uma Sessao antiga encerrada, com trabalho, que nenhuma condensacao cobre."""
    view = kernel.obter_view()
    for sessao in view.listar_nos_por_tipo(TipoNo.SESSAO):
        if esta_encerrada(sessao) and tem_trabalho_a_condensar(sessao.id, view) and localizar_condensacao(sessao.id, view) is None:
            return sessao
    raise AssertionError("o recorte nao tem sessao encerrada com trabalho e sem condensacao")


def test_as_notes_de_condensacao_antigas_seguem_achadas_nominal(tmp_path: Path) -> None:
    """T4o3.3: a Note de condensacao mais recente de cada sessao do recorte e a que `localizar_condensacao` devolve, com o corpo."""
    banco, total = _carregar(tmp_path)
    store, kernel = abrir_kernel_sqlite(banco)
    try:
        view = kernel.obter_view()
        notas = _notas_de_condensacao(view)

        assert notas
        mais_recente: dict[str, NoGrafo] = {}
        for nota in notas:
            atual = mais_recente.get(str(nota.obter_propriedade("id_alvo")))
            if atual is None or nota.ordem.seq_criacao > atual.ordem.seq_criacao:
                mais_recente[str(nota.obter_propriedade("id_alvo"))] = nota
        for id_sessao, nota in mais_recente.items():
            achada = localizar_condensacao(id_sessao, view)
            assert achada is not None and achada.id == nota.id
            assert achada.corpo == (str(nota.obter_propriedade("corpo", "")).strip() or nota.rotulo)
    finally:
        store.fechar()
    assert _contar_eventos_sql(banco) == total


def test_sessao_antiga_condensada_pela_ferramenta_mostra_a_condensacao_nova_nominal(tmp_path: Path) -> None:
    """T4o3.3: a sessao sem condensacao passa a te-la, e a que tinha a Note passa a mostrar a nova no lugar dela."""
    banco, total = _carregar(tmp_path)
    store, kernel = abrir_kernel_sqlite(banco)
    try:
        servidor = GraphowMCPServer(kernel, IdentidadeSessaoMCP.criar("compat", "humano"))
        sem_a_note = _sessao_encerrada_com_trabalho_sem_a_note(kernel)
        com_a_note = _notas_de_condensacao(kernel.obter_view())[0].obter_propriedade("id_alvo")
        for id_sessao in (sem_a_note.id, str(com_a_note)):
            origens = [no.id for no in produzidos_pela_sessao(id_sessao, kernel.obter_view())][:2]

            resposta = servidor.executar_ferramenta("condensar_sessao", {"id_sessao": id_sessao, "corpo": CORPO_NOVO, "origens": origens})

            assert resposta["sucesso"] is True, resposta
            condensacao = localizar_condensacao(id_sessao, kernel.obter_view())
            assert condensacao is not None and condensacao.id == id_sessao and condensacao.corpo == CORPO_NOVO
        vista = servidor.executar_ferramenta("ler_vista", {"id_alvo": sem_a_note.id})["conteudo"]
        assert CORPO_NOVO in vista
    finally:
        store.fechar()
    assert _contar_eventos_sql(banco) > total
