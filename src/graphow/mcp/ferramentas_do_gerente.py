"""Ferramentas MCP do gerente: definir o Goal, registrar uma decisão (do Goal ou da sessão), ler as dúvidas e aprovar o plano.

O servidor abre com o papel humano, e o que estas ferramentas gravam é do
humano. O Goal pende do Projeto do repositório e o que ele guarda pende dele
por `contem` (mcp/goal_do_gerente.py); a aprovação do plano é a do `graphow
orquestrar --aprovar-plano` (orquestrador/aprovacao_do_plano.py).
"""

from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from graphow.core import aceite as a
from graphow.core.types import TipoAresta, TipoNo
from graphow.kernel.patch_models import ItemPatch
from graphow.mcp.decisao_da_sessao import operacoes_de_decisao_da_sessao
from graphow.mcp.espera import PoliticaEspera, Relogio, RelogioMonotonico
from graphow.mcp.goal_do_gerente import (
    ArgumentoRecusado,
    criterios_do_goal,
    goal_existente,
    id_do_goal_novo,
    operacoes_de_atualizacao,
    operacoes_de_criterios,
    operacoes_de_decisao,
    propriedades_do_goal,
    recusar_campos_da_spec,
    recusar_goal_repetido,
    recusar_spec_fixada,
)
from graphow.mcp.questoes_do_goal import goals_do_pedido, ha_questao_aberta, questoes_dos_goals
from graphow.mcp.sessao_da_escrita import operacoes_da_sessao
from graphow.mcp.submissao import ContextoFerramentaMCP, PedidoSubmissaoMCP, SubmissorPatchMCP
from graphow.orquestrador.aprovacao_do_plano import aprovar_o_plano
from graphow.orquestrador.livro_razao import aresta, no, operacoes_do_projeto, propriedade
from graphow.projection.graph_view import GrafoView
from graphow.projection.projeto_do_repositorio import projeto_do_caminho

CAMPOS_DO_CRITERIO_EDITAVEIS: tuple[str, ...] = (a.CAMPO_TEXTO, a.CAMPO_VERIFICACAO)
Lote = tuple[list[ItemPatch], dict[str, Any]]


class FerramentasDoGerente:
    """O que o gerente grava e lê do grafo: Goal, decisões, dúvidas e o portão do plano."""

    def __init__(
        self,
        contexto: ContextoFerramentaMCP,
        relogio: Relogio | None = None,
        politica: PoliticaEspera | None = None,
    ) -> None:
        self._contexto: ContextoFerramentaMCP = contexto
        self._submissor: SubmissorPatchMCP = SubmissorPatchMCP(contexto)
        self._relogio: Relogio = relogio or RelogioMonotonico()
        self._politica: PoliticaEspera = politica or PoliticaEspera()

    def obter_manipuladores(self) -> Mapping[str, Callable[[Mapping[str, Any]], dict[str, Any]]]:
        """Mapeia os nomes das ferramentas do gerente aos seus executores."""
        return {
            "definir_goal": self.definir_goal,
            "registrar_decisao": self.registrar_decisao,
            "questoes": self.questoes,
            "aprovar_plano": self.aprovar_plano,
        }

    def _view(self) -> GrafoView:
        """O grafo agora, no ramo principal."""
        return self._contexto.kernel.obter_view()

    def definir_goal(self, argumentos: Mapping[str, Any]) -> dict[str, Any]:
        """Cria ou atualiza o Goal e o que pende dele, num lote só."""
        if argumentos.get("id_goal"):
            operacoes, ids = self._atualizar(self._view(), argumentos)
        elif argumentos.get("repositorio"):
            operacoes, ids = self._criar(self._view(), argumentos)
        else:
            raise ArgumentoRecusado("informe o repositorio (criar) ou o id_goal (atualizar)", {"campo": "repositorio", "ou": "id_goal"})
        pedido = PedidoSubmissaoMCP(
            operacoes=tuple(operacoes), justificativa=f"Goal {ids['id_goal']} definido pelo gerente", identificadores_criados=ids
        )
        return self._submissor.submeter_e_relatar(pedido)

    def _criar(self, view: GrafoView, argumentos: Mapping[str, Any]) -> Lote:
        """O Projeto do repositório (se falta), o Goal sob ele, os critérios e as decisões."""
        for campo in ("titulo", "criterios"):
            if not argumentos.get(campo):
                raise ArgumentoRecusado("criar um Goal exige o campo", {"campo": campo})
        raiz = Path(str(argumentos["repositorio"]))
        if not raiz.is_dir():
            raise ArgumentoRecusado("o repositorio nao e uma pasta que existe", {"campo": "repositorio", "valor": str(raiz)})
        projeto = projeto_do_caminho(raiz, view)
        if projeto.existe:
            recusar_goal_repetido(view, projeto.id, str(argumentos["titulo"]))
        id_goal = id_do_goal_novo(view, str(argumentos["titulo"]))
        propriedades = propriedades_do_goal(argumentos)
        goal = [no(id_goal, TipoNo.GOAL, str(argumentos["titulo"]), propriedades=propriedades), aresta(projeto.id, id_goal, TipoAresta.CONTEM)]
        criterios, ids_criterios = operacoes_de_criterios(view, id_goal, argumentos["criterios"])
        decisoes, ids_decisoes = self._decisoes(view, id_goal, argumentos.get("decisoes") or [])
        ids = {"id_goal": id_goal, "id_projeto": projeto.id, "ids_criterios": ids_criterios, "ids_decisoes": ids_decisoes}
        return [*operacoes_do_projeto(view, projeto), *goal, *criterios, *decisoes], ids

    def _atualizar(self, view: GrafoView, argumentos: Mapping[str, Any]) -> Lote:
        """O título e as propriedades que a chamada traz, os critérios e as decisões novas; o Goal adotado pelo orquestrador é recusado."""
        id_goal = str(argumentos["id_goal"])
        goal = goal_existente(view, id_goal)
        if "repositorio" in argumentos:
            raise ArgumentoRecusado("o repositorio vale so ao criar: o Goal ja tem o Projeto dele", {"campo": "repositorio"})
        recusar_campos_da_spec(goal, argumentos)
        criterios, ids_criterios = self._criterios_da_atualizacao(view, id_goal, argumentos.get("criterios") or [])
        decisoes, ids_decisoes = self._decisoes(view, id_goal, argumentos.get("decisoes") or [])
        operacoes = [*operacoes_de_atualizacao(id_goal, argumentos), *criterios, *decisoes]
        return operacoes, {"id_goal": id_goal, "ids_criterios": ids_criterios, "ids_decisoes": ids_decisoes}

    def _criterios_da_atualizacao(
        self, view: GrafoView, id_goal: str, criterios: list[Mapping[str, Any]]
    ) -> tuple[list[ItemPatch], list[str]]:
        """Critério de código que o Goal tem é reescrito; o de código novo nasce (o Goal adotado já foi recusado antes)."""
        if not criterios:
            return [], []
        existentes = criterios_do_goal(view, id_goal)
        codigos = [str(criterio["codigo"]).strip().upper() for criterio in criterios]
        reescritos = [(existentes[codigo], criterio) for codigo, criterio in zip(codigos, criterios) if codigo in existentes]
        operacoes = [propriedade(no_.id, campo, criterio[campo]) for no_, criterio in reescritos for campo in CAMPOS_DO_CRITERIO_EDITAVEIS]
        novos = [criterio for codigo, criterio in zip(codigos, criterios) if codigo not in existentes]
        novas, ids = operacoes_de_criterios(view, id_goal, novos) if novos else ([], [])
        return [*operacoes, *novas], ids

    def _decisoes(self, view: GrafoView, id_goal: str, decisoes: list[Mapping[str, Any]]) -> tuple[list[ItemPatch], list[str]]:
        """As Decisions do lote, com os ids numerados a partir do que o grafo já tem."""
        operacoes: list[ItemPatch] = []
        ids: list[str] = []
        for decisao in decisoes:
            novas, id_decisao = operacoes_de_decisao(view, id_goal, decisao, usados=ids)
            operacoes += novas
            ids.append(id_decisao)
        return operacoes, ids

    def registrar_decisao(self, argumentos: Mapping[str, Any]) -> dict[str, Any]:
        """Grava uma Decision (ou restrição) num Goal que já existe, ou produzida pela Sessao; `substitui` aponta a que ela troca."""
        if bool(argumentos.get("id_goal")) == bool(argumentos.get("id_sessao")):
            raise ArgumentoRecusado("informe o id_goal (a decisao do Goal) ou o id_sessao (a da sessao): um so", {"campo": "id_goal", "ou": "id_sessao"})
        if argumentos.get("id_sessao"):
            return self._decisao_da_sessao(argumentos)
        if "repositorio" in argumentos:
            raise ArgumentoRecusado("o repositorio vale so com id_sessao: o Goal ja tem o Projeto dele", {"campo": "repositorio"})
        view = self._view()
        id_goal = str(argumentos["id_goal"])
        recusar_spec_fixada(goal_existente(view, id_goal), "id_goal", "a decisao ou restricao nova")
        operacoes, id_decisao = operacoes_de_decisao(view, id_goal, argumentos)
        pedido = PedidoSubmissaoMCP(
            operacoes=tuple(operacoes),
            justificativa=f"Decisao do Goal {id_goal}: {str(argumentos['texto'])[:80]}",
            identificadores_criados={"id_goal": id_goal, "id_decisao": id_decisao},
        )
        return self._submissor.submeter_e_relatar(pedido)

    def _decisao_da_sessao(self, argumentos: Mapping[str, Any]) -> dict[str, Any]:
        """A Decision produzida pela Sessao; a Sessao e o Projeto dela nascem no mesmo lote se faltam."""
        view = self._view()
        id_sessao = str(argumentos["id_sessao"])
        sessao = operacoes_da_sessao(view, id_sessao, str(argumentos.get("repositorio") or ""))
        operacoes, id_decisao = operacoes_de_decisao_da_sessao(view, id_sessao, argumentos)
        pedido = PedidoSubmissaoMCP(
            operacoes=tuple(sessao + operacoes),
            justificativa=f"Decisao da sessao {id_sessao}: {str(argumentos['texto'])[:80]}",
            identificadores_criados={"id_sessao": id_sessao, "id_decisao": id_decisao},
        )
        return self._submissor.submeter_e_relatar(pedido)

    def aprovar_plano(self, argumentos: Mapping[str, Any]) -> dict[str, Any]:
        """Aprova o plano e os testes de aceite do Goal, pelo mesmo caminho do `graphow orquestrar --aprovar-plano`."""
        id_goal = str(argumentos["id_goal"])
        mensagem = aprovar_o_plano(self._contexto.kernel, id_goal, self._contexto.identidade.autor)
        return {"sucesso": True, "id_goal": id_goal, "mensagem": mensagem}

    def questoes(self, argumentos: Mapping[str, Any]) -> dict[str, Any]:
        """As dúvidas do Goal ou do repositório; com `aguardar_segundos`, espera uma aberta ou o prazo."""
        goals = goals_do_pedido(self._view(), argumentos)
        prazo = self._politica.prazo_valido(argumentos["aguardar_segundos"]) if "aguardar_segundos" in argumentos else 0.0
        limite = self._relogio.agora() + prazo
        todas = questoes_dos_goals(self._view(), goals)
        while prazo and not ha_questao_aberta(todas) and self._relogio.agora() < limite:
            self._relogio.aguardar(self._politica.intervalo_segundos)
            todas = questoes_dos_goals(self._view(), goals)
        filtro = argumentos.get("status")
        questoes = [questao for questao in todas if filtro is None or questao["status"] == filtro]
        resposta: dict[str, Any] = {"sucesso": True, "total": len(questoes), "questoes": questoes}
        if prazo:
            resposta["expirou"] = not ha_questao_aberta(todas)
        return resposta
