"""Controlador REST da busca textual da interface, na mesma ordem que o agente vê.

A busca rápida e o painel de busca olhavam só os nós carregados no canvas. Com o
recorte resolvido no servidor, isso deixou de ser o grafo: um canvas colapsado em
sessões tem dezoito nós, e procurar uma tarefa ali devolvia nada. Aqui a busca
corre sobre o ramo inteiro, com o ranking e o corte de `buscar` do MCP, e cada
linha volta com o que a tela precisa para chegar ao nó — a sessão que o contém e
o trecho onde o termo apareceu.
"""

from collections.abc import Iterable, Mapping
from typing import Any

from graphow.core.models import NoGrafo
from graphow.core.types import TipoNo
from graphow.kernel.write_kernel import WriteKernel
from graphow.projection.graph_view import GrafoView
from graphow.projection.ranking_busca import CASOU_NAS_PROPRIEDADES, CriterioBusca, ResultadoRanqueado, ranquear
from graphow.web.dto import RequisicaoBusca
from graphow.web.legado_do_canvas import levantar_legado
from graphow.web.mapeamento_escopo import MapeadorEscopo

FOLGA_ANTES_DO_TERMO: int = 60
FOLGA_DEPOIS_DO_TERMO: int = 100
RETICENCIAS: str = "…"

# Coordenada do canvas casa com qualquer busca por número e não diz nada a quem lê.
CHAVES_FORA_DO_TRECHO: frozenset[str] = frozenset({"pos_x", "pos_y"})


class BuscaWebController:
    """Busca textual ranqueada sobre o grafo inteiro do ramo."""

    def __init__(self, kernel: WriteKernel, mapeador: MapeadorEscopo | None = None) -> None:
        self._kernel: WriteKernel = kernel
        self._mapeador: MapeadorEscopo = mapeador or MapeadorEscopo()

    def buscar(self, req: RequisicaoBusca) -> dict[str, Any]:
        """Ranqueia, corta no limite e diz quantos existem no total."""
        tipos, invalidos = converter_tipos_de_no(req.tipos)
        if invalidos:
            return {"sucesso": False, "mensagem": f"Tipos de no desconhecidos: {', '.join(invalidos)}"}
        view = self._kernel.obter_view(req.ramo_id)
        tipos = tipos_visiveis(tipos)
        if not tipos:
            return {"sucesso": True, "termo": req.termo, "total": 0, "exibidos": 0, "truncado": False, "resultados": []}
        candidatos = self._candidatos(view, tipos, req)
        resultado = ranquear(candidatos, CriterioBusca(termo=req.termo, tipos=tipos, limite=req.limite))
        sessoes = self._mapeador.mapear_sessoes(view)
        goals = self._mapeador.mapear_goals(view)
        return {
            "sucesso": True,
            "termo": req.termo,
            "total": resultado.total_encontrado,
            "exibidos": len(resultado.itens),
            "truncado": resultado.truncado,
            "resultados": [self._linha(item, req.termo, sessoes=sessoes, goals=goals) for item in resultado.itens],
        }

    def _candidatos(self, view: GrafoView, tipos: tuple[TipoNo, ...], req: RequisicaoBusca) -> tuple[NoGrafo, ...]:
        """Os nós dos tipos pedidos; o legado só entra quando a busca o pede.

        O corte do legado vem antes do ranking: cortar depois deixaria a página
        com menos itens do que o limite pedido.
        """
        legado = levantar_legado(view, self._mapeador.mapear_setores(view))
        return tuple(
            no for no in view.listar_todos_os_nos()
            if no.tipo in tipos and (req.legado or not legado.contem(no.id))
        )

    def _linha(
        self, item: ResultadoRanqueado, termo: str, *, sessoes: Mapping[str, str], goals: Mapping[str, str],
    ) -> dict[str, Any]:
        """Linha esquelética do ranking, acrescida do caminho até o nó e do trecho."""
        casou_nas_propriedades = item.onde_casou == CASOU_NAS_PROPRIEDADES
        return {
            **item.em_dicionario(),
            "sessao_id": sessoes.get(item.no.id),
            "goal_id": goals.get(item.no.id) if item.no.tipo != TipoNo.GOAL else None,
            "status": item.no.obter_propriedade("status"),
            "trecho": extrair_trecho(item.no, termo) if casou_nas_propriedades else None,
        }


def tipos_visiveis(pedidos: tuple[TipoNo, ...]) -> tuple[TipoNo, ...]:
    """Os tipos que a busca pode devolver: o nó Governanca nunca, nem quando é pedido.

    Sem tipo pedido a busca olha todos, então a lista dos visíveis é montada
    aqui; pedido só o Governanca, nada resta a buscar (vazio, e não "todos").
    """
    if not pedidos:
        return tuple(tipo for tipo in TipoNo if tipo != TipoNo.GOVERNANCA)
    return tuple(tipo for tipo in pedidos if tipo != TipoNo.GOVERNANCA)


def converter_tipos_de_no(brutos: Iterable[str]) -> tuple[tuple[TipoNo, ...], tuple[str, ...]]:
    """Separa os tipos textuais entre membros da ontologia e desconhecidos."""
    aceitos: list[TipoNo] = []
    invalidos: list[str] = []
    for bruto in brutos:
        tipo = _tipo_ou_none(bruto)
        if tipo is None:
            invalidos.append(bruto)
            continue
        aceitos.append(tipo)
    return (tuple(aceitos), tuple(invalidos))


def _tipo_ou_none(bruto: str) -> TipoNo | None:
    """Converte o texto em tipo de nó com a mesma tolerância de caixa do MCP."""
    try:
        return TipoNo(bruto.strip().capitalize())
    except ValueError:
        return None


def extrair_trecho(no: NoGrafo, termo: str) -> dict[str, str] | None:
    """Primeira propriedade em que o termo aparece, com uma janela de texto em volta."""
    termo_normalizado = termo.strip().lower()
    if not termo_normalizado:
        return None
    for chave, valor in no.propriedades.items():
        texto = str(valor)
        posicao = texto.lower().find(termo_normalizado)
        if chave in CHAVES_FORA_DO_TRECHO or posicao < 0:
            continue
        return {"chave": chave, "texto": _janela(texto, posicao, len(termo_normalizado))}
    return None


def _janela(texto: str, posicao: int, tamanho_termo: int) -> str:
    """Recorta o texto em volta do termo, marcando com reticências o que ficou de fora."""
    inicio = max(0, posicao - FOLGA_ANTES_DO_TERMO)
    fim = min(len(texto), posicao + tamanho_termo + FOLGA_DEPOIS_DO_TERMO)
    prefixo = RETICENCIAS if inicio > 0 else ""
    sufixo = RETICENCIAS if fim < len(texto) else ""
    return f"{prefixo}{texto[inicio:fim].strip()}{sufixo}"
