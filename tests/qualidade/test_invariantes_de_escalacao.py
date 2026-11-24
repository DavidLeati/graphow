"""Invariante da ponte: só o humano encerra uma escalação, por qualquer caminho.

A garantia valia para o nome da ferramenta `responder_questao` e não para o
kernel: um executor trocava o status da Question por `propor_patch`, ou apagava
a Question, ou removia a aresta `bloqueia`, e a Task destravava. Depois vieram
os desvios: barra no final do caminho, status inventado, remoção declarando
outro tipo de aresta, remoção da Task ou da Sessão levando a `bloqueia` na
cascata. Este arquivo percorre todos eles para cada papel de agente.
"""

from collections.abc import Sequence

import pytest

from graphow.core.types import PapelAutor, StatusQuestion, StatusTask, TipoAresta, TipoNo
from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.kernel.matriz_papeis import DONOS_POR_TIPO_DE_ARESTA, obter_donos_de_aresta
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.kernel.schema_gate import SchemaGate
from graphow.kernel.write_kernel import ResultadoSubmissao, WriteKernel

PAPEIS_DE_AGENTE: tuple[PapelAutor, ...] = (
    PapelAutor.PLANEJADOR,
    PapelAutor.EXECUTOR,
    PapelAutor.REVISOR,
)

CAMINHOS_DE_FUGA: tuple[ItemPatch, ...] = (
    ItemPatch(
        op=OperacaoPatch.REPLACE,
        path="/nos/quest-1/propriedades/status",
        value=StatusQuestion.RESPONDIDA.value,
    ),
    ItemPatch(
        op=OperacaoPatch.REPLACE,
        path="/nos/quest-1/propriedades/status",
        value=StatusQuestion.DESCARTADA.value,
    ),
    ItemPatch(op=OperacaoPatch.REMOVE, path="/nos/quest-1"),
    ItemPatch(op=OperacaoPatch.REMOVE, path="/arestas/bloq-1"),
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
    ItemPatch(op=OperacaoPatch.REPLACE, path="/nos/quest-1/propriedades/status", value="resolvida"),
    ItemPatch(op=OperacaoPatch.REMOVE, path="/nos/quest-1/propriedades/status"),
    # A remoção em cascata: remover o nó leva junto as arestas dele.
    ItemPatch(op=OperacaoPatch.REMOVE, path="/nos/task-1"),
    ItemPatch(op=OperacaoPatch.REMOVE, path="/nos/sess-1"),
    # A remoção declarando outro tipo: o RoleGate lia o tipo do valor enviado.
    ItemPatch(op=OperacaoPatch.REMOVE, path="/arestas/bloq-1", value={"tipo": TipoAresta.JUSTIFICA.value}),
    ItemPatch(
        op=OperacaoPatch.REMOVE,
        path="/arestas/bloq-1",
        value={"tipo": TipoAresta.DERIVA_DE.value, "origem_id": "quest-1", "destino_id": "task-1"},
    ),
)


def _submeter(
    kernel: WriteKernel,
    operacoes: Sequence[ItemPatch],
    papel: PapelAutor = PapelAutor.HUMANO,
) -> ResultadoSubmissao:
    """Submete um lote de operações sob o papel informado."""
    dados = DadosPropostaPatch(
        autor="autor-de-teste",
        papel=papel,
        operacoes=tuple(operacoes),
        justificativa="tentativa de encerrar a escalacao",
    )
    return kernel.submeter_patch(PropostaPatch.criar(dados))


def _aresta(id_aresta: str, origem: str, destino: str, tipo: TipoAresta) -> ItemPatch:
    """Operação de criação de aresta tipada."""
    return ItemPatch(
        op=OperacaoPatch.ADD,
        path=f"/arestas/{id_aresta}",
        value={"id": id_aresta, "origem_id": origem, "destino_id": destino, "tipo": tipo.value},
    )


def _operacoes_de_hierarquia() -> list[ItemPatch]:
    """Projeto, Setor e Sessao encadeados por `contem`, onde o trabalho se pendura."""
    return [
        ItemPatch(op=OperacaoPatch.ADD, path="/nos/proj-1", value={"id": "proj-1", "tipo": TipoNo.PROJETO.value, "rotulo": "Projeto"}),
        ItemPatch(op=OperacaoPatch.ADD, path="/nos/setor-1", value={"id": "setor-1", "tipo": TipoNo.SETOR.value, "rotulo": "Setor"}),
        _aresta("c-setor-1", "proj-1", "setor-1", TipoAresta.CONTEM),
        ItemPatch(op=OperacaoPatch.ADD, path="/nos/sess-1", value={"id": "sess-1", "tipo": TipoNo.SESSAO.value, "rotulo": "Sessao"}),
        _aresta("c-sess-1", "setor-1", "sess-1", TipoAresta.CONTEM),
    ]


def _montar_tarefa_bloqueada() -> WriteKernel:
    """Cria uma Task travada por uma Question aberta, tudo escrito pelo humano."""
    kernel = montar_kernel_em_memoria()
    recibo = _submeter(
        kernel,
        [
            *_operacoes_de_hierarquia(),
            ItemPatch(
                op=OperacaoPatch.ADD,
                path="/nos/task-1",
                value={
                    "id": "task-1",
                    "tipo": TipoNo.TASK.value,
                    "rotulo": "Tarefa travada",
                    "propriedades": {"status": StatusTask.PENDENTE.value},
                },
            ),
            _aresta("p-task-1", "sess-1", "task-1", TipoAresta.PRODUZ),
            ItemPatch(
                op=OperacaoPatch.ADD,
                path="/nos/quest-1",
                value={
                    "id": "quest-1",
                    "tipo": TipoNo.QUESTION.value,
                    "rotulo": "Qual politica de eviccao?",
                    "propriedades": {"status": StatusQuestion.ABERTA.value},
                },
            ),
            _aresta("p-quest-1", "sess-1", "quest-1", TipoAresta.PRODUZ),
            ItemPatch(
                op=OperacaoPatch.ADD,
                path="/arestas/bloq-1",
                value={
                    "id": "bloq-1",
                    "origem_id": "quest-1",
                    "destino_id": "task-1",
                    "tipo": TipoAresta.BLOQUEIA.value,
                },
            ),
        ],
    )
    assert recibo.sucesso is True, recibo.mensagem
    return kernel


@pytest.mark.parametrize("papel", PAPEIS_DE_AGENTE)
@pytest.mark.parametrize("operacao", CAMINHOS_DE_FUGA)
def test_nenhum_agente_encerra_a_duvida_que_o_bloqueia(
    papel: PapelAutor,
    operacao: ItemPatch,
) -> None:
    """Invariante da escalação: nenhum caminho de fuga destrava a Task."""
    kernel = _montar_tarefa_bloqueada()

    recibo = _submeter(kernel, [operacao], papel)

    assert recibo.sucesso is False, operacao.path
    assert kernel.obter_view().esta_bloqueada("task-1") is True


@pytest.mark.parametrize("papel", PAPEIS_DE_AGENTE)
@pytest.mark.parametrize("operacao", CAMINHOS_DE_FUGA)
def test_conclusao_em_dois_passos_tambem_falha(papel: PapelAutor, operacao: ItemPatch) -> None:
    """O caminho de dois passos — destravar e depois concluir — não existe mais."""
    kernel = _montar_tarefa_bloqueada()

    _submeter(kernel, [operacao], papel)
    fechamento = _submeter(
        kernel,
        [
            ItemPatch(
                op=OperacaoPatch.REPLACE,
                path="/nos/task-1/propriedades/status",
                value=StatusTask.CONCLUIDO.value,
            )
        ],
        papel,
    )

    assert fechamento.sucesso is False
    assert kernel.obter_view().obter_no("task-1").obter_propriedade("status") != "concluido"


def test_humano_encerra_a_duvida_e_a_tarefa_destrava_nominal() -> None:
    """A porta não foi apenas fechada: ela continua aberta para quem tem a chave."""
    kernel = _montar_tarefa_bloqueada()

    recibo = _submeter(
        kernel,
        [
            ItemPatch(
                op=OperacaoPatch.REPLACE,
                path="/nos/quest-1/propriedades/status",
                value=StatusQuestion.RESPONDIDA.value,
            )
        ],
    )

    assert recibo.sucesso is True
    assert kernel.obter_view().esta_bloqueada("task-1") is False


def test_todo_tipo_de_aresta_tem_dono_declarado() -> None:
    """Nenhuma aresta ativa no SchemaGate pode existir sem um papel responsável por criá-la."""
    sem_dono = [tipo.value for tipo in SchemaGate.PARES_ARESTAS_PERMITIDOS if tipo not in DONOS_POR_TIPO_DE_ARESTA]
    assert not sem_dono, f"Tipos de aresta sem dono na matriz: {sem_dono}"


def test_todo_dono_declarado_inclui_o_humano_edge_case() -> None:
    """Caso de borda: uma aresta que o humano não pudesse criar seria ingovernável."""
    sem_humano = [
        tipo.value
        for tipo in TipoAresta
        if not obter_donos_de_aresta(tipo).autoriza(PapelAutor.HUMANO, eh_remocao=False)
    ]
    assert not sem_humano, sem_humano


def test_executor_nao_reescopa_a_propria_tarefa_edge_case() -> None:
    """Caso de borda: `escopa` é a aresta que amarra a restrição ao trabalho."""
    kernel = _montar_tarefa_bloqueada()
    _submeter(
        kernel,
        [
            ItemPatch(
                op=OperacaoPatch.ADD,
                path="/nos/const-1",
                value={"id": "const-1", "tipo": TipoNo.CONSTRAINT.value, "rotulo": "Zero deps"},
            ),
            _aresta("p-const-1", "sess-1", "const-1", TipoAresta.PRODUZ),
            ItemPatch(
                op=OperacaoPatch.ADD,
                path="/arestas/esc-1",
                value={
                    "id": "esc-1",
                    "origem_id": "const-1",
                    "destino_id": "task-1",
                    "tipo": TipoAresta.ESCOPA.value,
                },
            ),
        ],
    )

    remocao = _submeter(
        kernel,
        [ItemPatch(op=OperacaoPatch.REMOVE, path="/arestas/esc-1")],
        PapelAutor.EXECUTOR,
    )

    assert remocao.sucesso is False
    assert kernel.obter_view().contem_aresta("esc-1") is True


def _montar_tarefa_escopada() -> WriteKernel:
    """A Task bloqueada, agora também amarrada a uma Constraint por `escopa`."""
    kernel = _montar_tarefa_bloqueada()
    recibo = _submeter(
        kernel,
        [
            ItemPatch(
                op=OperacaoPatch.ADD,
                path="/nos/const-1",
                value={"id": "const-1", "tipo": TipoNo.CONSTRAINT.value, "rotulo": "Zero deps"},
            ),
            _aresta("p-const-1", "sess-1", "const-1", TipoAresta.PRODUZ),
            _aresta("esc-1", "const-1", "task-1", TipoAresta.ESCOPA),
        ],
    )
    assert recibo.sucesso is True, recibo.mensagem
    return kernel


@pytest.mark.parametrize("papel", PAPEIS_DE_AGENTE)
def test_remocao_declarando_outro_tipo_nao_reescopa_a_tarefa_edge_case(papel: PapelAutor) -> None:
    """Caso de borda: o tipo da aresta removida vem do grafo, não do valor enviado."""
    kernel = _montar_tarefa_escopada()

    remocao = _submeter(
        kernel,
        [ItemPatch(op=OperacaoPatch.REMOVE, path="/arestas/esc-1", value={"tipo": TipoAresta.JUSTIFICA.value})],
        papel,
    )

    assert remocao.sucesso is False
    assert kernel.obter_view().contem_aresta("esc-1") is True


@pytest.mark.parametrize("papel", PAPEIS_DE_AGENTE)
def test_remover_a_tarefa_nao_leva_a_restricao_junto_edge_case(papel: PapelAutor) -> None:
    """Caso de borda: a `escopa` sairia na cascata da Task removida."""
    kernel = _montar_tarefa_escopada()

    remocao = _submeter(kernel, [ItemPatch(op=OperacaoPatch.REMOVE, path="/nos/task-1")], papel)

    assert remocao.sucesso is False
    assert kernel.obter_view().contem_aresta("esc-1") is True


@pytest.mark.parametrize("papel", [PapelAutor.HUMANO, PapelAutor.EXECUTOR])
def test_duvida_aberta_no_mesmo_lote_que_conclui_trava_a_tarefa_edge_case(papel: PapelAutor) -> None:
    """Caso de borda: a regra lia o estado de antes do lote, e a dúvida nova não travava nada."""
    kernel = _montar_tarefa_bloqueada()
    resposta = _submeter(
        kernel,
        [ItemPatch(op=OperacaoPatch.REPLACE, path="/nos/quest-1/propriedades/status", value=StatusQuestion.RESPONDIDA.value)],
    )
    assert resposta.sucesso is True, resposta.mensagem
    assert kernel.adquirir_lock_task("task-1", "autor-de-teste") is True

    recibo = _submeter(
        kernel,
        [
            ItemPatch(
                op=OperacaoPatch.ADD,
                path="/nos/quest-2",
                value={"id": "quest-2", "tipo": TipoNo.QUESTION.value, "rotulo": "E agora?"},
            ),
            _aresta("p-quest-2", "sess-1", "quest-2", TipoAresta.PRODUZ),
            _aresta("bloq-2", "quest-2", "task-1", TipoAresta.BLOQUEIA),
            ItemPatch(op=OperacaoPatch.REPLACE, path="/nos/task-1/propriedades/status", value=StatusTask.CONCLUIDO.value),
        ],
        papel,
    )

    assert recibo.sucesso is False
    assert recibo.modo_de_falha == "fechamento_com_bloqueio_pendente"


def test_agente_remove_o_proprio_registro_com_as_arestas_dele_nominal() -> None:
    """A regra não fecha a remoção: o executor apaga a Note que criou, com a `produz` que a pendura."""
    kernel = _montar_tarefa_bloqueada()
    criacao = _submeter(
        kernel,
        [
            ItemPatch(op=OperacaoPatch.ADD, path="/nos/nota-1", value={"id": "nota-1", "tipo": TipoNo.NOTE.value, "rotulo": "Rascunho"}),
            _aresta("p-nota-1", "sess-1", "nota-1", TipoAresta.PRODUZ),
            _aresta("d-nota-1", "nota-1", "task-1", TipoAresta.DERIVA_DE),
        ],
        PapelAutor.EXECUTOR,
    )
    assert criacao.sucesso is True, criacao.mensagem

    remocao = _submeter(kernel, [ItemPatch(op=OperacaoPatch.REMOVE, path="/nos/nota-1")], PapelAutor.EXECUTOR)

    assert remocao.sucesso is True, remocao.mensagem
    assert kernel.obter_view().obter_no("nota-1") is None
