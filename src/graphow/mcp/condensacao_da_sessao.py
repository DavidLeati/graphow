"""O lote de `condensar_sessao`: o corpo e as origens gravados na própria Sessao.

A condensação nova mora na Sessao, em propriedades, e não numa `Note`: a Note
vira legado e a escrita passa a recusá-la (T4i2), e uma propriedade basta para
o que a condensação é, um texto sobre a sessão com a lista do que ele resume.
Condensar de novo troca as propriedades, e a condensação anterior fica no log.
As origens têm de ser nós que a própria sessão produziu: o que a sessão não
fez não é dela para resumir. A sessão pode estar encerrada ou ativa; a
ferramenta não sabe quem chama, só o id que veio.
"""

from collections.abc import Mapping
from typing import Any

from graphow.context.fechamento import (
    CAMPO_CONDENSACAO,
    CAMPO_CONDENSADA_POR,
    CAMPO_CONDENSADA_POR_PAPEL,
    CAMPO_ORIGENS_DA_CONDENSACAO,
)
from graphow.core.types import TipoAresta, TipoNo
from graphow.kernel.patch_models import ItemPatch
from graphow.mcp.construcao_operacoes import montar_operacao_definir_propriedade
from graphow.mcp.goal_do_gerente import ArgumentoRecusado
from graphow.mcp.identidade_sessao import IdentidadeSessaoMCP
from graphow.projection.graph_view import GrafoView

CAMPO_ID_DA_SESSAO: str = "id_sessao"
CAMPO_CORPO: str = "corpo"
CAMPO_ORIGENS: str = "origens"


def ids_declarados(argumentos: Mapping[str, Any], campo: str) -> tuple[str, ...]:
    """Os ids do campo, sem vazios e sem repetição, na ordem declarada."""
    brutos = argumentos.get(campo) or []
    return tuple(dict.fromkeys(str(item).strip() for item in brutos if str(item).strip()))


def operacoes_da_condensacao(view: GrafoView, argumentos: Mapping[str, Any], quem: IdentidadeSessaoMCP) -> tuple[ItemPatch, ...]:
    """As propriedades que fazem da Sessao a condensada; recusa com o campo a sessão e a origem que não servem."""
    id_sessao = str(argumentos[CAMPO_ID_DA_SESSAO])
    corpo = str(argumentos[CAMPO_CORPO]).strip()
    origens = ids_declarados(argumentos, CAMPO_ORIGENS)
    _recusar_sessao(view, id_sessao)
    _recusar_origens(view, id_sessao, origens)
    return (
        montar_operacao_definir_propriedade(id_sessao, CAMPO_CONDENSACAO, corpo),
        montar_operacao_definir_propriedade(id_sessao, CAMPO_ORIGENS_DA_CONDENSACAO, list(origens)),
        montar_operacao_definir_propriedade(id_sessao, CAMPO_CONDENSADA_POR, quem.autor),
        montar_operacao_definir_propriedade(id_sessao, CAMPO_CONDENSADA_POR_PAPEL, quem.papel.value),
    )


def _recusar_sessao(view: GrafoView, id_sessao: str) -> None:
    """A sessão tem de existir: sem ela não há o que ela tenha produzido."""
    sessao = view.obter_no(id_sessao)
    if sessao is None or sessao.tipo != TipoNo.SESSAO:
        raise ArgumentoRecusado(
            "nao ha uma Sessao com este id neste ramo: a condensacao e de uma sessao que ja gravou",
            {"campo": CAMPO_ID_DA_SESSAO, "valor": id_sessao},
        )


def _recusar_origens(view: GrafoView, id_sessao: str, origens: tuple[str, ...]) -> None:
    """Sem origem, ou com um id que a sessão não produziu, a condensação volta recusada com o id."""
    if not origens:
        raise ArgumentoRecusado(
            "uma condensacao precisa de ao menos uma origem: os ids dos nos que a sessao produziu",
            {"campo": CAMPO_ORIGENS},
        )
    produzidos = {aresta.destino_id for aresta in view.obter_arestas_saida(id_sessao, TipoAresta.PRODUZ)}
    alheio = next((id_no for id_no in origens if id_no not in produzidos), None)
    if alheio is not None:
        raise ArgumentoRecusado(
            f"a sessao '{id_sessao}' nao produziu este no: so condensa o que ela fez",
            {"campo": CAMPO_ORIGENS, "valor": alheio},
        )
