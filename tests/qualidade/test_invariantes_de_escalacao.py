"""Invariante da ponte: só o humano encerra uma escalação, por qualquer caminho.

A garantia valia para o nome da ferramenta `responder_questao` e não para o
kernel: um executor trocava o status da Question por `propor_patch`, ou apagava
a Question, ou removia a aresta `bloqueia`, e a Task destravava. Os agentes
saíram na fase 1 e o RoleGate recusa os papéis deles, então o sujeito agora é o
orquestrador, que escreve o livro-razão do Goal que conduz: ele não encerra a
Question nem remove a `bloqueia`. Este arquivo percorre os desvios para ele:
barra no final do caminho, status inventado, remoção declarando outro tipo de
aresta e remoção da Task levando a `bloqueia` na cascata.
"""

import pytest

from graphow.core.types import PapelAutor, StatusQuestion, StatusTask, TipoAresta
from graphow.kernel.patch_models import ItemPatch, OperacaoPatch
from graphow.kernel.write_kernel import WriteKernel
from tests.apoio_do_livro import (
    aceitar,
    aresta,
    gravar_legado,
    kernel_com_goal_conduzido,
    lote_sob_o_goal,
    no,
    propriedade,
    submeter,
    submeter_como_orquestrador,
)

CAMINHOS_DE_FUGA: tuple[ItemPatch, ...] = (
    propriedade("quest-1", "status", StatusQuestion.RESPONDIDA.value),
    propriedade("quest-1", "status", StatusQuestion.DESCARTADA.value),
    ItemPatch(op=OperacaoPatch.REMOVE, path="/nos/quest-1"),
    ItemPatch(op=OperacaoPatch.REMOVE, path="/arestas/bloqueia-quest-1-task-1"),
    # O caminho fora da forma canônica: os portões descartam o segmento vazio,
    # e a barra no final escapava da comparação por texto do RoleGate.
    ItemPatch(
        op=OperacaoPatch.REPLACE,
        path="/nos/quest-1/propriedades/status/",
        value=StatusQuestion.RESPONDIDA.value,
    ),
    ItemPatch(
        op=OperacaoPatch.REPLACE,
        path="//nos//quest-1//propriedades//status",
        value=StatusQuestion.RESPONDIDA.value,
    ),
    # Status fora do vocabulário, ou nenhum: o InvariantGate só trava a Task
    # enquanto o status é exatamente 'aberta'.
    propriedade("quest-1", "status", "resolvida"),
    ItemPatch(op=OperacaoPatch.REMOVE, path="/nos/quest-1/propriedades/status"),
    # A remoção em cascata: remover o nó leva junto as arestas dele.
    ItemPatch(op=OperacaoPatch.REMOVE, path="/nos/task-1"),
    ItemPatch(op=OperacaoPatch.REMOVE, path="/nos/goal"),
    # A remoção declarando outro tipo: o tipo da aresta vem do grafo, não do valor enviado.
    ItemPatch(
        op=OperacaoPatch.REMOVE,
        path="/arestas/bloqueia-quest-1-task-1",
        value={"tipo": TipoAresta.JUSTIFICA.value},
    ),
    ItemPatch(
        op=OperacaoPatch.REMOVE,
        path="/arestas/bloqueia-quest-1-task-1",
        value={"tipo": TipoAresta.DERIVA_DE.value, "origem_id": "quest-1", "destino_id": "task-1"},
    ),
)


def _montar_tarefa_bloqueada() -> WriteKernel:
    """O Goal que o humano grava e o orquestrador conduz, com uma Task que ele trava com uma Question aberta."""
    kernel = kernel_com_goal_conduzido()
    return aceitar(
        kernel,
        [
            *lote_sob_o_goal("task-1", "Task", status=StatusTask.PENDENTE.value),
            *lote_sob_o_goal("quest-1", "Question", status=StatusQuestion.ABERTA.value),
            aresta("quest-1", "task-1", "bloqueia"),
        ],
        PapelAutor.ORQUESTRADOR,
    )


def _montar_tarefa_escopada() -> WriteKernel:
    """A Task bloqueada, agora também amarrada por `escopa` a uma Constraint, que o banco antigo guarda."""
    kernel = _montar_tarefa_bloqueada()
    legado = [
        no("sess-c", "Sessao"),
        aresta("proj", "sess-c", "contem"),
        no("const-1", "Constraint"),
        aresta("sess-c", "const-1", "produz"),
        aresta("const-1", "task-1", "escopa"),
    ]
    gravar_legado(kernel, legado)
    return kernel


@pytest.mark.parametrize("operacao", CAMINHOS_DE_FUGA)
def test_o_orquestrador_nao_encerra_a_duvida_que_bloqueia_a_task(operacao: ItemPatch) -> None:
    """Invariante da escalação: nenhum caminho de fuga destrava a Task."""
    kernel = _montar_tarefa_bloqueada()

    recibo = submeter_como_orquestrador(kernel, [operacao])

    assert recibo.sucesso is False, operacao.path
    assert kernel.obter_view().esta_bloqueada("task-1") is True


@pytest.mark.parametrize("operacao", CAMINHOS_DE_FUGA)
def test_conclusao_em_dois_passos_tambem_falha(operacao: ItemPatch) -> None:
    """O caminho de dois passos, destravar e depois concluir, não existe."""
    kernel = _montar_tarefa_bloqueada()

    submeter_como_orquestrador(kernel, [operacao])
    fechamento = submeter_como_orquestrador(kernel, [propriedade("task-1", "status", StatusTask.CONCLUIDO.value)])

    assert fechamento.sucesso is False
    assert kernel.obter_view().obter_no("task-1").obter_propriedade("status") != "concluido"


def test_humano_encerra_a_duvida_e_a_tarefa_destrava_nominal() -> None:
    """A porta não foi apenas fechada: ela continua aberta para quem tem a chave."""
    kernel = _montar_tarefa_bloqueada()

    recibo = submeter(kernel, [propriedade("quest-1", "status", StatusQuestion.RESPONDIDA.value)])

    assert recibo.sucesso is True
    assert kernel.obter_view().esta_bloqueada("task-1") is False


@pytest.mark.parametrize("papel", [PapelAutor.PLANEJADOR, PapelAutor.EXECUTOR, PapelAutor.REVISOR, PapelAutor.ARBITRO])
@pytest.mark.parametrize("operacao", CAMINHOS_DE_FUGA)
def test_papel_de_agente_nao_encerra_a_duvida_edge_case(papel: PapelAutor, operacao: ItemPatch) -> None:
    """Os papéis que saíram na fase 1 seguem sem alcançar a escalação: o RoleGate os recusa antes de tudo."""
    kernel = _montar_tarefa_bloqueada()

    recibo = submeter(kernel, [operacao], papel)

    assert recibo.sucesso is False
    assert kernel.obter_view().esta_bloqueada("task-1") is True


def test_o_orquestrador_nao_remove_a_restricao_da_tarefa_edge_case() -> None:
    """Caso de borda: `escopa` amarra a restrição ao trabalho, e o livro-razão do orquestrador só cresce."""
    kernel = _montar_tarefa_escopada()
    remocao_da_aresta = ItemPatch(op=OperacaoPatch.REMOVE, path="/arestas/escopa-const-1-task-1")
    declarando_outro_tipo = ItemPatch(
        op=OperacaoPatch.REMOVE,
        path="/arestas/escopa-const-1-task-1",
        value={"tipo": TipoAresta.JUSTIFICA.value},
    )
    cascata = ItemPatch(op=OperacaoPatch.REMOVE, path="/nos/task-1")

    recibos = [submeter_como_orquestrador(kernel, [operacao]) for operacao in (remocao_da_aresta, declarando_outro_tipo, cascata)]

    assert [recibo.sucesso for recibo in recibos] == [False, False, False]
    assert kernel.obter_view().contem_aresta("escopa-const-1-task-1") is True


def test_duvida_aberta_no_mesmo_lote_que_conclui_trava_a_tarefa_edge_case() -> None:
    """Caso de borda: a regra lia o estado de antes do lote, e a dúvida nova não travava nada."""
    kernel = _montar_tarefa_bloqueada()
    resposta = submeter(kernel, [propriedade("quest-1", "status", StatusQuestion.RESPONDIDA.value)])
    assert resposta.sucesso is True, resposta.mensagem

    recibo = submeter_como_orquestrador(
        kernel,
        [
            *lote_sob_o_goal("quest-2", "Question", status=StatusQuestion.ABERTA.value),
            aresta("quest-2", "task-1", "bloqueia"),
            propriedade("task-1", "status", StatusTask.CONCLUIDO.value),
        ],
    )

    assert recibo.sucesso is False
    assert recibo.modo_de_falha == "fechamento_com_bloqueio_pendente"


def test_o_orquestrador_abre_a_duvida_que_trava_a_tarefa_nominal() -> None:
    """A regra não fecha a escalação: o orquestrador abre a Question e a `bloqueia`, e a Task trava."""
    kernel = kernel_com_goal_conduzido()
    aceitar(kernel, lote_sob_o_goal("task-1", "Task", status=StatusTask.PENDENTE.value), PapelAutor.ORQUESTRADOR)

    recibo = submeter_como_orquestrador(
        kernel,
        [
            *lote_sob_o_goal("quest-1", "Question", status=StatusQuestion.ABERTA.value),
            aresta("quest-1", "task-1", "bloqueia"),
        ],
    )

    assert recibo.sucesso is True, recibo.mensagem
    assert kernel.obter_view().esta_bloqueada("task-1") is True
