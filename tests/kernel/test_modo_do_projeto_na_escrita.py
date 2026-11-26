"""T4j1.5: o `modo` do Projeto é do humano, e só vale `supervisionado` ou `autonomo`."""

from graphow.core.falhas import ModoFalhaMAST
from graphow.core.types import PapelAutor, TipoNo
from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.kernel.patch_models import ItemPatch
from graphow.kernel.write_kernel import ResultadoSubmissao, WriteKernel

import pytest

from tests.kernel.test_papel_do_orquestrador import (
    _kernel_com_goal_e_fatias,
    _no,
    _produzido,
    _propriedade,
    _submeter,
)


def _modo_gravado(kernel: WriteKernel, id_projeto: str = "proj") -> object:
    """O `modo` que o Projeto guarda agora."""
    no = kernel.obter_view().obter_no(id_projeto)
    return None if no is None else no.obter_propriedade("modo")


def _como(papel: PapelAutor, kernel: WriteKernel, operacoes: list[ItemPatch]) -> ResultadoSubmissao:
    """O lote sob o papel dado; o do orquestrador conduz o Goal `goal`."""
    return _submeter(kernel, operacoes, papel)


def test_o_humano_grava_o_modo_na_criacao_e_depois_nominal() -> None:
    """O humano cria o Projeto já com `modo` e o troca depois, pelos dois valores."""
    kernel = montar_kernel_em_memoria()

    criacao = _como(PapelAutor.HUMANO, kernel, [_no("proj", TipoNo.PROJETO, {"modo": "autonomo"})])
    troca = _como(PapelAutor.HUMANO, kernel, [_propriedade("proj", "modo", "supervisionado")])

    assert criacao.sucesso and troca.sucesso, (criacao.mensagem, troca.mensagem)
    assert _modo_gravado(kernel) == "supervisionado"


def test_o_lote_do_orquestrador_que_escreve_modo_no_projeto_e_recusado_edge_case() -> None:
    """T4j1.5: até no Projeto que o orquestrador criou, o `modo` é reserva do humano."""
    kernel = _kernel_com_goal_e_fatias()

    recibo = _como(PapelAutor.ORQUESTRADOR, kernel, [_propriedade("proj", "modo", "autonomo")])

    assert not recibo.sucesso
    assert recibo.modo_de_falha == ModoFalhaMAST.VIOLACAO_PERMISSAO_PAPEL.value
    assert "orquestrador" in recibo.mensagem and "modo" in recibo.mensagem
    assert _modo_gravado(kernel) is None


def test_o_orquestrador_nao_cria_projeto_com_modo_edge_case() -> None:
    """Caso de borda: criar um Projeto já em `autonomo` seria escrever o modo por outro caminho."""
    kernel = _kernel_com_goal_e_fatias()

    recibo = _como(PapelAutor.ORQUESTRADOR, kernel, [_no("proj-2", TipoNo.PROJETO, {"modo": "autonomo"})])

    assert not recibo.sucesso
    assert recibo.modo_de_falha == ModoFalhaMAST.VIOLACAO_PERMISSAO_PAPEL.value


@pytest.mark.parametrize("papel", [PapelAutor.EXECUTOR, PapelAutor.ARBITRO])
def test_agente_nao_escreve_o_modo_do_projeto_edge_case(papel: PapelAutor) -> None:
    """Caso de borda: nenhum papel de agente, nem o árbitro, troca o modo; a mensagem diz que é do humano."""
    kernel = montar_kernel_em_memoria()
    assert _como(PapelAutor.HUMANO, kernel, [_no("proj", TipoNo.PROJETO)]).sucesso

    troca = _como(papel, kernel, [_propriedade("proj", "modo", "autonomo")])
    criacao = _como(papel, kernel, [_no("proj-2", TipoNo.PROJETO, {"modo": "autonomo"})])

    assert not troca.sucesso and not criacao.sucesso
    assert "'modo'" in troca.mensagem and "humano" in troca.mensagem
    assert _modo_gravado(kernel) is None and _modo_gravado(kernel, "proj-2") is None


def test_modo_turbo_escrito_pelo_humano_e_recusado_na_troca_edge_case() -> None:
    """T4j1.5: o SchemaGate recusa o valor fora dos dois, mesmo vindo do humano, e o modo gravado fica como estava."""
    kernel = montar_kernel_em_memoria()
    assert _como(PapelAutor.HUMANO, kernel, [_no("proj", TipoNo.PROJETO, {"modo": "autonomo"})]).sucesso

    recibo = _como(PapelAutor.HUMANO, kernel, [_propriedade("proj", "modo", "turbo")])

    assert not recibo.sucesso
    assert "supervisionado" in recibo.mensagem and "turbo" in recibo.mensagem
    assert _modo_gravado(kernel) == "autonomo"


def test_modo_turbo_escrito_pelo_humano_e_recusado_na_criacao_edge_case() -> None:
    """Caso de borda: o Projeto não nasce com um `modo` fora dos dois."""
    kernel = montar_kernel_em_memoria()

    recibo = _como(PapelAutor.HUMANO, kernel, [_no("proj", TipoNo.PROJETO, {"modo": "turbo"})])

    assert not recibo.sucesso and kernel.obter_view().obter_no("proj") is None


def test_o_modo_so_vale_em_projeto_edge_case() -> None:
    """Caso de borda: `modo` num Goal é só uma propriedade qualquer (o do Goal vive em `orquestracao`); o gate não o lê."""
    kernel = _kernel_com_goal_e_fatias()

    recibo = _como(PapelAutor.ORQUESTRADOR, kernel, _produzido("f3", TipoNo.TASK, {"status": "pendente", "modo": "turbo"}))

    assert recibo.sucesso, recibo.mensagem
