"""A vista do Projeto desce pelo Goal pendurado nele (T4f1.2)."""

from graphow.context.materializer import MaterializadorContexto, RequisicaoVista
from graphow.context.vista_do_goal import TITULO_DAS_FATIAS
from graphow.context.vista_do_projeto import TITULO_DOS_GOALS
from graphow.core.types import PapelAutor
from tests.kernel.lotes_sob_o_projeto import kernel_com, lote_do_goal_sob_o_projeto

ORCAMENTO: int = 1500


def _vista(id_alvo: str) -> str:
    """Materializa a vista do planejador sobre o alvo."""
    kernel = kernel_com(lote_do_goal_sob_o_projeto())
    requisicao = RequisicaoVista(id_alvo=id_alvo, papel=PapelAutor.PLANEJADOR, orcamento_tokens=ORCAMENTO)
    return MaterializadorContexto().materializar(requisicao, kernel.obter_view()).conteudo_formatado


def test_vista_do_projeto_lista_o_goal_com_o_estado_e_o_trabalho_aberto_nominal() -> None:
    """O Goal aparece na lista do Projeto, com o estado, o agregado e a marca de trabalho aberto."""
    conteudo = _vista("proj")

    assert TITULO_DOS_GOALS in conteudo
    assert "- [goal] goal | sem status | 0/1 tarefas concluidas, 1 abertas, 4 nos <- trabalho aberto" in conteudo


def test_vista_do_goal_lista_a_fatia_que_pende_dele_nominal() -> None:
    """Descer da vista do Projeto ao Goal mostra a Task pendurada nele por `contem`."""
    conteudo = _vista("goal")

    assert TITULO_DAS_FATIAS in conteudo
    assert "- [task] task [pendente]" in conteudo
