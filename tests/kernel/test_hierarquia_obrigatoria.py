"""Testes da invariante que recusa nó nascido fora da hierarquia de contenção."""

import pytest

from graphow.core.falhas import ModoFalhaMAST
from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.kernel.patch_models import ItemPatch, OperacaoPatch
from graphow.kernel.write_kernel import ResultadoSubmissao, WriteKernel
from tests.apoio_do_livro import aresta, kernel_com, lote_da_sessao, lote_do_goal, lote_do_projeto, no, submeter


COMMIT: str = "c0ffee0000000000000000000000000000000000"


def _no(id_no: str, tipo: TipoNo) -> ItemPatch:
    """Operação de criação de nó com rótulo igual ao id; o Artifact leva o commit, que é a âncora dele."""
    propriedades = {"commit": COMMIT} if tipo == TipoNo.ARTIFACT else {}
    return no(id_no, tipo.value, **propriedades)


def _aresta(origem: str, destino: str, tipo: TipoAresta) -> ItemPatch:
    """Operação de criação de aresta com id derivado das pontas."""
    return aresta(origem, destino, tipo.value)


def _submeter(kernel: WriteKernel, *operacoes: ItemPatch, papel: PapelAutor = PapelAutor.HUMANO) -> ResultadoSubmissao:
    """Submete o lote sob o papel pedido."""
    return submeter(kernel, operacoes, papel)


def _kernel_com_sessao() -> WriteKernel:
    """Kernel com o Projeto, a Sessao e o Goal que pendem dele já montados."""
    return kernel_com((*lote_do_projeto(), *lote_da_sessao(), *lote_do_goal()))


def test_projeto_nasce_sem_pai_nominal() -> None:
    """Projeto é a raiz legítima: não pede aresta alguma."""
    kernel = montar_kernel_em_memoria()
    assert _submeter(kernel, _no("proj", TipoNo.PROJETO)).sucesso


def test_no_de_trabalho_pendurado_no_mesmo_lote_nominal() -> None:
    """A aresta 'contem' do Goal no mesmo lote basta para o nó nascer."""
    kernel = _kernel_com_sessao()
    recibo = _submeter(kernel, _no("art", TipoNo.ARTIFACT), _aresta("goal", "art", TipoAresta.CONTEM))
    assert recibo.sucesso, recibo.mensagem


def test_task_decomposta_de_goal_esta_na_hierarquia_nominal() -> None:
    """'decompoe' também é contenção: a subtarefa pende do objetivo."""
    kernel = _kernel_com_sessao()
    recibo = _submeter(kernel, _no("task", TipoNo.TASK), _aresta("goal", "task", TipoAresta.DECOMPOE))
    assert recibo.sucesso, recibo.mensagem


def test_no_solto_e_recusado_ao_humano_edge_case() -> None:
    """Caso de borda: nem o humano cria nó órfão, e nada do lote é gravado."""
    kernel = _kernel_com_sessao()
    versao = kernel.obter_estado().versao_log
    recibo = _submeter(kernel, _no("art", TipoNo.ARTIFACT))
    assert recibo.sucesso is False
    assert recibo.modo_de_falha == ModoFalhaMAST.NO_FORA_DA_HIERARQUIA.value
    assert "'contem' vinda de um Goal" in recibo.mensagem
    assert kernel.obter_estado().versao_log == versao


def test_aresta_que_nao_e_de_contencao_nao_basta_edge_case() -> None:
    """Caso de borda: 'deriva_de' liga o nó a outro, mas não o põe na hierarquia."""
    kernel = _kernel_com_sessao()
    assert _submeter(kernel, _no("task", TipoNo.TASK), _aresta("goal", "task", TipoAresta.CONTEM)).sucesso
    recibo = _submeter(kernel, _no("art", TipoNo.ARTIFACT), _aresta("art", "task", TipoAresta.DERIVA_DE))
    assert recibo.modo_de_falha == ModoFalhaMAST.NO_FORA_DA_HIERARQUIA.value


def test_um_orfao_no_lote_recusa_o_lote_inteiro_edge_case() -> None:
    """Caso de borda: o nó pendurado não salva o vizinho solto do mesmo lote."""
    kernel = _kernel_com_sessao()
    recibo = _submeter(
        kernel,
        _no("ok", TipoNo.DECISION),
        _aresta("sess", "ok", TipoAresta.PRODUZ),
        _no("solto", TipoNo.DECISION),
    )
    assert recibo.modo_de_falha == ModoFalhaMAST.NO_FORA_DA_HIERARQUIA.value
    assert kernel.obter_estado().contem_no("ok") is False


def test_id_do_valor_diferente_do_caminho_nao_cria_orfao_edge_case() -> None:
    """Caso de borda: '/nos/nota' com 'id' 'orfa' criava 'orfa' fora da hierarquia.

    'nota' já pendia da Sessao, e era a hierarquia dela que o InvariantGate
    conferia, pelo caminho; o log gravava 'orfa', pelo valor, sem aresta de
    contenção. O SchemaGate recusa o lote, e nada é gravado.
    """
    kernel = _kernel_com_sessao()
    assert _submeter(kernel, _no("nota", TipoNo.DECISION), _aresta("sess", "nota", TipoAresta.PRODUZ)).sucesso
    versao = kernel.obter_estado().versao_log
    contorno = ItemPatch(op=OperacaoPatch.ADD, path="/nos/nota", value={"id": "orfa", "tipo": TipoNo.DECISION.value, "rotulo": "x"})
    recibo = _submeter(kernel, contorno)
    assert recibo.sucesso is False
    assert recibo.modo_de_falha == ModoFalhaMAST.CAMINHO_INVALIDO.value
    assert "'nota'" in recibo.mensagem and "'orfa'" in recibo.mensagem
    assert kernel.obter_estado().contem_no("orfa") is False
    assert kernel.obter_estado().versao_log == versao


def test_setor_sem_projeto_indica_a_aresta_esperada_edge_case() -> None:
    """Caso de borda: a recusa diz qual aresta falta para cada contêiner."""
    kernel = montar_kernel_em_memoria()
    recibo = _submeter(kernel, _no("setor", TipoNo.SETOR))
    assert recibo.modo_de_falha == ModoFalhaMAST.NO_FORA_DA_HIERARQUIA.value
    assert "'contem' vinda de um Projeto" in recibo.mensagem


def test_edicao_de_no_existente_nao_e_afetada_nominal() -> None:
    """Só a criação é checada: editar um nó já existente segue livre."""
    kernel = _kernel_com_sessao()
    edicao = ItemPatch(op=OperacaoPatch.REPLACE, path="/nos/sess/propriedades/status", value="ativa")
    assert _submeter(kernel, edicao).sucesso


def _remocao(id_aresta: str) -> ItemPatch:
    """Operação de remoção de aresta."""
    return ItemPatch(op=OperacaoPatch.REMOVE, path=f"/arestas/{id_aresta}")


def test_contencao_criada_e_removida_no_mesmo_lote_nao_pendura_edge_case() -> None:
    """Caso de borda: a regra olhava só os `add` do lote, e a Decision nascia órfã.

    Vale para o humano, porque é regra de forma.
    """
    kernel = _kernel_com_sessao()

    recibo = _submeter(
        kernel,
        _no("nota", TipoNo.DECISION),
        _aresta("sess", "nota", TipoAresta.PRODUZ),
        _remocao("produz-sess-nota"),
    )

    assert recibo.sucesso is False
    assert recibo.modo_de_falha == ModoFalhaMAST.NO_FORA_DA_HIERARQUIA.value


def test_agente_nao_solta_da_hierarquia_um_no_que_ja_existe_edge_case() -> None:
    """Caso de borda: o planejador remove a `decompoe` e a Task fica sem pai (regra do agente: sai na T4i1)."""
    kernel = _kernel_com_sessao()
    montagem = _submeter(
        kernel,
        _no("task", TipoNo.TASK),
        _aresta("goal", "task", TipoAresta.DECOMPOE),
    )
    assert montagem.sucesso, montagem.mensagem

    recibo = _submeter(kernel, _remocao("decompoe-goal-task"), papel=PapelAutor.PLANEJADOR)

    assert recibo.sucesso is False
    assert recibo.modo_de_falha == ModoFalhaMAST.NO_FORA_DA_HIERARQUIA.value


def test_agente_troca_o_pai_no_mesmo_lote_nominal() -> None:
    """Remover a contenção e pôr outra no mesmo lote mantém o nó pendurado (regra do agente: sai na T4i1)."""
    kernel = _kernel_com_sessao()
    montagem = _submeter(
        kernel,
        _no("task", TipoNo.TASK),
        _aresta("goal", "task", TipoAresta.DECOMPOE),
        _no("mae", TipoNo.TASK),
        _aresta("goal", "mae", TipoAresta.CONTEM),
    )
    assert montagem.sucesso, montagem.mensagem

    recibo = _submeter(
        kernel,
        _remocao("decompoe-goal-task"),
        _aresta("mae", "task", TipoAresta.DECOMPOE),
        papel=PapelAutor.PLANEJADOR,
    )

    assert recibo.sucesso, recibo.mensagem
