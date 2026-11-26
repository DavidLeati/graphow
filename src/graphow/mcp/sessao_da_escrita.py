"""A Sessao de uma escrita da memória: nasce no lote do primeiro registro, sob o Projeto do repositório.

O hook não cria nó. A sessão que só lê, ou que não grava, fica só na
telemetria; a que grava ganha a Sessao no mesmo lote do primeiro registro, com
o papel de quem escreve, e nenhuma nasce vazia. O Projeto é o do repositório
(`projeto_do_caminho`), e nasce no mesmo lote se o repositório ainda não tem um.
A Sessao que já existe, qualquer que seja o pai dela (um Setor, nas antigas),
é a que vale e não leva nada ao lote.
"""

from pathlib import Path

from graphow.core.types import StatusSessao, TipoAresta, TipoNo
from graphow.kernel.patch_models import ItemPatch
from graphow.mcp.goal_do_gerente import ArgumentoRecusado
from graphow.orquestrador.livro_razao import aresta, no, operacoes_do_projeto
from graphow.projection.graph_view import GrafoView
from graphow.projection.projeto_do_repositorio import projeto_do_caminho

CAMPO_ID_DA_SESSAO: str = "id_sessao"
CAMPO_REPOSITORIO: str = "repositorio"


def operacoes_da_sessao(view: GrafoView, id_sessao: str, repositorio: str) -> list[ItemPatch]:
    """O que o lote leva para a Sessao existir: nada, se ela existe; senão o Projeto (se falta), a Sessao ativa e o `contem`.

    O id que já é de outro tipo de nó e o repositório que não é uma pasta são recusados com o campo.
    """
    existente = view.obter_no(id_sessao)
    if existente is not None:
        return _sessao_que_existe(existente.tipo, id_sessao)
    raiz = Path(repositorio)
    if not repositorio.strip() or not raiz.is_dir():
        raise ArgumentoRecusado(
            "a Sessao ainda nao existe e o repositorio nao e uma pasta que existe: ele acha o Projeto dela",
            {"campo": CAMPO_REPOSITORIO, "valor": repositorio},
        )
    projeto = projeto_do_caminho(raiz, view)
    sessao = no(id_sessao, TipoNo.SESSAO, f"Sessao {id_sessao}", propriedades={"status": StatusSessao.ATIVA.value})
    return [*operacoes_do_projeto(view, projeto), sessao, aresta(projeto.id, id_sessao, TipoAresta.CONTEM)]


def _sessao_que_existe(tipo: TipoNo, id_sessao: str) -> list[ItemPatch]:
    """Nada a gravar quando o id é de uma Sessao; qualquer outro tipo é recusado."""
    if tipo != TipoNo.SESSAO:
        raise ArgumentoRecusado(
            f"o id ja e de um no {tipo.value}, e nao de uma Sessao",
            {"campo": CAMPO_ID_DA_SESSAO, "valor": id_sessao},
        )
    return []
