"""Ferramentas MCP da memória em camadas: encerrar a sessão, registrar e promover aprendizados.

A Sessao nasce na primeira escrita (mcp/sessao_da_escrita.py): quem registra
uma Evidence ou um Aprendizado a traz no mesmo lote, sob o Projeto do
repositório, e a sessão que só lê não deixa nó. Encerrar a sessão é o gesto
que separa a memória de curto prazo da de longo prazo: é dele que o fechamento determinístico passa a abrir a vista e que o
motor reativo pede a condensação. Registrar um aprendizado é destilar o que
sobrevive ao projeto, com a origem obrigatória. Promover é dar-lhe alcance, e
isso fica com o humano, ou com o árbitro quando a política do projeto lhe
entrega o gesto (a promoção global é sempre do humano). Os alcances são o
Projeto e o global: sem alvo declarado, o alcance é o Projeto da sessão de
origem, e um Setor como alvo é recusado com o id do Projeto a usar. Consolidar
é registrar com `substitui`: um aprendizado que absorve vários, com a aresta
para cada absorvido no mesmo lote; o absorvido só sai da vista quando o humano
promove o consolidado.
"""

from collections.abc import Callable, Mapping
from typing import Any

from graphow.context.alcance_do_aprendizado import motivo_de_recusa_do_alvo, projeto_de_origem
from graphow.context.memoria import ALCANCE_GLOBAL, CAMPO_ALCANCE, CAMPO_COMO_APLICAR, ja_vale_para
from graphow.core.types import StatusSessao, TipoAresta, TipoNo
from graphow.kernel.patch_models import ItemPatch
from graphow.mcp.condensacao_da_sessao import operacoes_da_condensacao
from graphow.mcp.evidencia_da_sessao import (
    id_da_evidencia,
    operacoes_da_evidencia,
    recusar_ponteiro_incompleto,
    recusar_ponteiros_incompletos,
)
from graphow.mcp.goal_do_gerente import ArgumentoRecusado
from graphow.mcp.construcao_operacoes import (
    EspecificacaoAresta,
    EspecificacaoNo,
    gerar_identificador,
    montar_operacao_criar_aresta,
    montar_operacao_criar_no,
    montar_operacao_definir_propriedade,
)
from graphow.mcp.sessao_da_escrita import operacoes_da_sessao
from graphow.mcp.submissao import (
    ContextoFerramentaMCP,
    PedidoSubmissaoMCP,
    SubmissorPatchMCP,
    extrair_ramo,
)
from graphow.projection.graph_view import GrafoView

CAMPO_RESUMO: str = "resumo"
CAMPO_ORIGENS: str = "origens"
CAMPO_EVIDENCIAS: str = "evidencias"
CAMPO_SUBSTITUI: str = "substitui"
CAMPO_PROMOVIDO_POR: str = "promovido_por"
CAMPO_PROMOVIDO_POR_PAPEL: str = "promovido_por_papel"


class FerramentasMemoria:
    """Operações que movem conhecimento entre as camadas de memória do grafo."""

    def __init__(self, contexto: ContextoFerramentaMCP) -> None:
        self._contexto: ContextoFerramentaMCP = contexto
        self._submissor: SubmissorPatchMCP = SubmissorPatchMCP(contexto)

    def obter_manipuladores(self) -> Mapping[str, Callable[[Mapping[str, Any]], dict[str, Any]]]:
        """Mapeia os nomes das ferramentas de memória aos seus executores."""
        return {
            "encerrar_sessao": self.encerrar_sessao,
            "registrar_evidencia": self.registrar_evidencia,
            "registrar_aprendizado": self.registrar_aprendizado,
            "condensar_sessao": self.condensar_sessao,
            "promover_aprendizado": self.promover_aprendizado,
        }

    def encerrar_sessao(self, argumentos: Mapping[str, Any]) -> dict[str, Any]:
        """Fecha a Sessao e devolve o fechamento que a vista dela passa a abrir.

        É o gesto `encerrar_sessao` da política: do humano, ou do árbitro quando o projeto o entrega.
        """
        id_sessao = str(argumentos["id_sessao"])
        ramo = extrair_ramo(dict(argumentos))
        sessao = self._contexto.kernel.obter_view(ramo).obter_no(id_sessao)
        if sessao is None or sessao.tipo != TipoNo.SESSAO:
            return {"sucesso": False, "erro": f"Sessao '{id_sessao}' nao existe neste ramo"}
        pedido = PedidoSubmissaoMCP(
            operacoes=self._operacoes_de_encerramento(id_sessao, argumentos),
            justificativa=f"Encerramento da sessao {id_sessao}",
            ramo_id=ramo,
            identificadores_criados={"id_sessao": id_sessao},
        )
        resposta = self._submissor.submeter_e_relatar(pedido)
        if resposta["sucesso"]:
            resposta["fechamento"] = self._descrever_fechamento(id_sessao, ramo)
        return resposta

    def _operacoes_de_encerramento(self, id_sessao: str, argumentos: Mapping[str, Any]) -> tuple[ItemPatch, ...]:
        """Status concluida e, quando declarado, o resumo de quem encerra."""
        operacoes = [montar_operacao_definir_propriedade(id_sessao, "status", StatusSessao.CONCLUIDA.value)]
        resumo = str(argumentos.get(CAMPO_RESUMO, "") or "").strip()
        if resumo:
            operacoes.append(montar_operacao_definir_propriedade(id_sessao, CAMPO_RESUMO, resumo))
        return tuple(operacoes)

    def _descrever_fechamento(self, id_sessao: str, ramo: str) -> dict[str, object]:
        """O esqueleto determinístico da sessão recém-fechada, para quem encerrou conferir."""
        resumo = self._contexto.kernel.obter_view(ramo).obter_resumo(id_sessao)
        if resumo is None:
            return {}
        return resumo.fechamento.em_dicionario()

    def condensar_sessao(self, argumentos: Mapping[str, Any]) -> dict[str, Any]:
        """Grava na Sessao o corpo e as origens da condensação; a vista dela passa a abrir por ele."""
        id_sessao = str(argumentos["id_sessao"])
        operacoes = operacoes_da_condensacao(self._contexto.kernel.obter_view(), argumentos, self._contexto.identidade)
        pedido = PedidoSubmissaoMCP(
            operacoes=operacoes,
            justificativa=f"Condensacao da sessao {id_sessao}",
            identificadores_criados={"id_sessao": id_sessao},
        )
        return self._submissor.submeter_e_relatar(pedido)

    def registrar_evidencia(self, argumentos: Mapping[str, Any]) -> dict[str, Any]:
        """Grava a Evidence da sessão; a Sessao e o Projeto dela nascem no mesmo lote se ainda faltam."""
        view = self._contexto.kernel.obter_view()
        id_sessao = str(argumentos["id_sessao"])
        recusar_ponteiro_incompleto(argumentos, self._contexto.identidade.papel.value)
        id_evidencia = id_da_evidencia(view, id_sessao)
        operacoes = operacoes_da_sessao(view, id_sessao, str(argumentos["repositorio"]))
        pedido = PedidoSubmissaoMCP(
            operacoes=tuple(operacoes + operacoes_da_evidencia(id_evidencia, argumentos, id_sessao)),
            justificativa=f"Evidencia da sessao {id_sessao}: {str(argumentos['afirmacao']).strip()[:80]}",
            identificadores_criados={"id_sessao": id_sessao, "id_evidencia": id_evidencia},
        )
        return self._submissor.submeter_e_relatar(pedido)

    def registrar_aprendizado(self, argumentos: Mapping[str, Any]) -> dict[str, Any]:
        """Cria o Aprendizado produzido pela sessão, derivado de cada origem e de cada Evidence do pedido.

        A Sessao (e o Projeto) nascem no mesmo lote se faltam, e a recusa de uma origem ou de um ponteiro
        vem antes do kernel, com o campo.
        """
        view = self._contexto.kernel.obter_view()
        id_sessao = str(argumentos["id_sessao"])
        evidencias = list(argumentos.get(CAMPO_EVIDENCIAS) or [])
        origens = self._ids_declarados(argumentos, CAMPO_ORIGENS)
        self._recusar_pedido(view, argumentos, origens)
        ids_evidencias = self._ids_das_evidencias(view, id_sessao, len(evidencias))
        id_aprendizado = gerar_identificador("apr")
        operacoes = [
            *operacoes_da_sessao(view, id_sessao, str(argumentos["repositorio"])),
            *self._operacoes_das_evidencias(evidencias, ids_evidencias, id_sessao),
            *self._operacoes_de_registro(id_aprendizado, argumentos, (*origens, *ids_evidencias)),
        ]
        pedido = PedidoSubmissaoMCP(
            operacoes=tuple(operacoes),
            justificativa=f"Registro de aprendizado: {str(argumentos['afirmacao']).strip()}",
            identificadores_criados={"id_sessao": id_sessao, "id_aprendizado": id_aprendizado, "ids_evidencias": list(ids_evidencias)},
        )
        return self._submissor.submeter_e_relatar(pedido)

    def _recusar_pedido(self, view: GrafoView, argumentos: Mapping[str, Any], origens: tuple[str, ...]) -> None:
        """Sem nenhuma origem, com ponteiro pela metade ou com um id que não existe, o pedido volta recusado com o campo."""
        evidencias = list(argumentos.get(CAMPO_EVIDENCIAS) or [])
        if not origens and not evidencias:
            raise ArgumentoRecusado(
                "um aprendizado precisa de ao menos uma origem: os ids dos nos de onde ele saiu em 'origens', ou Evidence novas em 'evidencias'",
                {"campo": CAMPO_ORIGENS},
            )
        recusar_ponteiros_incompletos(evidencias, self._contexto.identidade.papel.value, CAMPO_EVIDENCIAS)
        for campo, ids in ((CAMPO_ORIGENS, origens), (CAMPO_SUBSTITUI, self._ids_declarados(argumentos, CAMPO_SUBSTITUI))):
            inexistente = next((id_no for id_no in ids if not view.contem_no(id_no)), None)
            if inexistente is not None:
                raise ArgumentoRecusado("o id nao existe no grafo", {"campo": campo, "valor": inexistente})

    def _ids_das_evidencias(self, view: GrafoView, id_sessao: str, quantas: int) -> tuple[str, ...]:
        """Um id livre por Evidence do pedido."""
        ids: list[str] = []
        for _ in range(quantas):
            ids.append(id_da_evidencia(view, id_sessao, ids))
        return tuple(ids)

    def _operacoes_das_evidencias(self, evidencias: list[Any], ids: tuple[str, ...], id_sessao: str) -> list[ItemPatch]:
        """Cada Evidence do pedido, produzida pela sessão."""
        return [operacao for item, id_evidencia in zip(evidencias, ids) for operacao in operacoes_da_evidencia(id_evidencia, item, id_sessao)]

    def _ids_declarados(self, argumentos: Mapping[str, Any], campo: str) -> tuple[str, ...]:
        """Ids informados no campo, sem vazios e sem repetição, na ordem declarada."""
        brutos = argumentos.get(campo, [])
        if not isinstance(brutos, (list, tuple)):
            return ()
        return tuple(dict.fromkeys(str(item).strip() for item in brutos if str(item).strip()))

    def _operacoes_de_registro(
        self,
        id_aprendizado: str,
        argumentos: Mapping[str, Any],
        origens: tuple[str, ...],
    ) -> tuple[ItemPatch, ...]:
        """O nó, o vínculo com a sessão, uma aresta de origem por nó de onde saiu e uma de substituição por absorvido."""
        especificacao = EspecificacaoNo(
            id=id_aprendizado,
            tipo=TipoNo.APRENDIZADO,
            rotulo=str(argumentos["afirmacao"]).strip(),
            propriedades={CAMPO_COMO_APLICAR: str(argumentos.get(CAMPO_COMO_APLICAR, "") or "").strip()},
        )
        producao = EspecificacaoAresta(
            id=f"prod-{id_aprendizado}",
            origem_id=str(argumentos["id_sessao"]),
            destino_id=id_aprendizado,
            tipo=TipoAresta.PRODUZ,
        )
        cabeca = (montar_operacao_criar_no(especificacao), montar_operacao_criar_aresta(producao))
        absorvidos = self._ids_declarados(argumentos, CAMPO_SUBSTITUI)
        return cabeca + self._derivacoes(id_aprendizado, origens) + self._substituicoes(id_aprendizado, absorvidos)

    def _derivacoes(self, id_aprendizado: str, origens: tuple[str, ...]) -> tuple[ItemPatch, ...]:
        """Uma aresta `deriva_de` por origem: é o que o InvariantGate exige no mesmo lote."""
        return tuple(
            montar_operacao_criar_aresta(
                EspecificacaoAresta(
                    id=f"deriv-{id_aprendizado}-{origem}",
                    origem_id=id_aprendizado,
                    destino_id=origem,
                    tipo=TipoAresta.DERIVA_DE,
                )
            )
            for origem in origens
        )

    def _substituicoes(self, id_aprendizado: str, absorvidos: tuple[str, ...]) -> tuple[ItemPatch, ...]:
        """Uma aresta `substitui` por absorvido: a consolidação, que só vale na vista quando o humano promover."""
        return tuple(
            montar_operacao_criar_aresta(
                EspecificacaoAresta(
                    id=f"subst-{id_aprendizado}-{antigo}",
                    origem_id=id_aprendizado,
                    destino_id=antigo,
                    tipo=TipoAresta.SUBSTITUI,
                )
            )
            for antigo in absorvidos
        )

    def promover_aprendizado(self, argumentos: Mapping[str, Any]) -> dict[str, Any]:
        """Dá alcance ao Aprendizado: `vale_para` um Projeto, ou a marca global; sem alvo, o Projeto de origem."""
        id_aprendizado = str(argumentos["id_aprendizado"])
        ramo = extrair_ramo(dict(argumentos))
        view = self._contexto.kernel.obter_view(ramo)
        id_alvo = str(argumentos.get("id_alvo", "") or "").strip()
        eh_global = bool(argumentos.get("global", False))
        if not id_alvo and not eh_global:
            id_alvo = projeto_de_origem(id_aprendizado, view)
        erro = self._erro_do_alvo(id_alvo, eh_global, view)
        if erro:
            return {"sucesso": False, "erro": erro}
        ja_promovido = bool(id_alvo) and ja_vale_para(id_aprendizado, id_alvo, view)
        pedido = PedidoSubmissaoMCP(
            operacoes=self._operacoes_com_proveniencia(
                id_aprendizado, "" if ja_promovido else id_alvo, eh_global
            ),
            justificativa=f"Promocao do aprendizado {id_aprendizado}",
            ramo_id=ramo,
            identificadores_criados={"id_aprendizado": id_aprendizado},
        )
        resposta = self._submissor.submeter_e_relatar(pedido)
        resposta["alcance"] = id_alvo or ALCANCE_GLOBAL
        return resposta

    def _erro_do_alvo(self, id_alvo: str, eh_global: bool, view: GrafoView) -> str:
        """Por que a promoção não segue: sem alvo e sem origem, ou um Setor como alvo; vazio quando segue."""
        if not id_alvo and not eh_global:
            return (
                "Aprendizado sem sessao de origem neste ramo: informe 'id_alvo' (um Projeto) "
                "ou 'global': true"
            )
        return motivo_de_recusa_do_alvo(id_alvo, view) if id_alvo else ""

    def _operacoes_com_proveniencia(self, id_aprendizado: str, id_alvo: str, eh_global: bool) -> tuple[ItemPatch, ...]:
        """A promoção e, havendo uma, quem a fez e com que papel: é o que alimenta o selo e a auditoria da UI.

        Promoção repetida a um alcance que já vale não muda nada, e não troca o promotor original.
        """
        promocao = self._operacoes_de_promocao(id_aprendizado, id_alvo, eh_global)
        if not promocao:
            return promocao
        identidade = self._contexto.identidade
        return promocao + (
            montar_operacao_definir_propriedade(id_aprendizado, CAMPO_PROMOVIDO_POR, identidade.autor),
            montar_operacao_definir_propriedade(id_aprendizado, CAMPO_PROMOVIDO_POR_PAPEL, identidade.papel.value),
        )

    def _operacoes_de_promocao(self, id_aprendizado: str, id_alvo: str, eh_global: bool) -> tuple[ItemPatch, ...]:
        """A marca global como propriedade e o alcance por contêiner como aresta."""
        operacoes: list[ItemPatch] = []
        if eh_global:
            operacoes.append(montar_operacao_definir_propriedade(id_aprendizado, CAMPO_ALCANCE, ALCANCE_GLOBAL))
        if id_alvo:
            alcance = EspecificacaoAresta(
                id=f"vale-{id_aprendizado}-{id_alvo}",
                origem_id=id_aprendizado,
                destino_id=id_alvo,
                tipo=TipoAresta.VALE_PARA,
            )
            operacoes.append(montar_operacao_criar_aresta(alcance))
        return tuple(operacoes)
