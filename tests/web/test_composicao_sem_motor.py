"""Com o servidor web montado, escrever não gera nó que ninguém pediu (T4f6.1, T4f6.3).

O motor reativo abria uma Task ao encerrar uma sessão com trabalho e uma Note
ao substituir uma Decision. Agora o pedido de condensar é projeção e a
substituição não reage: o grafo guarda só o que o lote escreveu.
"""

from graphow.context.pendencias_de_memoria import sessoes_por_condensar
from graphow.core.types import PapelAutor
from graphow.kernel.patch_models import ItemPatch, OperacaoPatch
from graphow.kernel.write_kernel import WriteKernel
from graphow.web.composicao import montar_tempo_real
from graphow.web.sse_controller import SSEWebController
from tests.kernel.lotes_sob_o_projeto import aresta, kernel_com, no, submeter


def _kernel_com_sessao_ativa() -> WriteKernel:
    """Projeto e uma sessão ativa que produziu uma Decision, com o servidor web montado sobre o kernel."""
    kernel = kernel_com(
        (
            no("proj", "Projeto"),
            no("sess", "Sessao", status="ativa"),
            aresta("proj", "sess", "contem"),
            no("d-velha", "Decision"),
            aresta("sess", "d-velha", "produz"),
        )
    )
    montar_tempo_real(kernel, SSEWebController())
    return kernel


def _ids_dos_nos(kernel: WriteKernel) -> set[str]:
    """Os ids de todos os nós da projeção."""
    return {no_do_grafo.id for no_do_grafo in kernel.obter_view().listar_todos_os_nos()}


def test_encerrar_a_sessao_com_trabalho_nao_cria_no_e_ela_vira_pendencia_nominal() -> None:
    """T4f6.1: o lote só muda o status, nenhum nó nasce, e a sessão aparece nas pendências do Projeto."""
    kernel = _kernel_com_sessao_ativa()
    antes = _ids_dos_nos(kernel)
    encerrar = ItemPatch(op=OperacaoPatch.REPLACE, path="/nos/sess/propriedades/status", value="concluida")

    recibo = submeter(kernel, (encerrar,), PapelAutor.HUMANO)

    assert recibo.sucesso, recibo.mensagem
    assert _ids_dos_nos(kernel) == antes
    pendentes = sessoes_por_condensar("proj", kernel.obter_view())
    assert [sessao.id for sessao in pendentes] == ["sess"]


def test_substituir_uma_decision_nao_cria_no_alem_do_lote_nominal() -> None:
    """T4f6.3: a nova Decision e a aresta `substitui` são o lote inteiro; nenhuma Note de reavaliação nasce."""
    kernel = _kernel_com_sessao_ativa()
    antes = _ids_dos_nos(kernel)
    lote = (no("d-nova", "Decision"), aresta("sess", "d-nova", "produz"), aresta("d-nova", "d-velha", "substitui"))

    recibo = submeter(kernel, lote, PapelAutor.HUMANO)

    assert recibo.sucesso, recibo.mensagem
    assert _ids_dos_nos(kernel) == antes | {"d-nova"}
