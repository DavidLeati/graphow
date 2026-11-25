"""A seção Aprendizados Aplicaveis: os aprendizados que alcançam o alvo, por herança, por léxico ou por índice.

Nada condensado voltava ao agente: conhecimento antigo só reaparecia por descida
na hierarquia ou por busca textual, e o agente precisava saber a palavra para
reencontrar o que aprendeu. A seção monta a memória em três passos, do mais
barato ao mais caro. A herança pela hierarquia resolve o mesmo projeto ou setor
sem busca nenhuma, como as restrições herdadas. O casamento lexical cobre o
aprendizado promovido a outro lugar do mesmo projeto cujo texto casa com o alvo
em ao menos duas palavras, ordenado pela raridade delas entre os vigentes. O
índice semântico é injetável e nulo por padrão: sem configurar, não custa nada
e não traz dependência. A leitura de cada Aprendizado (alcance, origem,
substituição e a linha que a vista carrega) fica em `context/memoria.py`.

Nem toda linha vai inteira. Com vinte aprendizados promovidos num projeto, toda
tarefa dele herdava vinte linhas com como aplicar e origem, e a seção sozinha
consumia o orçamento. A linha inteira fica para o que casa com o texto do alvo,
até um limite por herança; o resto vai só com a afirmação, e `expandir_no` traz
o que faltar. O que chega por léxico ou por índice já casou, e vai inteiro.
Entre os que casam igual, o mais recente vem primeiro: quando o grupo encolhe
sob orçamento, sobrevive o que casa mais e o que foi aprendido por último,
não o de identificador menor.
"""

from abc import ABC, abstractmethod
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from fractions import Fraction

from graphow.context.exploracao import DirecaoTravessia, ExploradorSubgrafo, PedidoExploracao
from graphow.context.alcance_do_aprendizado import alcances_efetivos
from graphow.context.memoria import (
    ALCANCE_GLOBAL,
    aprendizados_vigentes,
    formatar_aprendizado,
    formatar_aprendizado_curto,
)
from graphow.context.secoes import GrupoDeLinhas, PrioridadeRetencao, SecaoContexto
from graphow.core.models import NoGrafo
from graphow.core.ontologia import ARESTAS_DE_CONTENCAO
from graphow.kernel.rastreio_projeto import RastreadorProjetoAncestral
from graphow.projection.graph_view import GrafoView
from graphow.projection.ranking_busca import contar_palavras_casadas, palavras_casadas, palavras_significativas

TITULO_APRENDIZADOS: str = "Aprendizados Aplicaveis"
ORDEM_DE_EXIBICAO_DOS_APRENDIZADOS: int = 2
CAMPO_DESCRICAO: str = "descricao"
PROFUNDIDADE_DA_HERANCA: int = 8
LIMITE_DE_CASAMENTOS_LEXICAIS: int = 5
LIMITE_DE_LINHAS_INTEIRAS_POR_HERANCA: int = 5
MINIMO_DE_PALAVRAS_CASADAS: int = 2
SUFIXO_DE_LINHAS_CURTAS: str = "linhas curtas: expandir_no traz como aplicar e origem"
MECANISMO_HERANCA: str = "heranca"
MECANISMO_LEXICO: str = "lexico"
MECANISMO_SEMANTICO: str = "semantico"


class IndiceSemantico(ABC):
    """Recuperação por sentido, para quando herança e léxico não atravessam projetos.

    É opcional e injetável, no padrão da telemetria com destino nulo. O contrato
    é pequeno de propósito: recebe o texto do alvo e os candidatos, e devolve os
    identificadores que julga aplicáveis, do mais ao menos provável.
    """

    @abstractmethod
    def sugerir(self, texto: str, candidatos: Sequence[NoGrafo]) -> tuple[str, ...]:
        """Identificadores dos candidatos aplicáveis ao texto, em ordem."""
        raise NotImplementedError

    @abstractmethod
    def descrever(self) -> str:
        """Nome do índice em uso, para o relatório de avaliação declarar."""
        raise NotImplementedError


class IndiceSemanticoNulo(IndiceSemantico):
    """O padrão: não sugere nada e não custa nada."""

    def sugerir(self, texto: str, candidatos: Sequence[NoGrafo]) -> tuple[str, ...]:
        """Nenhuma sugestão."""
        return ()

    def descrever(self) -> str:
        """Nome do índice nulo."""
        return "nulo"


@dataclass(frozen=True)
class PedidoDeMemoria:
    """O que a seção precisa: o alvo, a projeção, o índice e o instante de referência."""

    alvo: NoGrafo
    view: GrafoView
    indice: IndiceSemantico = field(default_factory=IndiceSemanticoNulo)
    agora: str = ""
    incluir_descricao: bool = True

    @property
    def instante(self) -> str:
        """Instante ISO contra o qual `valido_ate` é comparado; o relógio, se não vier."""
        return self.agora or datetime.now(timezone.utc).isoformat()

    @property
    def texto_do_alvo(self) -> str:
        """Título e, quando pedido, descrição do alvo, que é o que o léxico e o índice comparam."""
        if not self.incluir_descricao:
            return self.alvo.rotulo.strip()
        descricao = str(self.alvo.obter_propriedade(CAMPO_DESCRICAO, ""))
        return f"{self.alvo.rotulo} {descricao}".strip()

    @property
    def palavras_do_alvo(self) -> frozenset[str]:
        """As palavras que dizem do que o alvo trata: decidem o casamento e a linha inteira."""
        return palavras_significativas(self.texto_do_alvo)


@dataclass(frozen=True)
class AprendizadoAplicavel:
    """Um aprendizado que alcançou o alvo: por qual mecanismo, quanto casa com ele e em que forma vai."""

    no: NoGrafo
    mecanismo: str
    alcance: str
    casamento: int = 0
    inteiro: bool = True
    peso: float = 0.0


def montar_secao_de_aprendizados(pedido: PedidoDeMemoria) -> SecaoContexto:
    """Monta a seção nos três passos, agrupada por mecanismo para encolher sob orçamento."""
    vigentes = aprendizados_vigentes(pedido.view, pedido.instante)
    herdados = _por_heranca(pedido, vigentes)
    restantes = _excluir(vigentes, herdados)
    lexicais = _por_lexico(pedido, restantes, vigentes)
    semanticos = _por_indice(pedido, _excluir(restantes, lexicais))
    candidatos = (
        _grupo("Aprendizado herdado", herdados, pedido.view),
        _grupo("Aprendizado por casamento lexical", lexicais, pedido.view),
        _grupo("Aprendizado por indice semantico", semanticos, pedido.view),
    )
    grupos = tuple(grupo for grupo in candidatos if grupo.linhas)
    return SecaoContexto(
        titulo=_titulo(herdados),
        linhas=tuple(linha for grupo in grupos for linha in grupo.linhas),
        ordem_exibicao=ORDEM_DE_EXIBICAO_DOS_APRENDIZADOS,
        prioridade_retencao=PrioridadeRetencao.MEMORIA,
        ids_incluidos=tuple(id_no for grupo in grupos for id_no in grupo.ids),
        grupos=grupos,
        titulo_resumido=_titulo(herdados, resumida=True),
    )


def _excluir(nos: Sequence[NoGrafo], ja_incluidos: Sequence[AprendizadoAplicavel]) -> tuple[NoGrafo, ...]:
    """Os nós que nenhum passo anterior trouxe."""
    incluidos = {item.no.id for item in ja_incluidos}
    return tuple(no for no in nos if no.id not in incluidos)


def _titulo(herdados: Sequence[AprendizadoAplicavel], *, resumida: bool = False) -> str:
    """O título nomeia de onde a herança veio e avisa quando há linha curta, para o agente saber o que pedir."""
    partes: list[str] = []
    alcances = sorted({item.alcance for item in herdados})
    if alcances:
        partes.append(f"herdados de {', '.join(alcances)}")
    if resumida or any(not item.inteiro for item in herdados):
        partes.append(SUFIXO_DE_LINHAS_CURTAS)
    if not partes:
        return TITULO_APRENDIZADOS
    return f"{TITULO_APRENDIZADOS} ({'; '.join(partes)})"


def _por_heranca(pedido: PedidoDeMemoria, vigentes: Sequence[NoGrafo]) -> tuple[AprendizadoAplicavel, ...]:
    """Aprendizados que valem para o alvo ou para um ancestral dele: os que mais casam primeiro, depois os mais recentes."""
    ancestrais = _ancestrais_por_contencao(pedido.alvo, pedido.view)
    palavras = pedido.palavras_do_alvo
    herdados: list[AprendizadoAplicavel] = []
    for no in vigentes:
        alcance = _alcance_que_cobre(no, ancestrais, pedido.view)
        if alcance is not None:
            casamento = contar_palavras_casadas(no, palavras)
            herdados.append(AprendizadoAplicavel(no=no, mecanismo=MECANISMO_HERANCA, alcance=alcance, casamento=casamento))
    ordenados = sorted(herdados, key=lambda item: (-item.casamento, -item.no.ordem.seq_criacao, item.no.id))
    return tuple(_inteiro_se_casa(item, posicao) for posicao, item in enumerate(ordenados))


def _inteiro_se_casa(item: AprendizadoAplicavel, posicao: int) -> AprendizadoAplicavel:
    """A linha inteira vai para os primeiros que casam com o alvo; os demais vão só com a afirmação."""
    return replace(item, inteiro=item.casamento > 0 and posicao < LIMITE_DE_LINHAS_INTEIRAS_POR_HERANCA)


def _alcance_que_cobre(no: NoGrafo, ancestrais: frozenset[str], view: GrafoView) -> str | None:
    """O primeiro alcance efetivo do aprendizado que contém o alvo, ou None.

    O Setor gravado vale como o Projeto que o contém: o Goal pendurado direto
    no Projeto, sem Setor entre os dois, herda o que foi promovido ao Setor.
    """
    for alcance in alcances_efetivos(no, view):
        if alcance == ALCANCE_GLOBAL or alcance in ancestrais:
            return alcance
    return None


def _ancestrais_por_contencao(alvo: NoGrafo, view: GrafoView) -> frozenset[str]:
    """O alvo e tudo que o contém, subindo `contem`, `produz` e `decompoe`."""
    pedido = PedidoExploracao(
        id_alvo=alvo.id,
        tipos_de_aresta=ARESTAS_DE_CONTENCAO,
        direcao=DirecaoTravessia.ENTRADA,
        saltos_maximos=PROFUNDIDADE_DA_HERANCA,
    )
    ancestrais = ExploradorSubgrafo(view).coletar_alcancaveis(pedido)
    return frozenset({alvo.id} | {no.id for no in ancestrais})


def _por_lexico(
    pedido: PedidoDeMemoria,
    candidatos: Sequence[NoGrafo],
    vigentes: Sequence[NoGrafo] = (),
) -> tuple[AprendizadoAplicavel, ...]:
    """Aprendizados do mesmo Projeto com ao menos duas palavras em comum, ordenados por raridade."""
    palavras = pedido.palavras_do_alvo
    if len(palavras) < MINIMO_DE_PALAVRAS_CASADAS:
        return ()
    mesmo_projeto = _filtrar_mesmo_projeto(pedido, candidatos)
    if not mesmo_projeto:
        return ()
    frequencias = _frequencia_nos_vigentes(vigentes or candidatos, palavras)
    casados = _pontuar_lexicais(mesmo_projeto, palavras, frequencias)
    return tuple(
        AprendizadoAplicavel(
            no=no,
            mecanismo=MECANISMO_LEXICO,
            alcance=MECANISMO_LEXICO,
            casamento=quantidade,
            peso=float(peso),
        )
        for peso, quantidade, no in casados[:LIMITE_DE_CASAMENTOS_LEXICAIS]
    )


def _filtrar_mesmo_projeto(pedido: PedidoDeMemoria, candidatos: Sequence[NoGrafo]) -> tuple[NoGrafo, ...]:
    """Mantém só aprendizados cujo alcance pertence a um Projeto que também contém o alvo."""
    rastreador = RastreadorProjetoAncestral()
    projetos_alvo = frozenset(rastreador.rastrear_todos(pedido.alvo.id, pedido.view.estado))
    if not projetos_alvo:
        return ()
    return tuple(
        no
        for no in candidatos
        if _projetos_do_aprendizado(no, pedido.view, rastreador) & projetos_alvo
    )


def _projetos_do_aprendizado(
    no: NoGrafo,
    view: GrafoView,
    rastreador: RastreadorProjetoAncestral,
) -> frozenset[str]:
    """Os Projetos que contêm, pela contenção, os nós para os quais o aprendizado vale."""
    projetos: set[str] = set()
    for alcance in alcances_efetivos(no, view):
        if alcance != ALCANCE_GLOBAL:
            projetos.update(rastreador.rastrear_todos(alcance, view.estado))
    return frozenset(projetos)


def _frequencia_nos_vigentes(vigentes: Sequence[NoGrafo], palavras: frozenset[str]) -> Counter[str]:
    """Em quantos aprendizados vigentes cada palavra do alvo aparece."""
    contagem: Counter[str] = Counter()
    for no in vigentes:
        contagem.update(palavras_casadas(no, palavras))
    return contagem


def _pontuar_lexicais(
    candidatos: Sequence[NoGrafo],
    palavras: frozenset[str],
    frequencias: Counter[str],
) -> list[tuple[Fraction, int, NoGrafo]]:
    """Filtra por ao menos duas palavras em comum e ordena pela soma do inverso da frequência."""
    pontuados: list[tuple[Fraction, int, NoGrafo]] = []
    for no in candidatos:
        casadas = palavras_casadas(no, palavras)
        if len(casadas) >= MINIMO_DE_PALAVRAS_CASADAS:
            peso = sum((Fraction(1, frequencias[palavra] or 1) for palavra in casadas), Fraction(0))
            pontuados.append((peso, len(casadas), no))
    return sorted(pontuados, key=lambda item: (-item[0], -item[2].ordem.seq_criacao, item[2].id))


def _por_indice(pedido: PedidoDeMemoria, candidatos: Sequence[NoGrafo]) -> tuple[AprendizadoAplicavel, ...]:
    """O que o índice semântico sugerir entre os que herança e léxico não alcançaram."""
    if not candidatos:
        return ()
    por_id = {no.id: no for no in candidatos}
    sugeridos = pedido.indice.sugerir(pedido.texto_do_alvo, candidatos)
    return tuple(
        AprendizadoAplicavel(no=por_id[id_no], mecanismo=MECANISMO_SEMANTICO, alcance=MECANISMO_SEMANTICO)
        for id_no in dict.fromkeys(sugeridos)
        if id_no in por_id
    )


def _grupo(rotulo: str, itens: Sequence[AprendizadoAplicavel], view: GrafoView) -> GrupoDeLinhas:
    """Um grupo cortável por mecanismo, na ordem em que o mecanismo entregou, com a forma curta de cada linha."""
    return GrupoDeLinhas(
        rotulo=rotulo,
        linhas=tuple(_linha(item, view) for item in itens),
        ids=tuple(item.no.id for item in itens),
        linhas_curtas=tuple(formatar_aprendizado_curto(item.no, view) for item in itens),
    )


def _linha(item: AprendizadoAplicavel, view: GrafoView) -> str:
    """Inteira ou curta, conforme o casamento com o alvo decidiu."""
    if item.inteiro:
        return formatar_aprendizado(item.no, view)
    return formatar_aprendizado_curto(item.no, view)
