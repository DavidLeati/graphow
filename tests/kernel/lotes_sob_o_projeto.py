"""Os lotes da forma nova da contenção (T4f1): o Goal e a Sessao pendem direto do Projeto.

Compartilhado pelos testes de kernel, de leitura e da web: o lote é o mesmo, só
muda o que cada teste confere depois.
"""

from typing import Any

from graphow.core.types import PapelAutor
from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.kernel.write_kernel import ResultadoSubmissao, WriteKernel

LOCALIZACAO_DA_EVIDENCIA: dict[str, str] = {"fonte": "chamado 1", "trecho": "o campo aceita lixo"}


def no(id_no: str, tipo_do_no: str, /, **propriedades: Any) -> ItemPatch:
    """A criação de um nó com rótulo igual ao id."""
    valor = {"id": id_no, "tipo": tipo_do_no, "rotulo": id_no, "propriedades": dict(propriedades)}
    return ItemPatch(op=OperacaoPatch.ADD, path=f"/nos/{id_no}", value=valor)


def aresta(origem: str, destino: str, tipo: str) -> ItemPatch:
    """A criação de uma aresta com id derivado das pontas."""
    id_aresta = f"{tipo}-{origem}-{destino}"
    valor = {"id": id_aresta, "origem_id": origem, "destino_id": destino, "tipo": tipo}
    return ItemPatch(op=OperacaoPatch.ADD, path=f"/arestas/{id_aresta}", value=valor)


def submeter(kernel: WriteKernel, operacoes: tuple[ItemPatch, ...], papel: PapelAutor = PapelAutor.HUMANO) -> ResultadoSubmissao:
    """Submete o lote sob o papel dado."""
    dados = DadosPropostaPatch(autor="david", papel=papel, operacoes=operacoes, justificativa="forma nova")
    return kernel.submeter_patch(PropostaPatch.criar(dados))


def lote_do_goal_sob_o_projeto() -> tuple[ItemPatch, ...]:
    """Projeto, Goal por `contem` do Projeto, e Criterio, Decision e Task por `contem` do Goal."""
    return (
        no("proj", "Projeto"),
        no("goal", "Goal", descricao="Validar o e-mail"),
        aresta("proj", "goal", "contem"),
        no("crit", "Criterio", codigo="C1", texto="e-mail invalido nao grava", verificacao="teste"),
        aresta("goal", "crit", "contem"),
        no("dec", "Decision", motivo="o valor errado e pior que nenhum"),
        aresta("goal", "dec", "contem"),
        no("task", "Task", status="pendente"),
        aresta("goal", "task", "contem"),
    )


def lote_da_sessao_sob_o_projeto() -> tuple[ItemPatch, ...]:
    """Projeto, Sessao por `contem` do Projeto, e a Evidence e o Aprendizado que ela produz."""
    return (
        no("proj", "Projeto"),
        no("sess", "Sessao", status="concluida"),
        aresta("proj", "sess", "contem"),
        no("ev", "Evidence", **LOCALIZACAO_DA_EVIDENCIA),
        aresta("sess", "ev", "produz"),
        no("apr", "Aprendizado", afirmacao="validar na borda", como_aplicar="valide antes de gravar"),
        aresta("sess", "apr", "produz"),
        aresta("apr", "ev", "deriva_de"),
    )


def kernel_com(operacoes: tuple[ItemPatch, ...]) -> WriteKernel:
    """Um kernel em memória que já aceitou o lote do humano."""
    kernel = montar_kernel_em_memoria()
    recibo = submeter(kernel, operacoes)
    assert recibo.sucesso, recibo.mensagem
    return kernel
