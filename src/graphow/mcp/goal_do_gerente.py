"""O que `definir_goal` e `registrar_decisao` gravam: o Goal do gerente e o que pende dele, num lote.

O Goal pende do Projeto do repositório, e o critério, a decisão e a restrição
pendem do Goal por `contem`: nenhuma Sessao e nenhum `produz`. O critério leva
também `escopa` e a decisão (não a restrição) `orienta` para o Goal, que são
as arestas pelas quais a spec e a vista do Goal os leem. O fora do escopo e o
que ficou em aberto são propriedades do Goal.
"""

from collections.abc import Mapping, Sequence
from itertools import count
import re
from typing import Any

from graphow.core import aceite as a
from graphow.core.exceptions import GraphowError
from graphow.core.models import NoGrafo
from graphow.core.repositorio import gerar_slug
from graphow.core.types import TipoAresta, TipoNo
from graphow.kernel.patch_models import ItemPatch, OperacaoPatch
from graphow.orquestrador.livro_razao import aresta, no, propriedade
from graphow.projection.graph_view import GrafoView

PREFIXO_DO_GOAL: str = "goal"
CODIGO_DE_CRITERIO: re.Pattern[str] = re.compile(r"C[1-9]\d*")
CAMPO_ROTULO: str = "rotulo"
CAMPOS_DA_SPEC: tuple[str, ...] = ("titulo", "descricao", "criterios", "decisoes", a.CAMPO_FORA_DO_ESCOPO, a.CAMPO_EM_ABERTO)


class ArgumentoRecusado(GraphowError):
    """O argumento tem o tipo certo, mas não dá para gravar: o contexto diz o campo."""


def id_livre(view: GrafoView, prefixo: str, usados: Sequence[str] = ()) -> str:
    """O primeiro `<prefixo>-<n>` que nenhum nó usa e que o lote ainda não tomou."""
    numero = 1
    while view.contem_no(f"{prefixo}-{numero}") or f"{prefixo}-{numero}" in usados:
        numero += 1
    return f"{prefixo}-{numero}"


def id_do_goal_novo(view: GrafoView, titulo: str) -> str:
    """`goal-<slug do titulo>`, ou o primeiro `-2`, `-3`... livre."""
    base = f"{PREFIXO_DO_GOAL}-{gerar_slug(titulo)}"
    if not view.contem_no(base):
        return base
    return next(candidato for candidato in (f"{base}-{n}" for n in count(2)) if not view.contem_no(candidato))


def goal_existente(view: GrafoView, id_goal: str) -> NoGrafo:
    """O Goal; qualquer outro id volta recusado com o campo."""
    goal = view.obter_no(id_goal)
    if goal is None or goal.tipo != TipoNo.GOAL:
        raise ArgumentoRecusado("o id nao e de um Goal que existe", {"campo": "id_goal", "valor": id_goal})
    return goal


def recusar_spec_fixada(goal: NoGrafo, campo: str, o_que: str) -> None:
    """O Goal que o orquestrador adotou tem a spec fixada: o que a mudaria é recusado, com o campo e o caminho.

    O sinal da adoção é a propriedade `orquestracao`, que só o orquestrador grava. O critério sai pelo
    `--retirar-criterio`; o resto da spec só muda num Goal novo.
    """
    if goal.obter_propriedade(a.CAMPO_CONDUCAO) is None:
        return
    caminho = (
        "para tirar um criterio use `graphow orquestrar --retirar-criterio`; criterio novo ou reescrito nao entra mais"
        if campo == "criterios"
        else "para mudar isso, abra um Goal novo"
    )
    raise ArgumentoRecusado(
        f"o Goal ja foi adotado pelo orquestrador e a spec dele esta fixada: {o_que} nao chega mais ao plano; {caminho}",
        {"campo": campo, "id_goal": goal.id},
    )


def recusar_campos_da_spec(goal: NoGrafo, argumentos: Mapping[str, Any]) -> None:
    """Qualquer campo do `definir_goal` que entra na spec é recusado no Goal adotado."""
    for campo in CAMPOS_DA_SPEC:
        if campo in argumentos:
            recusar_spec_fixada(goal, campo, f"o campo {campo}")


def recusar_goal_repetido(view: GrafoView, id_projeto: str, titulo: str) -> None:
    """O Projeto já tem um Goal com este rótulo (sem diferença de caixa nem de espaços nas pontas): quem atualiza passa o `id_goal`."""
    chave = titulo.strip().casefold()
    contidos = (view.obter_no(aresta_.destino_id) for aresta_ in view.obter_arestas_saida(id_projeto, TipoAresta.CONTEM))
    repetido = next((no_ for no_ in contidos if no_ is not None and no_.tipo == TipoNo.GOAL and no_.rotulo.strip().casefold() == chave), None)
    if repetido is not None:
        raise ArgumentoRecusado(
            f"o Projeto ja tem o Goal {repetido.id} com este titulo; para atualiza-lo passe o id_goal dele",
            {"campo": "titulo", "id_goal": repetido.id},
        )


def propriedades_do_goal(argumentos: Mapping[str, Any]) -> dict[str, Any]:
    """As propriedades do Goal que a chamada traz: descrição, fora do escopo e em aberto; o omitido fica de fora."""
    campos = {"descricao": "descricao", a.CAMPO_FORA_DO_ESCOPO: a.CAMPO_FORA_DO_ESCOPO, a.CAMPO_EM_ABERTO: a.CAMPO_EM_ABERTO}
    return {propriedade: argumentos[campo] for propriedade, campo in campos.items() if campo in argumentos}


def codigos_dos_criterios(criterios: Sequence[Mapping[str, Any]]) -> list[str]:
    """O código de cada critério, em maiúscula; o que não é `C<n>` ou se repete é recusado com o campo."""
    codigos = [str(criterio["codigo"]).strip().upper() for criterio in criterios]
    for indice, codigo in enumerate(codigos):
        if not CODIGO_DE_CRITERIO.fullmatch(codigo) or codigos.index(codigo) != indice:
            raise ArgumentoRecusado("o codigo do criterio deve ser C1, C2... e nao se repete", {"campo": f"criterios[{indice}].codigo", "valor": codigo})
    return codigos


def operacoes_de_criterios(view: GrafoView, id_goal: str, criterios: Sequence[Mapping[str, Any]]) -> tuple[list[ItemPatch], list[str]]:
    """Os Criterio novos do Goal, com o `contem` e o `escopa`, e os ids deles."""
    prefixo = f"crit-{id_goal.removeprefix(PREFIXO_DO_GOAL + '-')}"
    ids: list[str] = []
    operacoes: list[ItemPatch] = []
    for codigo, criterio in zip(codigos_dos_criterios(criterios), criterios):
        id_criterio = id_livre(view, prefixo, ids)
        propriedades = {a.CAMPO_CODIGO: codigo, a.CAMPO_TEXTO: criterio["texto"], a.CAMPO_VERIFICACAO: criterio["verificacao"]}
        operacoes.append(no(id_criterio, TipoNo.CRITERIO, f"{codigo}: {criterio['texto']}", propriedades=propriedades))
        operacoes += [aresta(id_goal, id_criterio, TipoAresta.CONTEM), aresta(id_criterio, id_goal, TipoAresta.ESCOPA)]
        ids.append(id_criterio)
    return operacoes, ids


def operacoes_de_decisao(view: GrafoView, id_goal: str, decisao: Mapping[str, Any], *, usados: Sequence[str] = ()) -> tuple[list[ItemPatch], str]:
    """A Decision do Goal (decisão ou restrição), com o motivo, e o id dela; `substitui` aponta a que ela troca."""
    id_decisao = id_livre(view, f"dec-{id_goal.removeprefix(PREFIXO_DO_GOAL + '-')}", usados)
    tipo = str(decisao.get(a.CAMPO_TIPO_DA_DECISION) or a.TIPO_DECISAO)
    propriedades = {a.CAMPO_TEXTO: decisao["texto"], "motivo": decisao["motivo"], a.CAMPO_TIPO_DA_DECISION: tipo}
    operacoes = [no(id_decisao, TipoNo.DECISION, str(decisao["texto"]), propriedades=propriedades), aresta(id_goal, id_decisao, TipoAresta.CONTEM)]
    if tipo == a.TIPO_DECISAO:
        operacoes.append(aresta(id_decisao, id_goal, TipoAresta.ORIENTA))
    substituida = str(decisao.get("substitui") or "")
    if substituida:
        operacoes.append(aresta(id_decisao, _decisao_do_goal(view, id_goal, substituida), TipoAresta.SUBSTITUI))
    return operacoes, id_decisao


def _decisao_do_goal(view: GrafoView, id_goal: str, id_decisao: str) -> str:
    """O id da Decision que o Goal contém ou que o orienta; a que não é dele é recusada."""
    contida = any(a_.origem_id == id_goal for a_ in view.obter_arestas_entrada(id_decisao, TipoAresta.CONTEM))
    orienta = any(a_.destino_id == id_goal for a_ in view.obter_arestas_saida(id_decisao, TipoAresta.ORIENTA))
    decisao = view.obter_no(id_decisao)
    if decisao is None or decisao.tipo != TipoNo.DECISION or not (contida or orienta):
        raise ArgumentoRecusado("a Decision que ela substitui nao e de um Decision deste Goal", {"campo": "substitui", "valor": id_decisao})
    return id_decisao


def criterios_do_goal(view: GrafoView, id_goal: str) -> dict[str, NoGrafo]:
    """Os Criterio que o Goal contém, pelo código."""
    contidos = (view.obter_no(aresta_.destino_id) for aresta_ in view.obter_arestas_saida(id_goal, TipoAresta.CONTEM))
    criterios = [no_ for no_ in contidos if no_ is not None and no_.tipo == TipoNo.CRITERIO]
    return {str(no_.obter_propriedade(a.CAMPO_CODIGO) or "").upper(): no_ for no_ in criterios}


def operacoes_de_atualizacao(id_goal: str, argumentos: Mapping[str, Any]) -> list[ItemPatch]:
    """O título e as propriedades do Goal que a chamada traz, replace a replace."""
    operacoes = [propriedade(id_goal, chave, valor) for chave, valor in propriedades_do_goal(argumentos).items()]
    if "titulo" in argumentos:
        operacoes.append(ItemPatch(OperacaoPatch.REPLACE, f"/nos/{id_goal}/{CAMPO_ROTULO}", argumentos["titulo"]))
    return operacoes
