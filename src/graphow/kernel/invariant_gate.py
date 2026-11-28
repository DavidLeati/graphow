"""Portão 3: Validação de Invariantes de Integridade Relacional do Grafo (Invariant Gate)."""

from collections import defaultdict
from collections.abc import Mapping

from graphow.core.falhas import ModoFalhaMAST
from graphow.core.models import GrafoEstado
from graphow.core.types import StatusQuestion, StatusTask, TipoAresta, TipoNo
from graphow.kernel.ancora_da_evidencia import validar_ancora_da_evidencia
from graphow.kernel.ancora_do_artifact import validar_ancora_do_artifact
from graphow.kernel.estrutura_apos_lote import EstruturaAposLote
from graphow.kernel.fechamento_do_goal import validar_fechamento_do_goal
from graphow.kernel.livro_do_aceite import validar_livro_do_aceite
from graphow.kernel.pares_da_contencao import TIPOS_QUE_PENDEM_DO_GOAL
from graphow.kernel.localizacao import EvidenciaNoLote, diagnosticar_localizacao, projetar_evidencias_do_lote
from graphow.kernel.patch_models import (
    ItemPatch,
    OperacaoPatch,
    PropostaPatch,
    ResultadoValidacao,
)

# A aresta que pendura cada tipo, dita na recusa. Os pares valem o que o
# SchemaGate aceita; aqui só se escolhe o que sugerir.
VINCULO_DA_MEMORIA: str = "'produz' vinda de uma Sessao"
VINCULO_DO_LIVRO_RAZAO: str = "'contem' vinda de um Goal"
VINCULO_ESPERADO: Mapping[TipoNo, str] = {
    TipoNo.SESSAO: "'contem' vinda de um Projeto",
    TipoNo.GOAL: "'contem' vinda de um Projeto",
    TipoNo.TASK: f"{VINCULO_DO_LIVRO_RAZAO}, ou 'decompoe' vinda de um Goal ou Task",
    **{tipo: VINCULO_DO_LIVRO_RAZAO for tipo in TIPOS_QUE_PENDEM_DO_GOAL if tipo != TipoNo.TASK},
    TipoNo.APRENDIZADO: f"{VINCULO_DA_MEMORIA} ou {VINCULO_DO_LIVRO_RAZAO}",
    TipoNo.DECISION: f"{VINCULO_DO_LIVRO_RAZAO} ou {VINCULO_DA_MEMORIA}",
    TipoNo.EVIDENCE: f"{VINCULO_DO_LIVRO_RAZAO} ou {VINCULO_DA_MEMORIA}",
}


class InvariantGate:
    """Portão de validação de invariantes relacionais do grafo."""

    def validar(self, proposta: PropostaPatch, estado: GrafoEstado) -> ResultadoValidacao:
        """Executa a validação das invariantes relacionais: hierarquia, origem, âncoras, dúvida, aceite e ciclo."""
        estrutura = EstruturaAposLote.antever(proposta, estado)
        verificacoes = (
            lambda: self._validar_nos_na_hierarquia(estrutura),
            lambda: self._validar_origem_de_aprendizado(estrutura),
            lambda: self._validar_localizacao_de_evidencia(proposta, estado),
            lambda: validar_ancora_do_artifact(proposta, estado, depois=estrutura.depois),
            lambda: self._validar_bloqueio_questoes(proposta, estrutura.antes),
            lambda: validar_livro_do_aceite(proposta, estado),
            lambda: validar_fechamento_do_goal(proposta, estrutura),
            lambda: validar_ancora_da_evidencia(proposta, estado),
        )
        for verificar in verificacoes:
            resultado = verificar()
            if not resultado.aprovado:
                return resultado
        return self._validar_aciclicidade_dependencias(proposta, estado)

    def _validar_nos_na_hierarquia(self, estrutura: EstruturaAposLote) -> ResultadoValidacao:
        """Recusa o nó que ficaria sem pai por contenção ao fim do lote.

        Um nó sem `contem`, `produz` ou `decompoe` chegando nele não aparece em
        visão colapsada nenhuma: só a pasta "Fora da hierarquia" o mostra, e
        ninguém a abre. O vínculo precisa vir no mesmo lote que cria o nó —
        em dois pedidos, a falha do segundo deixava o órfão para trás. Projeto
        é a raiz legítima e fica de fora. A regra lê o estado depois do lote
        (kernel/estrutura_apos_lote.py): criar a contenção e removê-la no mesmo
        lote não conta como pendurar.
        """
        orfaos = estrutura.nos_fora_da_hierarquia()
        if not orfaos:
            return ResultadoValidacao.sucesso()
        return self._recusar_no_fora_da_hierarquia(orfaos[0], estrutura.depois.nos[orfaos[0]].tipo)

    def _recusar_no_fora_da_hierarquia(self, id_no: str, tipo: TipoNo) -> ResultadoValidacao:
        """Diz qual aresta falta, para o autor refazer o lote sem adivinhar."""
        return ResultadoValidacao.falha(
            f"No '{id_no}' ({tipo.value}) ficaria fora da hierarquia. "
            f"Mantenha ao fim do lote a aresta que o pendura: {VINCULO_ESPERADO.get(tipo, VINCULO_DO_LIVRO_RAZAO)}",
            "InvariantGate",
            {"id_no": id_no, "tipo": tipo.value},
            modo=ModoFalhaMAST.NO_FORA_DA_HIERARQUIA,
        )

    def _validar_origem_de_aprendizado(self, estrutura: EstruturaAposLote) -> ResultadoValidacao:
        """Recusa o Aprendizado que ficaria sem apontar para a própria origem.

        Memória diz de onde veio. Um Aprendizado sem `deriva_de` ao fim do lote
        que o cria é opinião com autoridade de memória, e é recusado como o nó
        sem aresta de contenção; o agente também não tira a última origem de um
        Aprendizado que já existe.
        """
        sem_origem = estrutura.aprendizados_sem_origem()
        if not sem_origem:
            return ResultadoValidacao.sucesso()
        return self._recusar_aprendizado_sem_origem(sem_origem[0])

    def _recusar_aprendizado_sem_origem(self, id_no: str) -> ResultadoValidacao:
        """Diz o que falta: ao menos uma aresta de origem no mesmo lote."""
        return ResultadoValidacao.falha(
            f"Aprendizado '{id_no}' ficaria sem origem. Mantenha ao fim do lote ao menos uma aresta "
            "'deriva_de' partindo dele para a Evidence, Decision, Artifact ou Task de onde saiu",
            "InvariantGate",
            {"id_no": id_no},
            modo=ModoFalhaMAST.APRENDIZADO_SEM_ORIGEM,
        )

    def _validar_localizacao_de_evidencia(self, proposta: PropostaPatch, estado: GrafoEstado) -> ResultadoValidacao:
        """Recusa a Evidence que cita um ponteiro pela metade.

        A que cita `linhas`, `local` ou `trecho` o cita inteiro: `arquivo`,
        `linhas` e `trecho`, ou `fonte`, `local` opcional e `trecho`. Vale na
        criação e na edição: sem isso a Evidence nasceria inteira e perderia o
        trecho no lote seguinte. Ver kernel/localizacao.py.
        """
        for evidencia in projetar_evidencias_do_lote(proposta, estado):
            problema = diagnosticar_localizacao(evidencia.propriedades) if evidencia.exige_localizacao else None
            if problema is not None:
                return self._recusar_evidencia_sem_localizacao(evidencia, problema)
        return ResultadoValidacao.sucesso()

    def _recusar_evidencia_sem_localizacao(self, evidencia: EvidenciaNoLote, problema: str) -> ResultadoValidacao:
        """Diz o que falta no ponteiro, para o autor refazer o lote sem adivinhar."""
        return ResultadoValidacao.falha(
            f"Evidence '{evidencia.id}' sem localizacao inteira: {problema}. A Evidence localizada carrega "
            "'arquivo', 'linhas' ('120' ou '120-135') e 'trecho' (o texto literal dessas linhas), ou, quando "
            "o fato nao mora num arquivo com linhas, 'fonte', 'local' opcional e 'trecho'",
            "InvariantGate",
            {"id_no": evidencia.id},
            modo=ModoFalhaMAST.EVIDENCIA_SEM_LOCALIZACAO,
        )

    def _validar_bloqueio_questoes(
        self,
        proposta: PropostaPatch,
        estado: GrafoEstado,
    ) -> ResultadoValidacao:
        """Impede que uma Task seja marcada como 'concluido' se tiver Question aberta.

        O estado recebido é a antevisão do lote, com a Question e a `bloqueia`
        que o próprio lote cria: lendo só o estado de antes, abrir a dúvida e
        concluir a Task no mesmo lote passava. Remoções e respostas do lote não
        contam a favor: responder e concluir seguem sendo dois passos.
        """
        for item in proposta.operacoes:
            if not self._eh_fechamento_task(item):
                continue
            id_task = item.path.split("/")[2]
            if self._tem_questao_bloqueante_aberta(id_task, estado):
                return ResultadoValidacao.falha(
                    f"Task '{id_task}' não pode ser concluída pois possui Question aberta bloqueante pendente",
                    "InvariantGate",
                    {"id_task": id_task},
                    modo=ModoFalhaMAST.FECHAMENTO_COM_BLOQUEIO_PENDENTE,
                )
        return ResultadoValidacao.sucesso()

    def _eh_fechamento_task(self, item: ItemPatch) -> bool:
        """Identifica se a operação é a conclusão de uma Task."""
        if item.op not in (OperacaoPatch.ADD, OperacaoPatch.REPLACE):
            return False
        return "status" in item.path and item.value == StatusTask.CONCLUIDO.value

    def _tem_questao_bloqueante_aberta(self, id_task: str, estado: GrafoEstado) -> bool:
        """Verifica se há aresta 'bloqueia' de uma Question aberta para a Task."""
        for aresta in estado.arestas.values():
            if aresta.destino_id != id_task or aresta.tipo != TipoAresta.BLOQUEIA:
                continue
            no_origem = estado.nos.get(aresta.origem_id)
            if no_origem is None or no_origem.tipo != TipoNo.QUESTION:
                continue
            status = no_origem.obter_propriedade("status", StatusQuestion.ABERTA.value)
            if status == StatusQuestion.ABERTA.value:
                return True
        return False

    def _validar_aciclicidade_dependencias(
        self,
        proposta: PropostaPatch,
        estado: GrafoEstado,
    ) -> ResultadoValidacao:
        """Verifica se arestas 'depende_de' propostas criam ciclos no grafo."""
        adjacencias: dict[str, set[str]] = defaultdict(set)
        for aresta in estado.arestas.values():
            if aresta.tipo == TipoAresta.DEPENDE_DE:
                adjacencias[aresta.origem_id].add(aresta.destino_id)
        for item in proposta.operacoes:
            if not self._eh_nova_aresta_dependencia(item):
                continue
            origem = item.value["origem_id"]
            destino = item.value["destino_id"]
            if self._detectar_caminho(destino, origem, adjacencias):
                return ResultadoValidacao.falha(
                    f"Aresta de dependência criaria um ciclo proibido entre '{origem}' e '{destino}'",
                    "InvariantGate",
                    {"origem": origem, "destino": destino},
                    modo=ModoFalhaMAST.CICLO_DEPENDENCIA,
                )
            adjacencias[origem].add(destino)
        return ResultadoValidacao.sucesso()

    def _eh_nova_aresta_dependencia(self, item: ItemPatch) -> bool:
        """Checa se a operação insere aresta do tipo depende_de."""
        if item.op != OperacaoPatch.ADD or not item.path.startswith("/arestas/"):
            return False
        return isinstance(item.value, dict) and item.value.get("tipo") == TipoAresta.DEPENDE_DE.value

    def _detectar_caminho(self, inicio: str, alvo: str, adj: Mapping[str, set[str]]) -> bool:
        """Busca em profundidade (DFS) iterativa para encontrar caminho entre dois nós."""
        if inicio == alvo:
            return True
        visitados: set[str] = set()
        pilha: list[str] = [inicio]
        while pilha:
            atual = pilha.pop()
            if atual == alvo:
                return True
            pilha.extend(self._sucessores_nao_visitados(atual, adj, visitados))
        return False

    def _sucessores_nao_visitados(
        self,
        atual: str,
        adj: Mapping[str, set[str]],
        visitados: set[str],
    ) -> tuple[str, ...]:
        """Marca o nó como visitado e devolve seus sucessores ainda inexplorados."""
        if atual in visitados:
            return ()
        visitados.add(atual)
        return tuple(vizinho for vizinho in adj.get(atual, set()) if vizinho not in visitados)
