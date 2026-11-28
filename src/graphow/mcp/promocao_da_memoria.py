"""A regra de quem promove o aprendizado pela ferramenta: outra sessão, no Projeto autônomo.

O servidor MCP roda com o papel humano, e o kernel não distingue o dono da
sessão do Claude Code dele: a regra mora aqui. No Projeto em modo `autonomo`,
uma sessão promove ao Projeto o que outra registrou; a que registrou não
promove o próprio aprendizado. No `supervisionado`, e para o global em
qualquer modo, a promoção é feita na tela de Memória, pelo dono, e a
ferramenta recusa com a mensagem que diz isso. O modo é o do Projeto
(`core/modo_do_projeto.py`), lido sem gravar.

A proposta que a conferência da verificação retirou (`retirado_na_verificacao`)
não se promove em modo nenhum: a ferramenta a recusa e cita a verificação.

Promover grava o `vale_para` ao Projeto e quem promoveu, com que papel e de
que sessão. A sessão que promove pode ainda não ter Sessao no grafo (ela nasce
na primeira escrita de memória): o que não existe não produziu nada, e o id
fica gravado em `promovido_na_sessao`.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from graphow.context.alcance_do_aprendizado import projeto_de_origem
from graphow.context.memoria import ja_vale_para
from graphow.core.modo_do_projeto import MODO_AUTONOMO
from graphow.core.orquestracao import CAMPO_RETIRADO_NA_VERIFICACAO
from graphow.core.types import TipoAresta, TipoNo
from graphow.kernel.patch_models import ItemPatch
from graphow.mcp.construcao_operacoes import (
    EspecificacaoAresta,
    montar_operacao_criar_aresta,
    montar_operacao_definir_propriedade,
)
from graphow.mcp.goal_do_gerente import ArgumentoRecusado
from graphow.mcp.identidade_sessao import IdentidadeSessaoMCP
from graphow.orquestrador.modo_do_laco import modo_do_goal
from graphow.projection.graph_view import GrafoView

ALVO_PROJETO: str = "projeto"
ALVO_GLOBAL: str = "global"
CAMPO_ID_DO_APRENDIZADO: str = "id_aprendizado"
CAMPO_ID_DA_SESSAO: str = "id_sessao"
CAMPO_ALVO: str = "alvo"
CAMPO_PROMOVIDO_POR: str = "promovido_por"
CAMPO_PROMOVIDO_POR_PAPEL: str = "promovido_por_papel"
CAMPO_PROMOVIDO_NA_SESSAO: str = "promovido_na_sessao"
NA_TELA: str = "a promocao e feita na tela de Memoria, pelo dono"


@dataclass(frozen=True)
class PromocaoPedida:
    """O lote da promoção e o Projeto que ela alcança; sem operação quando o aprendizado já vale para ele."""

    operacoes: tuple[ItemPatch, ...]
    projeto: str


def promocao_pedida(view: GrafoView, argumentos: Mapping[str, Any], quem: IdentidadeSessaoMCP) -> PromocaoPedida:
    """A promoção ao Projeto do aprendizado, com a proveniência; recusa com o campo o que a regra não deixa."""
    id_aprendizado = str(argumentos[CAMPO_ID_DO_APRENDIZADO])
    id_sessao = str(argumentos[CAMPO_ID_DA_SESSAO])
    _recusar_global(str(argumentos[CAMPO_ALVO]))
    _recusar_aprendizado_que_nao_existe(view, id_aprendizado)
    _recusar_retirado(view, id_aprendizado)
    projeto = _projeto_que_recebe(view, id_aprendizado)
    _recusar_modo_supervisionado(view, projeto)
    _recusar_sessao_que_nao_serve(view, id_sessao, id_aprendizado)
    if ja_vale_para(id_aprendizado, projeto, view):
        return PromocaoPedida((), projeto)
    return PromocaoPedida(
        (
            _vale_para(id_aprendizado, projeto),
            montar_operacao_definir_propriedade(id_aprendizado, CAMPO_PROMOVIDO_POR, quem.autor),
            montar_operacao_definir_propriedade(id_aprendizado, CAMPO_PROMOVIDO_POR_PAPEL, quem.papel.value),
            montar_operacao_definir_propriedade(id_aprendizado, CAMPO_PROMOVIDO_NA_SESSAO, id_sessao),
        ),
        projeto,
    )


def _vale_para(id_aprendizado: str, projeto: str) -> ItemPatch:
    """A aresta de alcance do aprendizado ao Projeto."""
    return montar_operacao_criar_aresta(
        EspecificacaoAresta(
            id=f"vale-{id_aprendizado}-{projeto}",
            origem_id=id_aprendizado,
            destino_id=projeto,
            tipo=TipoAresta.VALE_PARA,
        )
    )


def _recusar_global(alvo: str) -> None:
    """O global é da tela, em qualquer modo."""
    if alvo == ALVO_GLOBAL:
        raise ArgumentoRecusado(
            f"a promocao ao global nao e da ferramenta, em nenhum modo: {NA_TELA}",
            {"campo": CAMPO_ALVO, "valor": ALVO_GLOBAL},
        )


def _recusar_aprendizado_que_nao_existe(view: GrafoView, id_aprendizado: str) -> None:
    """O id tem de ser de um Aprendizado deste ramo."""
    no = view.obter_no(id_aprendizado)
    if no is None or no.tipo != TipoNo.APRENDIZADO:
        raise ArgumentoRecusado(
            "nao ha um Aprendizado com este id neste ramo",
            {"campo": CAMPO_ID_DO_APRENDIZADO, "valor": id_aprendizado},
        )


def _recusar_retirado(view: GrafoView, id_aprendizado: str) -> None:
    """A proposta que uma conferência retirou, por falsa, não se promove: a mensagem diz qual verificação."""
    no = view.obter_no(id_aprendizado)
    retirado = no.obter_propriedade(CAMPO_RETIRADO_NA_VERIFICACAO) if no is not None else None
    if retirado is not None:
        raise ArgumentoRecusado(
            f"o aprendizado foi retirado na verificacao {retirado}, que o deu por falso: nao se promove",
            {"campo": CAMPO_ID_DO_APRENDIZADO, "valor": id_aprendizado},
        )


def _projeto_que_recebe(view: GrafoView, id_aprendizado: str) -> str:
    """O Projeto de origem, ou a recusa de quem não tem um: sem ele não há de quem ler o modo."""
    projeto = projeto_de_origem(id_aprendizado, view)
    if not projeto:
        raise ArgumentoRecusado(
            f"o aprendizado nao nasceu sob um Projeto, e sem Projeto nao ha modo a ler: {NA_TELA}",
            {"campo": CAMPO_ID_DO_APRENDIZADO, "valor": id_aprendizado},
        )
    return projeto


def _recusar_modo_supervisionado(view: GrafoView, projeto: str) -> None:
    """Só o Projeto autônomo deixa uma sessão promover."""
    escolhido = modo_do_goal(view, projeto, None)
    if escolhido.modo != MODO_AUTONOMO:
        raise ArgumentoRecusado(
            f"o Projeto '{projeto}' esta no modo {escolhido.modo}: {NA_TELA}",
            {"campo": CAMPO_ALVO, "valor": ALVO_PROJETO},
        )


def _recusar_sessao_que_nao_serve(view: GrafoView, id_sessao: str, id_aprendizado: str) -> None:
    """A sessão que promove não é a que produziu o aprendizado, e a que já existe é do mesmo Projeto."""
    sessao = view.obter_no(id_sessao)
    if sessao is None:
        return
    if sessao.tipo != TipoNo.SESSAO:
        raise ArgumentoRecusado(
            f"o id ja e de um no {sessao.tipo.value}, e nao de uma Sessao",
            {"campo": CAMPO_ID_DA_SESSAO, "valor": id_sessao},
        )
    produzidos = {aresta.destino_id for aresta in view.obter_arestas_saida(id_sessao, TipoAresta.PRODUZ)}
    if id_aprendizado in produzidos:
        raise ArgumentoRecusado(
            "a sessao que registrou o aprendizado nao o promove: outra sessao promove",
            {"campo": CAMPO_ID_DA_SESSAO, "valor": id_sessao},
        )
    do_projeto, projeto = projeto_de_origem(id_sessao, view), projeto_de_origem(id_aprendizado, view)
    if do_projeto and do_projeto != projeto:
        raise ArgumentoRecusado(
            f"a sessao e do Projeto '{do_projeto}', e o aprendizado e do '{projeto}'",
            {"campo": CAMPO_ID_DA_SESSAO, "valor": id_sessao},
        )
