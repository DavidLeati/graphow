"""Controlador REST do modo: o que a aba de configurações lê e o que o humano grava nela.

O modo do Projeto (`supervisionado` ou `autonomo`) e a regra que o escolhe
moram em `core/modo_do_projeto.py`. Aqui só se lê: o modo de cada Projeto com
a origem dita (a que veio da conversão da governança antiga também) e o modo
gravado em cada Goal aberto dele. A escrita é uma só, `Projeto.modo`, sempre
humana: a identidade é a do servidor, e o meta-portão do kernel recusa qualquer
outra.
"""

from collections.abc import Mapping
from http import HTTPStatus
from typing import Any

from graphow.core.models import NoGrafo
from graphow.core.modo_do_projeto import (
    ID_DO_NO_GLOBAL_ANTIGO,
    PROPRIEDADE_MODO_DO_PROJETO,
    escolher_modo,
    validar_modo_do_projeto,
)
from graphow.core.types import PapelAutor, TipoNo
from graphow.harness.pendencias_do_projeto import DescendenciaDoProjeto, goal_esta_aberto
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.kernel.write_kernel import WriteKernel
from graphow.orquestrador.modelo_do_goal import CAMPO_ORQUESTRACAO
from graphow.projection.graph_view import GrafoView
from graphow.web.dto import RequisicaoModo, RespostaHttpWeb
from graphow.web.identidade_web import IdentidadeSessaoWeb

MENSAGEM_SEM_MODO: str = "Informe o modo: supervisionado ou autonomo"
MENSAGEM_GRAVADO: str = "Modo gravado"
MENSAGEM_NADA_A_GRAVAR: str = "Nada a gravar"


class ModoWebController:
    """Lê o modo dos Projetos e dos Goals abertos do ramo para a tela, e grava o modo do Projeto pelo humano."""

    def __init__(self, kernel: WriteKernel, identidade: IdentidadeSessaoWeb | None = None) -> None:
        self._kernel: WriteKernel = kernel
        self._identidade: IdentidadeSessaoWeb = identidade or IdentidadeSessaoWeb()

    def obter(self, ramo_id: str = "main") -> RespostaHttpWeb:
        """Cada Projeto com o modo, a origem e os Goals abertos dele, pelo rótulo do Projeto."""
        view = self._kernel.obter_view(ramo_id)
        projetos = sorted(view.listar_nos_por_tipo(TipoNo.PROJETO), key=lambda no: (no.rotulo.casefold(), no.id))
        corpo = {
            "sucesso": True,
            "ramo_id": ramo_id,
            "versao_log": view.estado.versao_log,
            "projetos": [_descrever_projeto(no, view) for no in projetos],
        }
        return RespostaHttpWeb(corpo)

    def gravar(self, id_projeto: str, req: RequisicaoModo) -> RespostaHttpWeb:
        """Grava `Projeto.modo`; repetir o que o Projeto já declara não escreve nada."""
        projeto = self._kernel.obter_view(req.ramo_id).obter_no(id_projeto)
        if projeto is None or projeto.tipo != TipoNo.PROJETO:
            return _nao_encontrado(f"Projeto '{id_projeto}' nao encontrado neste ramo")
        problemas = [MENSAGEM_SEM_MODO] if req.modo is None else validar_modo_do_projeto(req.modo)
        if problemas:
            return _recusa(problemas)
        if projeto.propriedades.get(PROPRIEDADE_MODO_DO_PROJETO) == req.modo:
            return self._descrever_gravacao(id_projeto, MENSAGEM_NADA_A_GRAVAR, req.ramo_id)
        recibo = self._submeter(id_projeto, str(req.modo), req.ramo_id)
        if not recibo.sucesso:
            corpo = {"sucesso": False, "mensagem": recibo.mensagem, "versao_log": recibo.versao_log, "problemas": []}
            return RespostaHttpWeb(corpo, HTTPStatus.BAD_REQUEST)
        return self._descrever_gravacao(id_projeto, MENSAGEM_GRAVADO, req.ramo_id)

    def _submeter(self, id_projeto: str, modo: str, ramo_id: str) -> Any:
        """O lote de uma operação só, sob a identidade do servidor, e o recibo do kernel."""
        caminho = f"/nos/{id_projeto}/propriedades/{PROPRIEDADE_MODO_DO_PROJETO}"
        dados = DadosPropostaPatch(
            autor=self._identidade.autor,
            papel=PapelAutor(self._identidade.papel_textual),
            operacoes=(ItemPatch(op=OperacaoPatch.REPLACE, path=caminho, value=modo),),
            justificativa=f"Modo do Projeto {id_projeto}: {modo}",
            ramo_id=ramo_id,
        )
        return self._kernel.submeter_patch(PropostaPatch.criar(dados))

    def _descrever_gravacao(self, id_projeto: str, mensagem: str, ramo_id: str) -> RespostaHttpWeb:
        """O recibo: o modo que vale no Projeto depois da gravação, com a origem."""
        view = self._kernel.obter_view(ramo_id)
        projeto = view.obter_no(id_projeto)
        descricao = _descrever_projeto(projeto, view) if projeto is not None else {}
        return RespostaHttpWeb({"sucesso": True, "mensagem": mensagem, "versao_log": view.estado.versao_log, **descricao})


def _descrever_projeto(projeto: NoGrafo, view: GrafoView) -> dict[str, Any]:
    """O Projeto como a aba o mostra: o modo que vale, a origem, se está gravado no Projeto e os Goals abertos."""
    global_antigo = _global_antigo(view)
    escolhido = escolher_modo(None, projeto.propriedades, global_antigo.propriedades if global_antigo else None, id_projeto=projeto.id)
    goals = DescendenciaDoProjeto.de(projeto.id, view).do_tipo(TipoNo.GOAL, goal_esta_aberto)
    return {
        "id_projeto": projeto.id,
        "rotulo": projeto.rotulo,
        "modo": escolhido.modo,
        "origem": escolhido.origem,
        "declarado": not validar_modo_do_projeto(projeto.propriedades.get(PROPRIEDADE_MODO_DO_PROJETO)),
        "goals": [_descrever_goal(goal) for goal in goals],
    }


def _global_antigo(view: GrafoView) -> NoGrafo | None:
    """O nó `governanca-global`; o recorte anonimizado do banco real o guarda com outro id, e então vale o único nó Governanca."""
    no = view.obter_no(ID_DO_NO_GLOBAL_ANTIGO)
    if no is not None:
        return no
    todos = view.listar_nos_por_tipo(TipoNo.GOVERNANCA)
    return todos[0] if len(todos) == 1 else None


def _descrever_goal(goal: NoGrafo) -> dict[str, Any]:
    """O Goal aberto: o modo que o laço gravou nele e de onde veio; sem modo (nulo) quando o orquestrador não o conduz."""
    orquestracao = goal.propriedades.get(CAMPO_ORQUESTRACAO)
    conduzido = orquestracao if isinstance(orquestracao, Mapping) else {}
    modo = conduzido.get("modo")
    return {
        "id": goal.id,
        "rotulo": goal.rotulo,
        "modo": str(modo) if modo else None,
        "origem_do_modo": str(conduzido.get("origem_do_modo", "")),
    }


def _nao_encontrado(mensagem: str) -> RespostaHttpWeb:
    """A resposta 404 de um alvo que não existe neste ramo."""
    return RespostaHttpWeb({"sucesso": False, "mensagem": mensagem}, HTTPStatus.NOT_FOUND)


def _recusa(problemas: list[str]) -> RespostaHttpWeb:
    """A resposta 400 de um modo ausente ou fora dos dois, com cada problema."""
    corpo = {"sucesso": False, "mensagem": "Modo invalido: " + "; ".join(problemas), "problemas": problemas}
    return RespostaHttpWeb(corpo, HTTPStatus.BAD_REQUEST)
