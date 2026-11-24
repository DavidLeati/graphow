"""A que Projeto um caminho pertence: o repositório que o contém, achado no grafo sem gravar nada.

O Projeto é o repositório (a raiz do git, normalizada), e não o nome da pasta:
dois repositórios com o mesmo nome de pasta são dois Projetos. A busca segue
esta ordem, e a primeira que acha responde:

1. a variável `GRAPHOW_PROJETO` com o id de um Projeto que existe (a
   configuração explícita; um id que não existe para com mensagem clara);
2. o Projeto cuja propriedade `repositorio`, normalizada, é a raiz;
3. o ambiente que o hook criou para a pasta, que ainda não diz o repositório
   dele: a primeira escrita o adota gravando a propriedade (`gravar_repositorio`);
4. nenhum: nasce um, com id `proj-<slug>` (ou o primeiro `proj-<slug>-N` livre).

Um Projeto que o humano criou e que não tem `repositorio` nunca é adotado
sozinho: o humano grava a propriedade. A consulta só lê o grafo; quem grava é
quem escreve, no mesmo lote da primeira escrita.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from itertools import count
import os
from pathlib import Path

from graphow.core.exceptions import GraphowError
from graphow.core.models import NoGrafo
from graphow.core.repositorio import (
    CAMPO_REPOSITORIO,
    chave_do_caminho,
    gerar_slug,
    localizar_raiz_do_repositorio,
    nome_da_raiz,
    texto_da_raiz,
)
from graphow.core.types import TipoNo
from graphow.projection.ambito import eh_ambiente_do_hook
from graphow.projection.graph_view import GrafoView

VARIAVEL_DO_PROJETO: str = "GRAPHOW_PROJETO"
PREFIXO_DE_PROJETO: str = "proj"


class ProjetoInexistente(GraphowError):
    """`GRAPHOW_PROJETO` diz um id que não é de um Projeto do grafo."""


@dataclass(frozen=True)
class ProjetoDoRepositorio:
    """O Projeto de um repositório: o id, o rótulo, a raiz como se grava e o que a primeira escrita faz com ele."""

    id: str
    rotulo: str
    repositorio: str
    existe: bool
    gravar_repositorio: bool = False


def projeto_do_caminho(caminho: Path, view: GrafoView, ambiente: Mapping[str, str] | None = None) -> ProjetoDoRepositorio:
    """O Projeto do repositório que contém o caminho, ou o que nasceria para ele; só lê o grafo."""
    raiz = localizar_raiz_do_repositorio(caminho)
    texto, chave = texto_da_raiz(raiz), chave_do_caminho(raiz)
    declarado = (os.environ if ambiente is None else ambiente).get(VARIAVEL_DO_PROJETO, "").strip()
    if declarado:
        return _do_ambiente(declarado, texto, view)
    pela_propriedade = _pela_propriedade(chave, view)
    if pela_propriedade is not None:
        return ProjetoDoRepositorio(pela_propriedade.id, pela_propriedade.rotulo, texto, existe=True)
    pasta = nome_da_raiz(raiz)
    do_hook = localizar_ambiente_do_hook(f"{PREFIXO_DE_PROJETO}-{gerar_slug(pasta)}", pasta, view, repositorio=chave)
    if do_hook is not None:
        return ProjetoDoRepositorio(do_hook.id, do_hook.rotulo, texto, existe=True, gravar_repositorio=True)
    novo = primeiro_id_livre(f"{PREFIXO_DE_PROJETO}-{gerar_slug(pasta)}", view)
    return ProjetoDoRepositorio(novo, pasta, texto, existe=False)


def localizar_ambiente_do_hook(id_derivado: str, nome: str, view: GrafoView, *, repositorio: str = "") -> NoGrafo | None:
    """O ambiente do repositório entre os que o hook criou: pelo id derivado ou pelo nome da pasta.

    Um Projeto de trabalho com o nome do repositório, ou até com o id derivado,
    não é o ambiente. Pendurar nele as sessões do hook o encheria de sessões e
    Runs de telemetria, que é justamente o que a separação evita. Com a chave
    do repositório dada, o ambiente que já foi adotado por outro repositório de
    mesmo nome de pasta não serve.
    """
    pelo_id = view.obter_no(id_derivado)
    if pelo_id is not None and _serve_ao_repositorio(pelo_id, repositorio):
        return pelo_id
    nome_normalizado = nome.strip().casefold()
    candidatos = [
        no
        for no in view.listar_nos_por_tipo(TipoNo.PROJETO)
        if _serve_ao_repositorio(no, repositorio) and no.rotulo.strip().casefold() == nome_normalizado
    ]
    return min(candidatos, key=lambda no: (no.ordem.seq_criacao, no.id), default=None)


def primeiro_id_livre(base: str, view: GrafoView) -> str:
    """O id derivado, se nenhum nó o usa; senão o primeiro `<id>-2`, `<id>-3`... livre.

    Criar com um id que já existe falharia o lote inteiro, e o Projeto nasceria
    sem o que o lote dependia dele.
    """
    if not view.contem_no(base):
        return base
    return next(candidato for candidato in (f"{base}-{n}" for n in count(2)) if not view.contem_no(candidato))


def repositorio_declarado(no: NoGrafo) -> str:
    """A propriedade `repositorio` do Projeto, vazia quando ele não a tem."""
    valor = no.obter_propriedade(CAMPO_REPOSITORIO)
    return valor.strip() if isinstance(valor, str) else ""


def _serve_ao_repositorio(no: NoGrafo, repositorio: str) -> bool:
    """O ambiente do hook que não é de outro repositório: sem `repositorio`, ou com o que se pede."""
    if not eh_ambiente_do_hook(no):
        return False
    declarado = repositorio_declarado(no)
    return not (repositorio and declarado and chave_do_caminho(declarado) != repositorio)


def _do_ambiente(id_projeto: str, texto: str, view: GrafoView) -> ProjetoDoRepositorio:
    """O Projeto que `GRAPHOW_PROJETO` declara: tem de existir, e vale sem conferir o repositório."""
    no = view.obter_no(id_projeto)
    if no is None or no.tipo != TipoNo.PROJETO:
        raise ProjetoInexistente(
            f"{VARIAVEL_DO_PROJETO} diz um Projeto que nao existe no grafo: use o id de um Projeto ou tire a variavel",
            {"id": id_projeto, "variavel": VARIAVEL_DO_PROJETO},
        )
    return ProjetoDoRepositorio(no.id, no.rotulo, repositorio_declarado(no) or texto, existe=True)


def _pela_propriedade(chave: str, view: GrafoView) -> NoGrafo | None:
    """O Projeto cuja propriedade `repositorio` é a raiz; vale o mais antigo quando há mais de um."""
    candidatos = [
        no
        for no in view.listar_nos_por_tipo(TipoNo.PROJETO)
        if repositorio_declarado(no) and chave_do_caminho(repositorio_declarado(no)) == chave
    ]
    return min(candidatos, key=lambda no: (no.ordem.seq_criacao, no.id), default=None)
