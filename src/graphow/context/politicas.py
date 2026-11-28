"""A política da vista: a do humano, a única que lê o grafo.

Depois da fase 1 só o humano abre o servidor MCP, e a vista deixou de ter uma
política por papel de agente. A política parte do nó alvo e caminha pelo grafo;
nenhuma seção devolve "todos os nós de um tipo": esse era o comportamento que
consumia o orçamento com material sem relação alguma com o alvo. O Projeto e o
Goal têm as seções próprias (`vista_do_projeto.py`, `vista_do_goal.py`); os
demais alvos leem as decisões que os governam e as evidências do trabalho.
"""

from dataclasses import dataclass, field

from graphow.core.models import NoGrafo
from graphow.core.types import TipoAresta, TipoNo
from graphow.context.aprendizados_aplicaveis import (
    IndiceSemantico,
    IndiceSemanticoNulo,
    PedidoDeMemoria,
    montar_secao_de_aprendizados,
)
from graphow.context.contencao import descendentes
from graphow.context.evidencia_conferida import montar_secao_de_evidencias
from graphow.context.exploracao import DirecaoTravessia, ExploradorSubgrafo, PedidoExploracao
from graphow.context.fechamento import esta_encerrada, montar_secao_de_fechamento
from graphow.context.fechamento_do_goal import goal_fechado, montar_secao_de_fechamento_do_goal
from graphow.context.legado import e_legado, montar_secao_do_legado
from graphow.context.orientacao import montar_secao_das_decisoes_que_governam
from graphow.context.panorama import FilhoResumido, montar_secao_de_panorama
from graphow.context.secoes import (
    GrupoDeLinhas,
    PrioridadeRetencao,
    RecorteContexto,
    SecaoContexto,
    montar_secao_de_nos,
)
from graphow.context.restricoes_de_escopo import (
    decisoes_que_restringem,
    formatar_restricao,
    formatar_restricao_curta,
    ordenar_restricoes,
)
from graphow.context.vista_do_goal import TrabalhoDoGoal, e_criterio_do_goal_de_antes, montar_secoes_do_goal
from graphow.context.vista_do_projeto import montar_secoes_do_projeto
from graphow.context.vizinhanca import montar_secao_de_vizinhos
from graphow.orquestrador.conferencia_da_evidencia import ConferenciaDaEvidencia
from graphow.orquestrador.conferencia_na_leitura import LeituraPorGoal
from graphow.projection.graph_view import GrafoView
from graphow.projection.working_set import EscopoAtivo

# Quem herda a restrição: a hierarquia de antes e a contenção da forma nova, em que
# a Task pende do Goal por `contem`. Nenhuma `escopa` ou `orienta` chega ao Setor ou
# ao Projeto, então o grafo antigo lê as mesmas restrições de sempre.
ARESTAS_DE_ASCENDENCIA: frozenset[TipoAresta] = frozenset({TipoAresta.DECOMPOE, TipoAresta.PRODUZ, TipoAresta.CONTEM})
# O trabalho em volta da tarefa, sem a sessão: `produz` trazia tudo o que a
# sessão do orquestrador registrou, inclusive o que vale para outras tarefas.
ARESTAS_DO_TRABALHO: frozenset[TipoAresta] = frozenset(
    {TipoAresta.DERIVA_DE, TipoAresta.SUBSTITUI, TipoAresta.JUSTIFICA, TipoAresta.ORIENTA, TipoAresta.DECOMPOE}
)
# O Projeto e o Goal trazem as seções próprias no lugar do panorama e da lista de vizinhos.
TIPOS_COM_VISTA_PROPRIA: frozenset[TipoNo] = frozenset({TipoNo.PROJETO, TipoNo.GOAL})


@dataclass(frozen=True)
class AmbienteDoRecorte:
    """O que toda seção precisa para se montar, agrupado para caber na assinatura."""

    view: GrafoView
    explorador: ExploradorSubgrafo
    escopo: EscopoAtivo | None = None
    indice_semantico: IndiceSemantico = field(default_factory=IndiceSemanticoNulo)
    conferencia: LeituraPorGoal | None = None
    # O que pende do alvo pela contenção, calculado uma vez para as seções que o leem.
    descendentes: tuple[NoGrafo, ...] = ()

    def conferir(self, no: NoGrafo) -> ConferenciaDaEvidencia | None:
        """A Evidence conferida na ponta pela leitura deste recorte; sem leitura, nenhuma marca."""
        return self.conferencia.conferir(no) if self.conferencia is not None else None

    def esta_no_escopo(self, id_no: str) -> bool:
        """Sem escopo declarado nada é filtrado; com escopo, vale o recorte ativo."""
        if self.escopo is None or self.escopo.esta_vazio:
            return True
        return self.escopo.contem(id_no)


class PoliticaDoHumano:
    """Restrições, bloqueios, memória e vizinhança de todo alvo, mais as seções do tipo dele."""

    def extrair_recorte(
        self,
        id_alvo: str,
        view: GrafoView,
        escopo: EscopoAtivo | None = None,
        *,
        indice_semantico: IndiceSemantico | None = None,
    ) -> RecorteContexto:
        """Monta o recorte combinando as seções universais com as do tipo do alvo."""
        alvo = view.obter_no(id_alvo)
        if alvo is None:
            raise KeyError(id_alvo)
        ambiente = AmbienteDoRecorte(
            view=view,
            explorador=ExploradorSubgrafo(view),
            escopo=escopo,
            indice_semantico=indice_semantico or IndiceSemanticoNulo(),
            conferencia=LeituraPorGoal(view),
            descendentes=descendentes(view, id_alvo),
        )
        return RecorteContexto(
            alvo=alvo,
            secoes=self._secoes_universais(alvo, ambiente) + self._secoes_do_tipo(alvo, ambiente),
        )

    def _secoes_do_tipo(self, alvo: NoGrafo, ambiente: AmbienteDoRecorte) -> tuple[SecaoContexto, ...]:
        """As seções próprias do Projeto e do Goal; os demais alvos leem o que os governa."""
        if alvo.tipo == TipoNo.PROJETO:
            return montar_secoes_do_projeto(ambiente.view, ambiente.descendentes)
        if alvo.tipo == TipoNo.GOAL:
            return montar_secoes_do_goal(TrabalhoDoGoal(alvo, ambiente.view, ambiente.descendentes, ambiente.conferir))
        evidencias = self._filtrar_por_tipo(self._coletar(alvo, ambiente, ARESTAS_DO_TRABALHO), TipoNo.EVIDENCE)
        return (
            montar_secao_das_decisoes_que_governam(alvo, ambiente.view, ordem=3),
            montar_secao_de_evidencias(
                "Evidencias Relacionadas", evidencias, (4, PrioridadeRetencao.APOIO), conferir=ambiente.conferir
            ),
        )

    def _secoes_universais(
        self,
        alvo: NoGrafo,
        ambiente: AmbienteDoRecorte,
    ) -> tuple[SecaoContexto, ...]:
        """Restrições que escopam o alvo, dúvidas que o travam, a memória e a vizinhança."""
        return (
            (
                self._secao_restricoes(alvo, ambiente),
                self._secao_bloqueios(alvo, ambiente),
            )
            + self._secoes_de_memoria(alvo, ambiente)
            + self._secoes_de_vizinhanca(alvo, ambiente)
            + (montar_secao_do_legado(ambiente.descendentes),)
        )

    def _secoes_de_memoria(
        self,
        alvo: NoGrafo,
        ambiente: AmbienteDoRecorte,
    ) -> tuple[SecaoContexto, ...]:
        """A memória que alcança o alvo: o fechamento da sessão ou do Goal encerrado e os aprendizados.

        O fechamento só existe quando a sessão foi encerrada: numa sessão viva o
        que importa é a fila de trabalho, e o fechamento ainda está mudando. Os
        aprendizados valem para qualquer alvo, e a seção some sozinha quando
        nenhum o alcança.
        """
        aprendizados = montar_secao_de_aprendizados(
            PedidoDeMemoria(alvo=alvo, view=ambiente.view, indice=ambiente.indice_semantico)
        )
        if goal_fechado(alvo):
            return (montar_secao_de_fechamento_do_goal(alvo, ambiente.view), aprendizados)
        if not esta_encerrada(alvo):
            return (aprendizados,)
        return (montar_secao_de_fechamento(alvo, ambiente.view), aprendizados)

    def _secao_restricoes(self, alvo: NoGrafo, ambiente: AmbienteDoRecorte) -> SecaoContexto:
        """Constraints que escopam o alvo ou algum de seus ancestrais hierárquicos.

        Nunca filtrada pelo escopo ativo: uma restrição inviolável ignorada vira
        trabalho invalidado, e o recorte existe para poupar tokens, não garantias.
        """
        restricoes = ordenar_restricoes(self._restricoes_do_alvo(alvo, ambiente.explorador))
        linhas = tuple(formatar_restricao(no) for no in restricoes)
        ids = tuple(no.id for no in restricoes)
        return SecaoContexto(
            titulo="Restricoes Inviolaveis",
            linhas=linhas,
            ordem_exibicao=1,
            prioridade_retencao=PrioridadeRetencao.RESTRICOES,
            ids_incluidos=ids,
            # Sob pressão extrema, cada restrição encolhe para uma linha sem
            # propriedades antes de a seção perder itens (context/corte.py).
            grupos=(
                GrupoDeLinhas(
                    rotulo="Constraint",
                    linhas=linhas,
                    ids=ids,
                    linhas_curtas=tuple(formatar_restricao_curta(no) for no in restricoes),
                ),
            ),
            titulo_resumido="Restricoes Inviolaveis (resumidas: use expandir_no em cada uma antes de agir)",
        )

    def _restricoes_do_alvo(self, alvo: NoGrafo, explorador: ExploradorSubgrafo) -> tuple[NoGrafo, ...]:
        """As restrições do alvo; no Goal, o critério sai: ele tem o bloco próprio, com o estado."""
        restricoes = self._coletar_restricoes(alvo, explorador)
        if alvo.tipo != TipoNo.GOAL:
            return restricoes
        return tuple(no for no in restricoes if no.tipo != TipoNo.CRITERIO and not e_criterio_do_goal_de_antes(no))

    def _coletar_restricoes(self, alvo: NoGrafo, explorador: ExploradorSubgrafo) -> tuple[NoGrafo, ...]:
        """Reúne as constraints do alvo e as herdadas dos ancestrais, com as Decisions `tipo: restricao`."""
        ancestrais = explorador.coletar_alcancaveis(
            PedidoExploracao(
                id_alvo=alvo.id,
                tipos_de_aresta=ARESTAS_DE_ASCENDENCIA,
                direcao=DirecaoTravessia.ENTRADA,
            )
        )
        alvos_de_escopo = (alvo,) + ancestrais
        encontradas = [
            restricao
            for no in alvos_de_escopo
            for restricao in (
                *explorador.coletar_origens_diretas(no.id, TipoAresta.ESCOPA),
                *decisoes_que_restringem(no.id, explorador),
            )
        ]
        return self._sem_repeticao(encontradas)

    def _secao_bloqueios(self, alvo: NoGrafo, ambiente: AmbienteDoRecorte) -> SecaoContexto:
        """Questions abertas que impedem a conclusão do alvo."""
        bloqueantes = ambiente.view.obter_questoes_bloqueantes(alvo.id)
        return montar_secao_de_nos(
            "Duvidas Abertas Que Bloqueiam Este No",
            bloqueantes,
            (2, PrioridadeRetencao.BLOQUEIOS),
        )

    def _secoes_de_vizinhanca(
        self,
        alvo: NoGrafo,
        ambiente: AmbienteDoRecorte,
    ) -> tuple[SecaoContexto, ...]:
        """Reparte a vizinhança de um salto entre panorama agregado e lista crua.

        Um filho por contenção já é descrito pelo resumo da sua subárvore; repetir
        a mesma linha na lista de vizinhos faria o orçamento pagar duas vezes pelo
        mesmo nó, e sem acrescentar nada.

        O escopo ativo, quando pedido, atua só aqui: navegação é o que se pode
        podar sem perder garantia nenhuma, já que o que sumiu segue a uma busca
        de distância.
        """
        if alvo.tipo in TIPOS_COM_VISTA_PROPRIA:
            return ()
        view = ambiente.view
        filhos = [no for no in view.obter_filhos_por_contencao(alvo.id) if self._visivel(no, ambiente)]
        ids_dos_filhos = {filho.id for filho in filhos}
        vizinhos = view.obter_vizinhos_1_salto(alvo.id)
        restantes = [no for no in vizinhos if no.id not in ids_dos_filhos and self._visivel(no, ambiente)]
        resumidos = [FilhoResumido(filho, view.obter_resumo(filho.id)) for filho in filhos]
        return (montar_secao_de_panorama(resumidos), montar_secao_de_vizinhos(restantes))

    def _visivel(self, no: NoGrafo, ambiente: AmbienteDoRecorte) -> bool:
        """O legado só é contado, na seção própria; o resto obedece ao escopo ativo."""
        return not e_legado(no) and ambiente.esta_no_escopo(no.id)

    def _coletar(self, alvo: NoGrafo, ambiente: AmbienteDoRecorte, tipos: frozenset[TipoAresta]) -> tuple[NoGrafo, ...]:
        """Dois saltos a partir do alvo pelas arestas dadas, nas duas direções."""
        return ambiente.explorador.coletar_alcancaveis(
            PedidoExploracao(id_alvo=alvo.id, tipos_de_aresta=tipos, direcao=DirecaoTravessia.AMBAS, saltos_maximos=2)
        )

    def _sem_repeticao(self, nos: list[NoGrafo]) -> tuple[NoGrafo, ...]:
        """Remove duplicatas preservando a ordem de descoberta."""
        vistos: dict[str, NoGrafo] = {}
        for no in nos:
            vistos.setdefault(no.id, no)
        return tuple(vistos.values())

    def _filtrar_por_tipo(self, nos: tuple[NoGrafo, ...], tipo: TipoNo) -> tuple[NoGrafo, ...]:
        """Seleciona apenas os nós do tipo informado."""
        return tuple(no for no in nos if no.tipo == tipo)
