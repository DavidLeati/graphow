"""O papel `orquestrador`: o laço em código que grava o livro-razão do Goal que ele conduz.

Os agentes deixaram de escrever no grafo. O planejador, o executor e o
verificador devolvem JSON validado por schema, e é o `graphow orquestrar` quem
grava o Goal, as fatias, os commits e as verificações. Ele é o único escritor
do Goal e é código testável, então o RoleGate não lhe aplica a matriz que
policiava agentes concorrentes: posse de Task, gestos da política de
governança (fechar o Goal, aprovar o que o laço decidiu) e o veredito de
revisor por Task, que a verificação do Goal substitui.

O alcance é o Goal que o lote conduz, que o lote declara (`goal_conduzido`):
o Goal, a Sessao do orquestrador para ele (`orq-sessao-<id do Goal>`), o que
essa Sessao produz e a contenção dela (o Setor e o Projeto acima). Toda
escrita e toda aresta do lote ficam aí dentro: um lote do Goal A não escreve
no Goal B, não liga um nó dele a uma Decision do humano nem a uma Task de
outro Goal, e não cria aresta que o laço não usa. O Goal precisa ser conduzido
(ter a configuração do laço), ou nascer ou ser adotado no próprio lote: adotar
o Goal do gerente é gravar nele a spec e essa configuração. Dentro do alcance,
ele edita só os nós que criou e o Goal que conduz; a Decision e a Constraint
do humano, o Setor e o Projeto dele ficam como estão.

Os critérios e as decisões do Goal (o que escopa ou orienta o Goal) entram no
alcance por uma porta estreita, mesmo quando o gerente os gravou: o achado da
verificação pode ferir um deles (`fere`), e o commit dos testes de aceite pode
derivar de um critério (`deriva_de`). No Critério do humano o orquestrador
escreve só o que as verificações e o aceite lhe dão (o estado, os testes, a
checagem); o código, o texto e o tipo de verificação continuam do humano.

O Goal sem a Sessao (que o lote também não cria) segue a forma nova, e as duas
formas não se misturam num lote: o alcance é o Goal, o que ele contém por `contem`
e `decompoe` e o Projeto acima dele (kernel/alcance_do_goal.py), e ali nada
produz. Nada se afrouxa: a Decision e o Critério que o gerente gravou seguem só
dele, e a porta estreita, as derivadas e as reservas valem como na forma antiga.
O Projeto só ganha `repositorio` do orquestrador se o hook o criou (`sistema`).

Ficam com o humano as reservas que o laço nunca precisa, e o contrato as recusa
explicitamente: a `Governanca` e a política ou a autonomia do Projeto, o
alcance de um Aprendizado (promover), a aprovação do plano do próprio
orquestrador (`aprovacao_do_plano`, o portão do humano), e encerrar uma
Question, que é responder ao que o executor perguntou. O orquestrador também
não remove nada: o livro-razão dele só cresce. Nenhum servidor MCP abre sessão
com este papel (mcp/identidade_sessao.py), e é por isso que ele pode ser largo.
"""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from graphow.core.aceite import PROPRIEDADES_DERIVADAS_DO_CRITERIO
from graphow.core.falhas import ModoFalhaMAST
from graphow.core.models import GrafoEstado, NoGrafo
from graphow.core.repositorio import CAMPO_REPOSITORIO
from graphow.core.types import PapelAutor, StatusQuestion, TipoAresta, TipoNo
from graphow.kernel.alcance_do_goal import AlcanceDoGoal, acima_de
from graphow.kernel.matriz_papeis import (
    PROPRIEDADES_DE_APRENDIZADO_RESERVADAS_AO_HUMANO,
    PROPRIEDADES_DE_PROJETO_RESERVADAS_AO_HUMANO,
)
from graphow.kernel.patch_models import ItemPatch, OperacaoPatch, PropostaPatch, ResultadoValidacao

PORTAO: str = "RoleGate"
# O portão do plano do `graphow orquestrar`, no Goal: só o humano o escreve.
CAMPO_APROVACAO_DO_PLANO: str = "aprovacao_do_plano"
# O Goal conduzido pelo orquestrador traz a configuração do laço; adotá-lo é
# gravar nele só a spec e essa configuração.
CAMPO_DA_CONDUCAO: str = "orquestracao"
PROPRIEDADES_DA_ADOCAO: frozenset[str] = frozenset({"spec", CAMPO_DA_CONDUCAO})
SEGMENTOS_DO_ELEMENTO: int = 2
SEGMENTOS_DA_PROPRIEDADE: int = 4
CAMPO_STATUS: str = "status"

TIPOS_CRIADOS_PELO_ORQUESTRADOR: frozenset[TipoNo] = frozenset(
    {
        TipoNo.PROJETO,
        TipoNo.SETOR,
        TipoNo.SESSAO,
        TipoNo.GOAL,
        TipoNo.TASK,
        TipoNo.DECISION,
        TipoNo.CONSTRAINT,
        TipoNo.QUESTION,
        TipoNo.ARTIFACT,
        TipoNo.EVIDENCE,
        TipoNo.NOTE,
        TipoNo.CRITERIO,
        TipoNo.ACHADO,
    }
)

# O que cada tipo guarda que só o humano escreve, nem na criação nem depois.
PROPRIEDADES_RESERVADAS_POR_TIPO: Mapping[TipoNo, frozenset[str]] = {
    TipoNo.PROJETO: PROPRIEDADES_DE_PROJETO_RESERVADAS_AO_HUMANO,
    TipoNo.GOAL: frozenset({CAMPO_APROVACAO_DO_PLANO}),
    TipoNo.APRENDIZADO: PROPRIEDADES_DE_APRENDIZADO_RESERVADAS_AO_HUMANO,
}

# Promover memória é do humano; a aresta que a promove fica fora do laço.
ARESTAS_NEGADAS_AO_ORQUESTRADOR: frozenset[TipoAresta] = frozenset({TipoAresta.VALE_PARA})
# As arestas que o livro-razão do Goal usa; nenhuma outra (substitui, motivada_por...) é do laço.
ARESTAS_DO_ORQUESTRADOR: frozenset[TipoAresta] = frozenset(
    {
        TipoAresta.PRODUZ, TipoAresta.CONTEM, TipoAresta.ESCOPA, TipoAresta.ORIENTA, TipoAresta.DECOMPOE,
        TipoAresta.DEPENDE_DE, TipoAresta.DERIVA_DE, TipoAresta.BLOQUEIA, TipoAresta.FERE,
    }
)
# As arestas que chegam a um critério ou a uma decisão do Goal fora da Sessao do
# orquestrador, e o tipo do nó a que cada uma pode chegar.
ARESTAS_ATE_O_QUE_GOVERNA_O_GOAL: Mapping[str, frozenset[TipoNo]] = {
    TipoAresta.FERE.value: frozenset({TipoNo.CRITERIO, TipoNo.DECISION}),
    TipoAresta.DERIVA_DE.value: frozenset({TipoNo.CRITERIO}),
}
ARESTAS_QUE_GOVERNAM_O_GOAL: frozenset[str] = frozenset({TipoAresta.ESCOPA.value, TipoAresta.ORIENTA.value})
PREFIXO_DA_SESSAO_DO_GOAL: str = "orq-sessao-"


def sessao_do_goal(id_goal: str) -> str:
    """A Sessao do orquestrador que produz o que ele grava do Goal."""
    return f"{PREFIXO_DA_SESSAO_DO_GOAL}{id_goal}"


@dataclass(frozen=True)
class _Lote:
    """O estado de antes, o Goal que o lote conduz e o alcance dele, com o que o próprio lote cria e liga."""

    estado: GrafoEstado
    goal: str
    criados: frozenset[str]
    produzidos: frozenset[str]
    contencao: frozenset[str]
    conduzido: bool
    governam: frozenset[str] = frozenset()
    alcance: AlcanceDoGoal | None = None
    tipos_novos: Mapping[str, TipoNo] = field(default_factory=dict)

    @property
    def sessao(self) -> str:
        """A Sessao do orquestrador para o Goal do lote."""
        return sessao_do_goal(self.goal)

    def e_do_orquestrador(self, id_no: str) -> bool:
        """O nó nasce neste lote ou foi criado pelo orquestrador."""
        no = self.estado.nos.get(id_no)
        return id_no in self.criados or (no is not None and no.proveniencia.papel == PapelAutor.ORQUESTRADOR.value)

    def dentro(self, id_no: str) -> bool:
        """O nó é o Goal do lote, a Sessao dele, algo que ela produz ou a contenção dela (sem Sessao: o que o Goal contém e o Projeto)."""
        if self.alcance is not None:
            return self.alcance.dentro(id_no)
        return id_no in (self.goal, self.sessao) or id_no in self.produzidos or id_no in self.contencao


def validar_escrita_do_orquestrador(proposta: PropostaPatch, estado: GrafoEstado) -> ResultadoValidacao:
    """Aprova o lote do orquestrador, salvo a primeira operação fora do Goal que ele conduz ou numa reserva do humano."""
    if not proposta.goal_conduzido:
        return _recusar_lote("o lote do orquestrador diz o Goal que conduz (goal_conduzido)")
    lote = _montar_lote(proposta, estado, proposta.goal_conduzido)
    if not lote.conduzido:
        return _recusar_lote(
            f"o Goal '{lote.goal}' nao e conduzido pelo orquestrador: o lote nao o cria, nao o adota e ele nao tem 'orquestracao'"
        )
    for item in proposta.operacoes:
        segmentos = tuple(segmento for segmento in item.path.split("/") if segmento)
        motivo = _motivo_da_recusa(segmentos, item, lote)
        if motivo:
            return _recusar(motivo, item)
    return ResultadoValidacao.sucesso()


def _montar_lote(proposta: PropostaPatch, estado: GrafoEstado, goal: str) -> _Lote:
    """O lote com o alcance do Goal: o que a Sessao dele produz e a contenção acima dela, ou, sem a Sessao, o que o Goal contém."""
    criados = frozenset(
        item.path.split("/")[2] for item in proposta.operacoes
        if item.op == OperacaoPatch.ADD and item.path.startswith("/nos/") and item.path.count("/") == SEGMENTOS_DO_ELEMENTO
    )
    novas, tipos = list(_arestas_novas(proposta)), _tipos_dos_criados(proposta)
    arestas = [*((a.tipo.value, a.origem_id, a.destino_id) for a in estado.arestas.values()), *novas]
    sessao = sessao_do_goal(goal)
    goal_existente = estado.nos.get(goal)
    adota = any(item.path == f"/nos/{goal}/propriedades/{CAMPO_DA_CONDUCAO}" for item in proposta.operacoes)
    conduzido = goal in criados or adota or (goal_existente is not None and CAMPO_DA_CONDUCAO in goal_existente.propriedades)
    governam = frozenset(origem for tipo, origem, destino in arestas if tipo in ARESTAS_QUE_GOVERNAM_O_GOAL and destino == goal)
    if sessao not in criados and sessao not in estado.nos:
        alcance = AlcanceDoGoal.montar(goal, estado, novas, criados=criados)
        return _Lote(estado, goal, criados, frozenset(), alcance.acima, conduzido, governam | alcance.contidos, alcance, tipos)
    produzidos = frozenset(destino for tipo, origem, destino in arestas if tipo == TipoAresta.PRODUZ.value and origem == sessao)
    return _Lote(estado, goal, criados, produzidos, acima_de(sessao, arestas), conduzido, governam, tipos_novos=tipos)


def _arestas_novas(proposta: PropostaPatch) -> Iterable[tuple[str, str, str]]:
    """As arestas que o lote cria, como (tipo, origem, destino)."""
    for item in proposta.operacoes:
        valor = item.value if isinstance(item.value, dict) else {}
        if item.op == OperacaoPatch.ADD and item.path.startswith("/arestas/") and valor:
            yield str(valor.get("tipo", "")), str(valor.get("origem_id", "")), str(valor.get("destino_id", ""))


def _motivo_da_recusa(segmentos: Sequence[str], item: ItemPatch, lote: _Lote) -> str:
    """Por que a operação fica fora do contrato do orquestrador; vazio quando ela cabe nele."""
    if len(segmentos) < SEGMENTOS_DO_ELEMENTO:
        return ""
    if item.op == OperacaoPatch.REMOVE and len(segmentos) == SEGMENTOS_DO_ELEMENTO:
        return "o orquestrador nao remove nos nem arestas: o livro-razao dele so cresce"
    if segmentos[0] == "arestas":
        return _motivo_na_aresta(segmentos, item, lote)
    if len(segmentos) == SEGMENTOS_DO_ELEMENTO:
        return _motivo_fora_do_goal(segmentos[1], lote, "nasce") or _motivo_na_criacao(item.value)
    no = lote.estado.nos.get(segmentos[1])
    if no is None:
        return _motivo_no_criado_no_lote(segmentos, item, lote)
    if no.tipo == TipoNo.GOVERNANCA:
        return "a Governanca e do humano"
    if _derivada_do_criterio_do_goal(no, segmentos, lote):
        return ""
    return (
        _motivo_fora_do_goal(no.id, lote, "esta")
        or _motivo_de_alcance(no, segmentos, lote)
        or _motivo_na_propriedade(no.tipo, segmentos, item)
    )


def _motivo_no_criado_no_lote(segmentos: Sequence[str], item: ItemPatch, lote: _Lote) -> str:
    """A propriedade que outra operação do lote põe num nó que o próprio lote cria vale a reserva do tipo dele, como se ele já existisse."""
    tipo = lote.tipos_novos.get(segmentos[1])
    return _motivo_na_propriedade(tipo, segmentos, item) if tipo is not None else ""


def _tipos_dos_criados(proposta: PropostaPatch) -> dict[str, TipoNo]:
    """O tipo de cada nó que o lote cria, pelo valor da operação; o tipo que a ontologia não conhece fica de fora."""
    criacoes = ((item.path.split("/")[2], item.value) for item in proposta.operacoes if _cria_no(item))
    return {id_no: tipo for id_no, valor in criacoes if (tipo := _tipo_do_no(valor)) is not None}


def _cria_no(item: ItemPatch) -> bool:
    """A operação cria um nó inteiro (`add /nos/<id>`)."""
    return item.op == OperacaoPatch.ADD and item.path.startswith("/nos/") and item.path.count("/") == SEGMENTOS_DO_ELEMENTO


def _tipo_do_no(valor: Any) -> TipoNo | None:
    """O tipo que o valor de um nó diz; None quando ele não diz um que a ontologia conhece."""
    try:
        return TipoNo(valor.get("tipo")) if isinstance(valor, dict) else None
    except ValueError:
        return None


def _motivo_fora_do_goal(id_no: str, lote: _Lote, verbo: str) -> str:
    """O nó que fica fora do Goal que o lote conduz: nem o Goal, nem a Sessao dele, nem o que ela produz ou a contém."""
    if lote.dentro(id_no):
        return ""
    if lote.alcance is not None:
        return f"'{id_no}' {verbo} fora do Goal que o lote conduz ({lote.goal}): so o Goal, o que ele contem e o Projeto acima dele"
    return f"'{id_no}' {verbo} fora do Goal que o lote conduz ({lote.goal}): so o Goal, a Sessao {lote.sessao}, o que ela produz e a contencao dela"


def _motivo_de_alcance(no: NoGrafo, segmentos: Sequence[str], lote: _Lote) -> str:
    """O orquestrador edita só o que criou e o Goal que conduz (o que tem `orquestracao`).

    Adotar o Goal que o gerente gravou é gravar nele `spec` e `orquestracao`;
    depois disso o Goal é conduzido. O rótulo e as propriedades de qualquer
    outro nó (a Decision e a Constraint do humano, o Setor, o Projeto) são de
    quem os criou. A exceção do Projeto é a raiz do repositório dele, que o
    laço grava uma vez, no Projeto do hook que ainda não a diz (T4f2).
    """
    if lote.e_do_orquestrador(no.id):
        return ""
    chave = segmentos[-1] if len(segmentos) == SEGMENTOS_DA_PROPRIEDADE else ""
    conduzido = CAMPO_DA_CONDUCAO in no.propriedades
    if no.tipo == TipoNo.GOAL and chave and (conduzido or chave in PROPRIEDADES_DA_ADOCAO):
        return ""
    if _adota_o_repositorio(no, chave, lote):
        return ""
    papel = no.proveniencia.papel or "outro autor"
    return f"o orquestrador so edita os nos que criou e o Goal que conduz; '{no.id}' ({no.tipo.value}) e de {papel}"


def _adota_o_repositorio(no: NoGrafo, chave: str, lote: _Lote) -> bool:
    """O Projeto do hook (papel `sistema`) que contém o Goal do lote e ainda não diz o repositório ganha a raiz dele, uma vez."""
    do_hook = no.proveniencia.papel == PapelAutor.SISTEMA.value
    return do_hook and no.tipo == TipoNo.PROJETO and chave == CAMPO_REPOSITORIO and no.id in lote.contencao and not no.propriedades.get(CAMPO_REPOSITORIO)


def _derivada_do_criterio_do_goal(no: NoGrafo, segmentos: Sequence[str], lote: _Lote) -> bool:
    """A escrita é de uma propriedade derivada (estado, testes, checagem) de um Critério que escopa o Goal do lote."""
    chave = segmentos[-1] if len(segmentos) == SEGMENTOS_DA_PROPRIEDADE else ""
    return no.tipo == TipoNo.CRITERIO and no.id in lote.governam and chave in PROPRIEDADES_DERIVADAS_DO_CRITERIO


def _chega_ao_que_governa_o_goal(tipo: str, destino: str, lote: _Lote) -> bool:
    """A aresta `fere` ou `deriva_de` chega a um critério (ou, a `fere`, a uma decisão) que escopa ou orienta o Goal."""
    no = lote.estado.nos.get(destino)
    return no is not None and destino in lote.governam and no.tipo in ARESTAS_ATE_O_QUE_GOVERNA_O_GOAL.get(tipo, frozenset())


def _motivo_na_aresta(segmentos: Sequence[str], item: ItemPatch, lote: _Lote) -> str:
    """A aresta nova é das que o laço usa, com as duas pontas no Goal do lote; a que já existe não se edita."""
    if item.op != OperacaoPatch.ADD or len(segmentos) != SEGMENTOS_DO_ELEMENTO:
        return "o orquestrador nao edita aresta: ela nasce inteira e fica como nasceu"
    valor = item.value if isinstance(item.value, dict) else {}
    tipo, origem, destino = str(valor.get("tipo", "")), str(valor.get("origem_id", "")), str(valor.get("destino_id", ""))
    if tipo in {negada.value for negada in ARESTAS_NEGADAS_AO_ORQUESTRADOR}:
        return f"a aresta '{tipo}' promove memoria, e promover e do humano"
    if tipo not in {usada.value for usada in ARESTAS_DO_ORQUESTRADOR}:
        return f"o orquestrador nao cria aresta '{tipo}': o livro-razao do Goal nao a usa"
    governa = _chega_ao_que_governa_o_goal(tipo, destino, lote)
    if lote.alcance is not None:
        return lote.alcance.motivo_da_aresta(tipo, origem, destino, governa=governa)
    fora = next((ponta for ponta in (origem, destino) if not lote.dentro(ponta) and not (governa and ponta == destino)), "")
    if fora:
        return f"a aresta {tipo} liga {origem} a {destino}, e '{fora}' esta fora do Goal que o lote conduz ({lote.goal})"
    if tipo == TipoAresta.PRODUZ.value and origem != lote.sessao:
        return f"no Goal {lote.goal}, so a Sessao {lote.sessao} produz"
    if tipo == TipoAresta.CONTEM.value and destino not in (lote.contencao | {lote.sessao}):
        return f"a aresta contem liga so a contencao da Sessao {lote.sessao}"
    return ""


def _motivo_na_criacao(valor: Any) -> str:
    """O nó que o laço cria é de um tipo dele e nasce sem o que só o humano escreve."""
    if not isinstance(valor, dict):
        return ""
    try:
        tipo = TipoNo(valor.get("tipo"))
    except ValueError:
        return ""
    if tipo not in TIPOS_CRIADOS_PELO_ORQUESTRADOR:
        return f"o orquestrador nao cria no do tipo '{tipo.value}'"
    propriedades = valor.get("propriedades") if isinstance(valor.get("propriedades"), dict) else {}
    reservadas = PROPRIEDADES_RESERVADAS_POR_TIPO.get(tipo, frozenset()) & set(propriedades)
    if reservadas:
        return f"'{', '.join(sorted(reservadas))}' num {tipo.value} e do humano"
    status = str(propriedades.get(CAMPO_STATUS, StatusQuestion.ABERTA.value))
    if tipo == TipoNo.QUESTION and status != StatusQuestion.ABERTA.value:
        return "a Question nasce aberta: responder e do humano"
    return ""


def _motivo_na_propriedade(tipo: TipoNo, segmentos: Sequence[str], item: ItemPatch) -> str:
    """A propriedade reservada do tipo, ou o status que encerra a dúvida."""
    if len(segmentos) != SEGMENTOS_DA_PROPRIEDADE:
        return ""
    chave = segmentos[-1]
    if chave in PROPRIEDADES_RESERVADAS_POR_TIPO.get(tipo, frozenset()):
        return f"'{chave}' num {tipo.value} e do humano"
    encerra = item.op == OperacaoPatch.REMOVE or str(item.value) != StatusQuestion.ABERTA.value
    if tipo == TipoNo.QUESTION and chave == CAMPO_STATUS and encerra:
        return "encerrar a Question e responder ao executor, e responder e do humano"
    return ""


def _recusar_lote(motivo: str) -> ResultadoValidacao:
    """A recusa do lote inteiro, antes de olhar as operações."""
    return ResultadoValidacao.falha(f"Papel 'orquestrador': {motivo}", PORTAO, modo=ModoFalhaMAST.VIOLACAO_PERMISSAO_PAPEL)


def _recusar(motivo: str, item: ItemPatch) -> ResultadoValidacao:
    """A recusa com o caminho da operação, para o laço registrar o defeito dele."""
    return ResultadoValidacao.falha(
        f"Papel 'orquestrador': {motivo}",
        PORTAO,
        {"path": item.path},
        modo=ModoFalhaMAST.VIOLACAO_PERMISSAO_PAPEL,
    )
