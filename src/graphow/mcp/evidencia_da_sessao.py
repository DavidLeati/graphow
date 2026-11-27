"""A Evidence que a sessão grava: o ponteiro inteiro, conferido antes de o lote chegar ao kernel.

O kernel exige o ponteiro inteiro da Evidence que cita `linhas`, `local` ou
`trecho` (kernel/localizacao.py) e a âncora (`commit` ou `sha256`) da que foi
lida num arquivo (kernel/ancora_da_evidencia.py), e segue sendo a autoridade:
o que ele recusa volta com o modo de falha. Aqui a ferramenta só confere antes,
com as mesmas funções do kernel, para a recusa nomear o campo que falta
(`campo=linhas`) em vez de um nó que o agente não escreveu. A Evidence pende
da Sessao por `produz`.

O ponteiro tem duas formas, e uma só vale por vez: a de arquivo (`arquivo`,
`linhas`, `trecho` e `commit` ou `sha256`) e a de fonte (`fonte`, `trecho` e,
opcional, `local`).
"""

from collections.abc import Mapping, Sequence
import re
from typing import Any

from graphow.core.orquestracao import ler_texto
from graphow.core.types import TipoAresta, TipoNo
from graphow.kernel.ancora_da_evidencia import CAMPO_COMMIT, CAMPO_SHA256, diagnosticar_ancora_da_evidencia
from graphow.kernel.localizacao import CAMPO_ARQUIVO, CAMPO_FONTE, CAMPO_LINHAS, CAMPO_LOCAL, CAMPO_TRECHO, diagnosticar_localizacao
from graphow.kernel.patch_models import ItemPatch
from graphow.mcp.construcao_operacoes import EspecificacaoNo, montar_operacao_criar_no
from graphow.mcp.goal_do_gerente import ArgumentoRecusado, id_livre
from graphow.orquestrador.livro_razao import aresta
from graphow.projection.graph_view import GrafoView

CAMPO_AFIRMACAO: str = "afirmacao"
CAMPOS_DO_PONTEIRO: tuple[str, ...] = (CAMPO_ARQUIVO, CAMPO_LINHAS, CAMPO_TRECHO, CAMPO_COMMIT, CAMPO_SHA256, CAMPO_FONTE, CAMPO_LOCAL)
PRIMEIRO_CAMPO_CITADO: re.Pattern[str] = re.compile(r"'(\w+)'")


def ponteiro_da_evidencia(item: Mapping[str, Any]) -> dict[str, Any]:
    """Os campos do ponteiro que o item traz com algum valor; texto em branco conta como ausente."""
    return {campo: item[campo] for campo in CAMPOS_DO_PONTEIRO if campo in item and (not isinstance(item[campo], str) or item[campo].strip())}


def recusar_ponteiro_incompleto(item: Mapping[str, Any], papel: str, caminho: str = "") -> None:
    """Recusa o item cujo ponteiro está pela metade, nomeando o que falta; o `caminho` diz onde o item mora no pedido."""
    ponteiro = ponteiro_da_evidencia(item)
    problema = diagnosticar_localizacao(ponteiro)
    if problema is None and ler_texto(ponteiro, CAMPO_ARQUIVO):
        problema = diagnosticar_ancora_da_evidencia(papel, ponteiro)
    if problema is None:
        return
    citado = PRIMEIRO_CAMPO_CITADO.search(problema)
    campo = f"{caminho}{citado.group(1) if citado else CAMPO_FONTE}"
    raise ArgumentoRecusado(f"{caminho}{problema}", {"campo": campo})


def recusar_ponteiros_incompletos(itens: Sequence[Mapping[str, Any]], papel: str, campo: str) -> None:
    """A conferência de cada Evidence embutida no pedido, com o `campo[i].` no nome do que falta."""
    for indice, item in enumerate(itens):
        recusar_ponteiro_incompleto(item, papel, f"{campo}[{indice}].")


def operacoes_da_evidencia(id_evidencia: str, item: Mapping[str, Any], id_sessao: str) -> list[ItemPatch]:
    """A Evidence com o ponteiro nas propriedades e o `produz` que a pendura na Sessao."""
    especificacao = EspecificacaoNo(
        id=id_evidencia,
        tipo=TipoNo.EVIDENCE,
        rotulo=str(item[CAMPO_AFIRMACAO]).strip(),
        propriedades=ponteiro_da_evidencia(item),
    )
    return [montar_operacao_criar_no(especificacao), aresta(id_sessao, id_evidencia, TipoAresta.PRODUZ)]


def id_da_evidencia(view: GrafoView, id_sessao: str, usados: Sequence[str] = ()) -> str:
    """`ev-<sessao>-<n>`: o primeiro número livre no grafo e no lote."""
    return id_livre(view, f"ev-{id_sessao}", usados)
