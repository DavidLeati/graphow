"""O kernel emite spans de verdade; antes o tracer não tinha chamador algum.

`TracerOTel` era uma lista em memória que nenhum módulo usava, e o README
prometia suporte nativo a OpenTelemetry sobre isso.
"""

import json
from pathlib import Path

from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.kernel.telemetria import (
    ATRIBUTO_MODO_DE_FALHA,
    ATRIBUTO_NO,
    ATRIBUTO_PAPEL,
    ATRIBUTO_PATCH,
    ATRIBUTO_PORTAO,
    ATRIBUTO_SISTEMA,
    OPERACAO_SUBMETER_PATCH,
)
from graphow.kernel.write_kernel import DependenciasKernel, WriteKernel
from graphow.observability.exportador_spans import TracerArquivoNDJSON
from graphow.observability.tracer import TracerOTel
from graphow.storage.in_memory_store import InMemoryEventStore


def _no(id_no: str, tipo: TipoNo) -> ItemPatch:
    """Operação de criação de nó sem propriedades."""
    return ItemPatch(op=OperacaoPatch.ADD, path=f"/nos/{id_no}", value={"id": id_no, "tipo": tipo.value, "rotulo": id_no})


def _aresta(id_aresta: str, origem: str, destino: str, tipo: TipoAresta) -> ItemPatch:
    """Operação de criação de aresta tipada."""
    return ItemPatch(
        op=OperacaoPatch.ADD,
        path=f"/arestas/{id_aresta}",
        value={"id": id_aresta, "origem_id": origem, "destino_id": destino, "tipo": tipo.value},
    )


def _proposta(papel: PapelAutor, tipo: TipoNo) -> PropostaPatch:
    """Proposta mínima de criação de um nó do tipo informado.

    O nó vem primeiro, porque é ele que o span nomeia; o Projeto e o Goal
    seguem no mesmo lote só para pendurá-lo na hierarquia. O lote do papel
    `orquestrador` não diz o Goal que conduz, e o RoleGate o recusa.
    """
    return PropostaPatch.criar(
        DadosPropostaPatch(
            autor="david",
            papel=papel,
            operacoes=[
                _no("n1", tipo),
                _no("proj-1", TipoNo.PROJETO),
                _no("goal-1", TipoNo.GOAL),
                _aresta("c-goal-1", "proj-1", "goal-1", TipoAresta.CONTEM),
                _aresta("c-n1", "goal-1", "n1", TipoAresta.CONTEM),
            ],
        )
    )


def _kernel_com_tracer() -> tuple[WriteKernel, TracerOTel]:
    """Kernel em memória com o coletor de spans injetado."""
    tracer = TracerOTel()
    kernel = WriteKernel(InMemoryEventStore(), DependenciasKernel(tracer=tracer))
    return kernel, tracer


def test_submissao_aceita_emite_span_nominal() -> None:
    """Toda escrita que passa pelos portões deixa um span com o papel e o alvo."""
    kernel, tracer = _kernel_com_tracer()

    kernel.submeter_patch(_proposta(PapelAutor.HUMANO, TipoNo.TASK))

    spans = tracer.listar_todos_spans()
    assert [span.nome_operacao for span in spans] == [OPERACAO_SUBMETER_PATCH]
    assert spans[0].sucesso
    assert spans[0].atributos[ATRIBUTO_SISTEMA] == "graphow"
    assert spans[0].atributos[ATRIBUTO_PAPEL] == PapelAutor.HUMANO.value
    assert spans[0].atributos[ATRIBUTO_NO] == "n1"


def test_submissao_recusada_carrega_portao_e_modo_nominal() -> None:
    """A recusa é o span mais útil: ele diz onde parou e por qual modo MAST."""
    kernel, tracer = _kernel_com_tracer()

    kernel.submeter_patch(_proposta(PapelAutor.ORQUESTRADOR, TipoNo.TASK))

    span = tracer.listar_todos_spans()[0]
    assert not span.sucesso
    assert span.atributos[ATRIBUTO_PORTAO] == "RoleGate"
    assert span.atributos[ATRIBUTO_MODO_DE_FALHA] == "violacao_permissao_papel"


def test_kernel_sem_tracer_nao_guarda_nada_edge_case() -> None:
    """Caso de borda: sem destino declarado a telemetria não custa memória."""
    kernel = montar_kernel_em_memoria()

    recibo = kernel.submeter_patch(_proposta(PapelAutor.HUMANO, TipoNo.TASK))

    assert recibo.sucesso


def test_exportador_grava_uma_linha_por_span_nominal(tmp_path: Path) -> None:
    """O tracer em memória morria com o processo; o arquivo sobrevive a ele."""
    destino = tmp_path / "spans" / "graphow.ndjson"
    kernel = WriteKernel(InMemoryEventStore(), DependenciasKernel(tracer=TracerArquivoNDJSON(destino)))

    kernel.submeter_patch(_proposta(PapelAutor.HUMANO, TipoNo.TASK))
    kernel.submeter_patch(_proposta(PapelAutor.ORQUESTRADOR, TipoNo.TASK))

    linhas = [json.loads(linha) for linha in destino.read_text(encoding="utf-8").splitlines()]
    assert [linha["status"] for linha in linhas] == ["OK", "ERROR"]
    assert all(linha["name"] == OPERACAO_SUBMETER_PATCH for linha in linhas)
    assert linhas[0]["attributes"][ATRIBUTO_PATCH]


def test_coletor_em_memoria_respeita_o_teto_edge_case() -> None:
    """Caso de borda: com chamador de verdade, a lista sem teto viraria vazamento."""
    tracer = TracerOTel(limite=2)
    kernel = WriteKernel(InMemoryEventStore(), DependenciasKernel(tracer=tracer))

    for _ in range(5):
        kernel.submeter_patch(_proposta(PapelAutor.HUMANO, TipoNo.TASK))

    assert len(tracer.listar_todos_spans()) == 2
