"""Políticas de extração de subgrafo por papel (Behavior-Guided Progressive Disclosure).

Cada política parte do nó alvo e caminha pelo grafo. Nenhuma devolve "todos os nós
de um tipo": esse era o comportamento que consumia o orçamento com material sem
relação alguma com a tarefa em mãos.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from graphow.core.models import NoGrafo
from graphow.core.types import StatusQuestion, TipoAresta, TipoNo
from graphow.context.aprendizados_aplicaveis import (
    IndiceSemantico,
    IndiceSemanticoNulo,
    PedidoDeMemoria,
    montar_secao_de_aprendizados,
)
from graphow.context.evidencia_conferida import montar_secao_de_evidencias
from graphow.context.exploracao import DirecaoTravessia, ExploradorSubgrafo, PedidoExploracao
from graphow.context.fechamento import esta_encerrada, montar_secao_de_fechamento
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
from graphow.context.vizinhanca import montar_secao_de_vizinhos
from graphow.orquestrador.conferencia_da_evidencia import ConferenciaDaEvidencia
from graphow.orquestrador.conferencia_na_leitura import LeituraPorGoal
from graphow.projection.graph_view import GrafoView
from graphow.projection.working_set import EscopoAtivo

ARESTAS_DE_HIERARQUIA: frozenset[TipoAresta] = frozenset({TipoAresta.DECOMPOE, TipoAresta.PRODUZ})
# Quem herda a restrição: a hierarquia de antes e a contenção da forma nova, em que
# a Task pende do Goal por `contem`. Nenhuma `escopa` ou `orienta` chega ao Setor ou
# ao Projeto, então o grafo antigo lê as mesmas restrições de sempre.
ARESTAS_DE_ASCENDENCIA: frozenset[TipoAresta] = ARESTAS_DE_HIERARQUIA | frozenset({TipoAresta.CONTEM})
ARESTAS_DE_PROVENIENCIA: frozenset[TipoAresta] = frozenset(
    {TipoAresta.DERIVA_DE, TipoAresta.SUBSTITUI, TipoAresta.JUSTIFICA}
)
# A decisão que vale para a Task: a um salto dela, e a Evidence que justifica a
# decisão a dois. É o que o executor que nunca viu a conversa precisa ler.
ARESTAS_DE_ORIENTACAO: frozenset[TipoAresta] = frozenset({TipoAresta.ORIENTA})
# O trabalho em volta da tarefa, sem a sessão: `produz` trazia tudo o que a
# sessão do orquestrador registrou, inclusive o que vale para outras tarefas.
ARESTAS_DO_TRABALHO: frozenset[TipoAresta] = (
    ARESTAS_DE_PROVENIENCIA | ARESTAS_DE_ORIENTACAO | frozenset({TipoAresta.DECOMPOE})
)


@dataclass(frozen=True)
class AmbienteDoRecorte:
    """O que toda seção precisa para se montar, agrupado para caber na assinatura."""

    view: GrafoView
    explorador: ExploradorSubgrafo
    escopo: EscopoAtivo | None = None
    indice_semantico: IndiceSemantico = field(default_factory=IndiceSemanticoNulo)
    conferencia: LeituraPorGoal | None = None

    def conferir(self, no: NoGrafo) -> ConferenciaDaEvidencia | None:
        """A Evidence conferida na ponta pela leitura deste recorte; sem leitura, nenhuma marca."""
        return self.conferencia.conferir(no) if self.conferencia is not None else None

    def esta_no_escopo(self, id_no: str) -> bool:
        """Sem escopo declarado nada é filtrado; com escopo, vale o recorte ativo."""
        if self.escopo is None or self.escopo.esta_vazio:
            return True
        return self.escopo.contem(id_no)


class PoliticaContexto(ABC):
    """Contrato abstrato para políticas de seleção de contexto."""

    @abstractmethod
    def extrair_recorte(
        self,
        id_alvo: str,
        view: GrafoView,
        escopo: EscopoAtivo | None = None,
        *,
        indice_semantico: IndiceSemantico | None = None,
    ) -> RecorteContexto:
        """Monta o recorte de contexto centrado no nó alvo."""
        raise NotImplementedError


class PoliticaBase(PoliticaContexto):
    """Peças comuns a todas as políticas: restrições, bloqueios, memória e vizinhança."""

    def extrair_recorte(
        self,
        id_alvo: str,
        view: GrafoView,
        escopo: EscopoAtivo | None = None,
        *,
        indice_semantico: IndiceSemantico | None = None,
    ) -> RecorteContexto:
        """Monta o recorte combinando as seções universais com as do papel."""
        alvo = view.obter_no(id_alvo)
        if alvo is None:
            raise KeyError(id_alvo)
        ambiente = AmbienteDoRecorte(
            view=view,
            explorador=ExploradorSubgrafo(view),
            escopo=escopo,
            indice_semantico=indice_semantico or IndiceSemanticoNulo(),
            conferencia=LeituraPorGoal(view),
        )
        return RecorteContexto(
            alvo=alvo,
            secoes=self._secoes_universais(alvo, ambiente) + self._secoes_do_papel(alvo, ambiente),
        )

    @abstractmethod
    def _secoes_do_papel(
        self,
        alvo: NoGrafo,
        ambiente: AmbienteDoRecorte,
    ) -> tuple[SecaoContexto, ...]:
        """Seções específicas do papel que a política representa."""
        raise NotImplementedError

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
        )

    def _secoes_de_memoria(
        self,
        alvo: NoGrafo,
        ambiente: AmbienteDoRecorte,
    ) -> tuple[SecaoContexto, ...]:
        """A memória que alcança o alvo: o fechamento da sessão encerrada e os aprendizados.

        O fechamento só existe quando a sessão foi encerrada: numa sessão viva o
        que importa é a fila de trabalho, e o fechamento ainda está mudando. Os
        aprendizados valem para qualquer alvo, e a seção some sozinha quando
        nenhum o alcança.
        """
        aprendizados = montar_secao_de_aprendizados(
            PedidoDeMemoria(alvo=alvo, view=ambiente.view, indice=ambiente.indice_semantico)
        )
        if not esta_encerrada(alvo):
            return (aprendizados,)
        return (montar_secao_de_fechamento(alvo, ambiente.view), aprendizados)

    def _secao_restricoes(self, alvo: NoGrafo, ambiente: AmbienteDoRecorte) -> SecaoContexto:
        """Constraints que escopam o alvo ou algum de seus ancestrais hierárquicos.

        Nunca filtrada pelo escopo ativo: uma restrição inviolável ignorada vira
        trabalho invalidado, e o recorte existe para poupar tokens, não garantias.
        """
        restricoes = ordenar_restricoes(self._coletar_restricoes(alvo, ambiente.explorador))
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
        view = ambiente.view
        filhos = [no for no in view.obter_filhos_por_contencao(alvo.id) if ambiente.esta_no_escopo(no.id)]
        ids_dos_filhos = {filho.id for filho in filhos}
        restantes = [
            no
            for no in view.obter_vizinhos_1_salto(alvo.id)
            if no.id not in ids_dos_filhos and ambiente.esta_no_escopo(no.id)
        ]
        return (
            montar_secao_de_panorama(
                [FilhoResumido(filho, view.obter_resumo(filho.id)) for filho in filhos]
            ),
            montar_secao_de_vizinhos(restantes),
        )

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


class PoliticaExecutor(PoliticaBase):
    """Executor: a tarefa em mãos, as decisões que a governam e as evidências do trabalho.

    O que a mesma sessão registrou sem ligar à tarefa não entra: a seção que o
    mostrava, "Perto Desta Tarefa", saiu na fase 2 (context/orientacao.py).
    """

    def _secoes_do_papel(
        self,
        alvo: NoGrafo,
        ambiente: AmbienteDoRecorte,
    ) -> tuple[SecaoContexto, ...]:
        """As decisões que governam e as evidências do trabalho."""
        evidencias = self._filtrar_por_tipo(self._coletar(alvo, ambiente, ARESTAS_DO_TRABALHO), TipoNo.EVIDENCE)
        return (
            montar_secao_das_decisoes_que_governam(alvo, ambiente.view, ordem=3),
            montar_secao_de_evidencias("Evidencias Relacionadas", evidencias, (4, PrioridadeRetencao.APOIO), conferir=ambiente.conferir),
        )


class PoliticaPlanejador(PoliticaBase):
    """Planejador: a decomposição do alvo e as dúvidas abertas dentro dela."""

    def _secoes_do_papel(
        self,
        alvo: NoGrafo,
        ambiente: AmbienteDoRecorte,
    ) -> tuple[SecaoContexto, ...]:
        """Subárvore de decomposição do alvo, com decisões e pendências locais."""
        descendentes = ambiente.explorador.coletar_alcancaveis(
            PedidoExploracao(
                id_alvo=alvo.id,
                tipos_de_aresta=ARESTAS_DE_HIERARQUIA,
                direcao=DirecaoTravessia.SAIDA,
            )
        )
        return (
            montar_secao_de_nos(
                "Decomposicao Deste Objetivo",
                self._filtrar_por_tipo(descendentes, TipoNo.TASK),
                (3, PrioridadeRetencao.DECISOES),
            ),
            montar_secao_de_nos(
                "Duvidas Abertas Na Decomposicao",
                self._questoes_abertas(descendentes),
                (4, PrioridadeRetencao.BLOQUEIOS),
            ),
        )

    def _questoes_abertas(self, nos: tuple[NoGrafo, ...]) -> tuple[NoGrafo, ...]:
        """Filtra as Questions que seguem sem resposta."""
        return tuple(
            no
            for no in self._filtrar_por_tipo(nos, TipoNo.QUESTION)
            if no.obter_propriedade("status", StatusQuestion.ABERTA.value) == StatusQuestion.ABERTA.value
        )
