"""Portão 2: Validação de Contratos de Permissão por Papel (Role Gate).

Escrevem no grafo três papéis. O humano passa: é o dono do grafo. O
orquestrador segue o contrato dele (kernel/papel_do_orquestrador.py). O
sistema, que é o hook, tem uma escrita só: o `status` (e o `resumo`, quando
alguém o declara) de uma Sessao que já existe. Ele não cria nó nem aresta.

Planejador, executor, revisor e árbitro saíram na fase 1: nenhum servidor
abre sessão com esses papéis, e os lotes que o banco guarda deles são
lidos no replay, que não passa pelos portões. Toda proposta nova deles é
recusada aqui, com a mensagem que diz que o papel não escreve mais.
"""

from graphow.core.falhas import ModoFalhaMAST
from graphow.core.models import GrafoEstado
from graphow.core.types import PapelAutor, TipoNo
from graphow.kernel.papel_do_orquestrador import validar_escrita_do_orquestrador
from graphow.kernel.patch_models import ItemPatch, OperacaoPatch, PropostaPatch, ResultadoValidacao

PORTAO: str = "RoleGate"
SEGMENTOS_DA_PROPRIEDADE: int = 4
PROPRIEDADES_QUE_O_HOOK_ESCREVE: frozenset[str] = frozenset({"status", "resumo"})
PAPEIS_QUE_ESCREVEM: str = "humano, orquestrador e sistema (o hook)"


class RoleGate:
    """Portão que impõe quem escreve no grafo: humano, orquestrador e o hook, nesta ordem de alcance."""

    def validar(self, proposta: PropostaPatch, estado: GrafoEstado) -> ResultadoValidacao:
        """Aprova o lote do humano, aplica o contrato ao orquestrador e ao hook, e recusa o resto."""
        if proposta.papel == PapelAutor.HUMANO:
            return ResultadoValidacao.sucesso()
        if proposta.papel == PapelAutor.ORQUESTRADOR:
            return validar_escrita_do_orquestrador(proposta, estado)
        if proposta.papel == PapelAutor.SISTEMA:
            return _validar_escrita_do_hook(proposta, estado)
        return _recusar_papel_que_nao_escreve(proposta.papel)


def _validar_escrita_do_hook(proposta: PropostaPatch, estado: GrafoEstado) -> ResultadoValidacao:
    """Cada operação do hook escreve o status ou o resumo de uma Sessao que já existe; a primeira que não escreve derruba o lote."""
    for item in proposta.operacoes:
        if not _escreve_propriedade_da_sessao(item, estado):
            return _recusar_escrita_do_hook(item)
    return ResultadoValidacao.sucesso()


def _escreve_propriedade_da_sessao(item: ItemPatch, estado: GrafoEstado) -> bool:
    """A operação grava `status` ou `resumo` em `/nos/<id>/propriedades/<chave>` de uma Sessao existente."""
    segmentos = [segmento for segmento in item.path.split("/") if segmento]
    if len(segmentos) != SEGMENTOS_DA_PROPRIEDADE or item.op not in (OperacaoPatch.ADD, OperacaoPatch.REPLACE):
        return False
    raiz, id_no, propriedades, chave = segmentos
    no = estado.nos.get(id_no)
    return (
        raiz == "nos"
        and propriedades == "propriedades"
        and chave in PROPRIEDADES_QUE_O_HOOK_ESCREVE
        and no is not None
        and no.tipo == TipoNo.SESSAO
    )


def _recusar_escrita_do_hook(item: ItemPatch) -> ResultadoValidacao:
    """Diz o que o hook escreve, para quem o configura não adivinhar."""
    return ResultadoValidacao.falha(
        f"Papel 'sistema' escreve so o status (e o resumo) de uma Sessao que ja existe; "
        f"a operacao '{item.op.value} {item.path}' esta fora disso. O hook nao cria no nem aresta",
        PORTAO,
        modo=ModoFalhaMAST.VIOLACAO_PERMISSAO_PAPEL,
    )


def _recusar_papel_que_nao_escreve(papel: PapelAutor) -> ResultadoValidacao:
    """Explica que o papel de agente saiu: quem escreve é o humano, o orquestrador e o hook."""
    return ResultadoValidacao.falha(
        f"Papel '{papel.value}' nao escreve mais no grafo: os papeis de agente sairam na fase 1. "
        f"Escrevem {PAPEIS_QUE_ESCREVEM}",
        PORTAO,
        modo=ModoFalhaMAST.VIOLACAO_PERMISSAO_PAPEL,
    )
