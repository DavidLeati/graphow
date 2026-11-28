"""O cenário da memória do Goal (T5b): dois Goals do orquestrador, um do humano, a Sessao e o aprendizado dele.

Compartilhado pelos testes do contrato do orquestrador sobre o Aprendizado e a
promoção. `goal` é o Goal que o lote conduz, com Achado, Artifact e Evidence;
`goal-b` é de outro Goal, no mesmo Projeto; `dec-h` é a Decision do humano sob
`goal`; `outro` é um segundo Projeto; `apr-h` é o aprendizado de uma Sessao do
humano.
"""

from collections.abc import Sequence
from typing import Any

from graphow.core.falhas import ModoFalhaMAST
from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.kernel.papel_do_orquestrador import validar_escrita_do_orquestrador
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch, ResultadoValidacao
from graphow.kernel.write_kernel import ResultadoSubmissao, WriteKernel

ORQUESTRADOR: PapelAutor = PapelAutor.ORQUESTRADOR
COMMIT: str = "abc1230000000000000000000000000000000000"
VERIFICACAO: dict[str, Any] = {"acao": "verificacao_do_goal", "numero": 1, "final": False, "veredito": "rejeitado", "commit": "c0de" * 10}


def no(id_no: str, tipo: TipoNo, propriedades: dict[str, Any] | None = None) -> ItemPatch:
    """Cria um nó com as propriedades dadas."""
    valor = {"id": id_no, "tipo": tipo.value, "rotulo": id_no, "propriedades": propriedades or {}}
    return ItemPatch(OperacaoPatch.ADD, f"/nos/{id_no}", valor)


def aresta(origem: str, destino: str, tipo: TipoAresta) -> ItemPatch:
    """Cria a aresta tipada entre os dois nós."""
    id_aresta = f"{tipo.value}-{origem}-{destino}"
    valor = {"id": id_aresta, "origem_id": origem, "destino_id": destino, "tipo": tipo.value}
    return ItemPatch(OperacaoPatch.ADD, f"/arestas/{id_aresta}", valor)


def propriedade(id_no: str, chave: str, valor: object) -> ItemPatch:
    """Escreve uma propriedade de nó existente."""
    return ItemPatch(OperacaoPatch.REPLACE, f"/nos/{id_no}/propriedades/{chave}", valor)


def contido(id_no: str, tipo: TipoNo, propriedades: dict[str, Any] | None = None, *, goal: str = "goal") -> list[ItemPatch]:
    """O nó pendurado no Goal por `contem`."""
    return [no(id_no, tipo, propriedades), aresta(goal, id_no, TipoAresta.CONTEM)]


def submeter(kernel: WriteKernel, operacoes: Sequence[ItemPatch], papel: PapelAutor = ORQUESTRADOR, *, goal: str = "goal") -> ResultadoSubmissao:
    """Um lote sob o papel dado; o do orquestrador diz o Goal que conduz."""
    conduzido = goal if papel == ORQUESTRADOR else None
    dados = DadosPropostaPatch(autor=f"autor-{papel.value}", papel=papel, operacoes=tuple(operacoes), justificativa="teste", goal_conduzido=conduzido)
    return kernel.submeter_patch(PropostaPatch.criar(dados))


def contrato(kernel: WriteKernel, operacoes: Sequence[ItemPatch], goal: str = "goal") -> ResultadoValidacao:
    """O veredito do contrato do orquestrador sobre o lote, sem passar antes pelo SchemaGate."""
    dados = DadosPropostaPatch(autor="graphow-orquestrar", papel=ORQUESTRADOR, operacoes=tuple(operacoes), justificativa="teste", goal_conduzido=goal)
    return validar_escrita_do_orquestrador(PropostaPatch.criar(dados), kernel.obter_estado())


def recusado(resultado: ResultadoValidacao, trecho: str) -> None:
    """O contrato recusou por violação de papel, e a mensagem diz o trecho."""
    assert not resultado.aprovado, "o contrato aceitou o lote"
    assert resultado.modo == ModoFalhaMAST.VIOLACAO_PERMISSAO_PAPEL
    assert trecho in (resultado.mensagem_erro or ""), resultado.mensagem_erro


def _goal_do_orquestrador(id_goal: str, modo: str) -> list[ItemPatch]:
    """O Goal conduzido, pendurado no Projeto, com um Artifact e uma Evidence."""
    return [
        no(id_goal, TipoNo.GOAL, {"status": "pendente", "orquestracao": {"modo": modo}}), aresta("proj", id_goal, TipoAresta.CONTEM),
        *contido(f"{id_goal}-art", TipoNo.ARTIFACT, {"commit": COMMIT}, goal=id_goal),
        *contido(f"{id_goal}-ev", TipoNo.EVIDENCE, {"fonte": "teste", "trecho": "x", "commit": COMMIT}, goal=id_goal),
    ]


def kernel_da_memoria_do_goal(modo: str = "autonomo") -> WriteKernel:
    """O Projeto com a Sessao do humano e seu aprendizado, o Goal do lote com Achado, Artifact e Evidence, e o `goal-b`."""
    kernel = montar_kernel_em_memoria()
    humano = [
        no("proj", TipoNo.PROJETO), no("outro", TipoNo.PROJETO),
        no("sess", TipoNo.SESSAO, {"status": "concluida"}), aresta("proj", "sess", TipoAresta.CONTEM),
        no("apr-h", TipoNo.APRENDIZADO, {"afirmacao": "a", "como_aplicar": "b"}), aresta("sess", "apr-h", TipoAresta.PRODUZ),
        no("dec-s", TipoNo.DECISION, {"motivo": "m"}), aresta("sess", "dec-s", TipoAresta.PRODUZ), aresta("apr-h", "dec-s", TipoAresta.DERIVA_DE),
        no("goal", TipoNo.GOAL), aresta("proj", "goal", TipoAresta.CONTEM),
        *contido("dec-h", TipoNo.DECISION, {"motivo": "do humano"}), aresta("dec-h", "goal", TipoAresta.ORIENTA),
    ]
    assert submeter(kernel, humano, PapelAutor.HUMANO).sucesso
    adocao = [propriedade("goal", "orquestracao", {"modo": modo}),
              *contido("goal-art", TipoNo.ARTIFACT, {"commit": COMMIT}), *contido("goal-ev", TipoNo.EVIDENCE, VERIFICACAO), aresta("goal-ev", "goal", TipoAresta.DERIVA_DE),
              *contido("achado-1", TipoNo.ACHADO, {"gravidade": "acompanhamento", "estado": "pendente"}), aresta("achado-1", "goal-ev", TipoAresta.DERIVA_DE)]
    recibo = submeter(kernel, adocao)
    assert recibo.sucesso, recibo.mensagem
    recibo = submeter(kernel, _goal_do_orquestrador("goal-b", modo), goal="goal-b")
    assert recibo.sucesso, recibo.mensagem
    return kernel


def aprendizado(id_no: str = "apr", *origens: str, goal: str = "goal") -> list[ItemPatch]:
    """O Aprendizado pendurado no Goal por `contem`, derivado das origens dadas (o Achado, o Artifact e a Evidence, por padrão)."""
    de = origens or ("achado-1", f"{goal}-art", f"{goal}-ev")
    return [*contido(id_no, TipoNo.APRENDIZADO, {"afirmacao": "valide na borda", "como_aplicar": "antes de gravar"}, goal=goal),
            *(aresta(id_no, origem, TipoAresta.DERIVA_DE) for origem in de)]
