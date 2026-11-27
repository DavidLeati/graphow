"""Cenário e gestos dos testes de kernel que propõem lotes direto aos portões, sob o papel e o autor dados.

O servidor MCP só abre com o papel humano, e as ferramentas de patch e de posse
saíram dele (T4g2). Os contratos de papel do kernel seguem valendo para o log e
para o orquestrador, e estes testes os exercitam sem passar pelo servidor.
"""

from typing import Any

from graphow.core.types import PapelAutor, StatusTask, TipoAresta, TipoNo
from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.kernel.planejamento_governanca import planejar_configuracao
from graphow.kernel.write_kernel import WriteKernel

DONO_DA_POSSE: str = "executor-alheio#abc123"
AUTOR_DO_AGENTE: str = "executor-1"


def _no(id_no: str, tipo: TipoNo, propriedades: dict[str, Any] | None = None) -> ItemPatch:
    """Operação de criação de nó."""
    valor = {"id": id_no, "tipo": tipo.value, "rotulo": id_no, "propriedades": propriedades or {}}
    return ItemPatch(op=OperacaoPatch.ADD, path=f"/nos/{id_no}", value=valor)


def _aresta(origem: str, destino: str, tipo: TipoAresta) -> ItemPatch:
    """Operação de criação de aresta com id derivado das pontas."""
    id_aresta = f"{tipo.value}-{origem}-{destino}"
    valor = {"id": id_aresta, "origem_id": origem, "destino_id": destino, "tipo": tipo.value}
    return ItemPatch(op=OperacaoPatch.ADD, path=f"/arestas/{id_aresta}", value=valor)


def _operacoes_do_projeto(sufixo: str) -> list[ItemPatch]:
    """Projeto, Setor, Sessao, Task pendente e Decision, todos ligados."""
    projeto, setor, sessao = f"proj-{sufixo}", f"setor-{sufixo}", f"sess-{sufixo}"
    return [
        _no(projeto, TipoNo.PROJETO),
        _no(setor, TipoNo.SETOR),
        _aresta(projeto, setor, TipoAresta.CONTEM),
        _no(sessao, TipoNo.SESSAO),
        _aresta(setor, sessao, TipoAresta.CONTEM),
        _no(f"task-{sufixo}", TipoNo.TASK, {"status": "pendente"}),
        _aresta(sessao, f"task-{sufixo}", TipoAresta.PRODUZ),
        _no(f"dec-{sufixo}", TipoNo.DECISION),
        _aresta(sessao, f"dec-{sufixo}", TipoAresta.PRODUZ),
    ]


def _submeter(kernel: WriteKernel, operacoes: list[ItemPatch], papel: str, autor: str) -> dict[str, Any]:
    """O lote aos portões, e o recibo no formato que o teste lê."""
    dados = DadosPropostaPatch(autor=autor, papel=PapelAutor(papel), operacoes=operacoes, justificativa="teste")
    recibo = kernel.submeter_patch(PropostaPatch.criar(dados))
    resposta: dict[str, Any] = {"sucesso": recibo.sucesso, "mensagem": recibo.mensagem}
    if recibo.modo_de_falha is not None:
        resposta["modo_de_falha"] = recibo.modo_de_falha
    return resposta


def montar_kernel() -> WriteKernel:
    """Dois projetos, 'a' e 'b', escritos pelo humano, com posse alheia na Task de cada um."""
    kernel = montar_kernel_em_memoria()
    recibo = _submeter(kernel, _operacoes_do_projeto("a") + _operacoes_do_projeto("b"), "humano", "david")
    assert recibo["sucesso"], recibo["mensagem"]
    for sufixo in ("a", "b"):
        assert kernel.adquirir_lock_task(f"task-{sufixo}", DONO_DA_POSSE)
    return kernel


def autor_do(papel: str) -> str:
    """O autor que o servidor dava à sessão do papel: o humano é david, o agente é o executor-1."""
    return "david" if papel == "humano" else AUTOR_DO_AGENTE


def propor(kernel: WriteKernel, operacoes: list[dict[str, Any]], papel: str = "executor", autor: str = "") -> dict[str, Any]:
    """Um lote em operações RFC 6902 cruas, proposto sob o papel."""
    itens = [ItemPatch(OperacaoPatch(op["op"]), op["path"], op.get("value")) for op in operacoes]
    return _submeter(kernel, itens, papel, autor or autor_do(papel))


def assumir_tarefa(kernel: WriteKernel, id_task: str, papel: str = "executor") -> bool:
    """A posse livre da Task e o `em_andamento`, como o gesto de assumir fazia."""
    autor = autor_do(papel)
    if not kernel.adquirir_lock_task(id_task, autor):
        return False
    operacoes = [
        ItemPatch(OperacaoPatch.REPLACE, f"/nos/{id_task}/propriedades/status", StatusTask.EM_ANDAMENTO.value),
        ItemPatch(OperacaoPatch.REPLACE, f"/nos/{id_task}/propriedades/assumida_por", autor),
    ]
    return bool(_submeter(kernel, operacoes, papel, autor)["sucesso"])


def configurar_governanca(kernel: WriteKernel, argumentos: dict[str, Any]) -> bool:
    """O humano grava a política do escopo, como a tela de Governança faz."""
    plano = planejar_configuracao(str(argumentos["escopo"]), argumentos, kernel.obter_estado("main"))
    return bool(_submeter(kernel, list(plano), "humano", "david")["sucesso"])


def criar_task_de_acao_externa(kernel: WriteKernel, id_task: str, id_sessao: str) -> bool:
    """Uma Task pendente de entrega `acao_externa`, pendurada na Sessao."""
    propriedades = {"status": "pendente", "entrega": "acao_externa", "criterio_pronto": "enviado"}
    operacoes = [_no(id_task, TipoNo.TASK, propriedades), _aresta(id_sessao, id_task, TipoAresta.PRODUZ)]
    return bool(_submeter(kernel, operacoes, "humano", "david")["sucesso"])
