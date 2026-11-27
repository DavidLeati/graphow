"""Apoio da web (T4h2): o andaime antigo gravado como evento, sem portão, como o banco do dono o guarda.

Os testes de `tests/web` que leem o grafo do jeito de antes (Projeto, Setor e
Sessao ligados por `contem`; Task pendurada na Sessao por `produz`; o ambiente
que o hook criava) montam aqui o que o portão de hoje já não deixa escrever.
Quem testa a escrita pelo canvas usa a forma nova (`tests/apoio_do_livro.py`).
Este módulo só complementa o apoio: não altera nada dele.
"""

from typing import Any

from graphow.core.types import PapelAutor
from graphow.kernel.patch_models import ItemPatch, OperacaoPatch
from graphow.kernel.write_kernel import WriteKernel
from tests.apoio_do_livro import AUTOR_HUMANO, aresta, gravar_legado

AUTOR_DO_HOOK: str = "harness"


def no_rotulado(id_no: str, tipo: str, rotulo: str = "", /, **propriedades: Any) -> ItemPatch:
    """A criação de um nó com rótulo próprio (o do apoio usa o id como rótulo)."""
    valor = {"id": id_no, "tipo": tipo, "rotulo": rotulo or id_no, "propriedades": dict(propriedades)}
    return ItemPatch(op=OperacaoPatch.ADD, path=f"/nos/{id_no}", value=valor)


def gravar(kernel: WriteKernel, *operacoes: ItemPatch, papel: PapelAutor = PapelAutor.HUMANO, autor: str = AUTOR_HUMANO) -> None:
    """Grava o lote como evento, sem passar pelos portões."""
    gravar_legado(kernel, operacoes, papel, autor=autor)


def andaime_antigo(kernel: WriteKernel, sufixo: str = "", *, projeto: str = "", setor: str = "", sessao: str = "",
                   projeto_ja_existe: bool = False) -> None:
    """Projeto, Setor e Sessao ligados por `contem`; os ids saem do sufixo (`proj-a`) ou dos nomes dados."""
    ids = (projeto or f"proj{sufixo}", setor or f"setor{sufixo}", sessao or f"sess{sufixo}")
    novo_projeto = () if projeto_ja_existe else (no_rotulado(ids[0], "Projeto", f"Projeto {sufixo}".strip()),)
    gravar(
        kernel,
        *novo_projeto,
        no_rotulado(ids[1], "Setor", f"Setor {sufixo}".strip()),
        aresta(ids[0], ids[1], "contem"),
        no_rotulado(ids[2], "Sessao", f"Sessao {sufixo}".strip()),
        aresta(ids[1], ids[2], "contem"),
    )


def task_da_sessao(kernel: WriteKernel, sessao: str, id_task: str, rotulo: str = "", /, **propriedades: Any) -> None:
    """Uma Task pendurada na Sessao por `produz`, como o banco antigo tem."""
    gravar(kernel, no_rotulado(id_task, "Task", rotulo, **propriedades), aresta(sessao, id_task, "produz"))


def ambiente_do_hook(kernel: WriteKernel, nome: str = "meu-repo", sessao: str = "sess-hook") -> str:
    """O que o SessionStart de antes deixava: Projeto `proj-<nome>` e Setor `Memoria`, e, se há `sessao`, ela e o Run.

    Devolve o id do Setor.
    """
    projeto, setor = f"proj-{nome}", f"setor-{nome}-memoria"
    ambiente = (
        no_rotulado(projeto, "Projeto", nome),
        no_rotulado(setor, "Setor", "Memoria"),
        aresta(projeto, setor, "contem"),
    )
    run = f"run-{sessao}"
    da_sessao = () if not sessao else (
        no_rotulado(sessao, "Sessao", f"Sessao {sessao}", status="ativa"),
        aresta(setor, sessao, "contem"),
        no_rotulado(run, "Run", f"Execucao {run}"),
        aresta(sessao, run, "produz"),
        aresta(run, sessao, "ocorreu_em"),
    )
    gravar(kernel, *ambiente, *da_sessao, papel=PapelAutor.SISTEMA, autor=AUTOR_DO_HOOK)
    return setor
