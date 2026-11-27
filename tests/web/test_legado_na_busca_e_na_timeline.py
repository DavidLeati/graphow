"""T4k2.5 (busca e timeline): o legado so aparece quando pedido, como no canvas."""

from graphow.kernel.write_kernel import WriteKernel
from graphow.storage.in_memory_store import InMemoryEventStore
from graphow.web.conversao_requisicoes import converter_busca
from graphow.web.dto import RequisicaoBusca
from graphow.web.rest_busca_controller import BuscaWebController
from graphow.web.rest_timeline_controller import TimelineWebController
from tests.apoio_do_livro import aresta, gravar_legado, lote_do_goal, lote_do_projeto, no, submeter
from tests.web.legado_da_web import andaime_antigo, no_rotulado, task_da_sessao


def _kernel_misto() -> tuple[WriteKernel, InMemoryEventStore]:
    """Um Goal do livro-razao com a palavra `binance`, e sob um Setor uma Task e uma Note que a citam."""
    store = InMemoryEventStore()
    kernel = WriteKernel(store)
    assert submeter(kernel, (*lote_do_projeto("proj"), *lote_do_goal("goal", projeto="proj", descricao="binance novo"))).sucesso
    andaime_antigo(kernel, "-a", projeto="proj", projeto_ja_existe=True, setor="setor-a", sessao="sess-a")
    task_da_sessao(kernel, "sess-a", "t-a", "Ingestao binance antiga")
    gravar_legado(kernel, (no_rotulado("note-a", "Note", "Nota binance"), aresta("setor-a", "note-a", "contem")))
    return kernel, store


def test_busca_sem_legado_nao_acha_o_que_pende_de_setor_nem_tipo_legado_nominal() -> None:
    """A Task sob o Setor e a Note ficam fora; o Goal do livro-razao segue."""
    kernel, _ = _kernel_misto()
    busca = BuscaWebController(kernel)

    sem = busca.buscar(RequisicaoBusca(termo="binance"))
    com = busca.buscar(RequisicaoBusca(termo="binance", legado=True))

    assert [linha["id"] for linha in sem["resultados"]] == ["goal"]
    assert sem["total"] == 1
    assert {linha["id"] for linha in com["resultados"]} == {"goal", "t-a", "note-a"}


def test_conversao_da_busca_le_o_legado_nominal() -> None:
    """`legado=1` na query chega ao pedido."""
    assert converter_busca({"termo": ["x"], "legado": ["1"]}).legado is True
    assert converter_busca({"termo": ["x"]}).legado is False


def test_timeline_de_estado_sem_legado_traz_so_o_livro_razao_nominal() -> None:
    """O estado numa versao deixa fora o Setor e o que ele contem, e com `legado` volta tudo, com a marca."""
    kernel, store = _kernel_misto()
    timeline = TimelineWebController(store)
    versao = kernel.obter_view().versao_log

    sem = timeline.obter_estado_na_versao(versao)
    com = timeline.obter_estado_na_versao(versao, legado=True)

    assert {n.id for n in sem.nos} == {"proj", "goal"}
    assert {n.id for n in com.nos} == {"proj", "goal", "setor-a", "sess-a", "t-a", "note-a"}
    assert {n.id for n in com.nos if n.legado} == {"setor-a", "sess-a", "t-a", "note-a"}


def test_timeline_de_eventos_sem_legado_tira_os_eventos_do_que_e_legado_nominal() -> None:
    """Os eventos do Setor, da Sessao antiga, da Task e da Note so vem com `legado`."""
    _, store = _kernel_misto()
    timeline = TimelineWebController(store)

    sem = timeline.obter_eventos()
    com = timeline.obter_eventos(legado=True)

    ids_sem = {str(e["payload"].get("id") or e["payload"].get("destino_id")) for e in sem}
    assert not ids_sem & {"setor-a", "sess-a", "t-a", "note-a"}
    assert len(sem) < len(com)
