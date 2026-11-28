"""A memória que uma execução da bancada herda de outra: `graphow bancada rodar ... --memoria-de <pasta>`.

A execução anterior tem de ser do mesmo projeto e da arquitetura `orquestrar`,
e é a única que tem Goal, Projeto e aprendizados no banco. A bancada copia o
banco dela (e o que o SQLite deixou ao lado) para a execução nova, antes
do laço, e nunca abre a original. O laço da execução nova recebe o id do
Projeto da anterior por argumento: o repositório é outro, e sem o id o Projeto
nasceria novo e a promoção da anterior não chegaria ao briefing. A cópia é lida
uma vez, para dizer em `execucao.json` de onde veio a memória e quantos
aprendizados vigentes ela trazia no começo.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
from typing import Any

from graphow.bancada.arquitetura_orquestrar import ARQUIVO_DA_PARADA
from graphow.bancada.projetos import ErroDaBancada
from graphow.context.alcance_do_aprendizado import alcances_efetivos
from graphow.context.memoria import ALCANCE_GLOBAL, aprendizados_vigentes
from graphow.core.types import TipoAresta, TipoNo
from graphow.kernel.composicao import montar_kernel_sqlite
from graphow.projection.graph_view import GrafoView
from graphow.storage.sqlite_store import SQLiteEventStore

SUFIXOS_DO_SQLITE: tuple[str, ...] = ("-wal", "-shm")


@dataclass(frozen=True)
class MemoriaHerdada:
    """De onde veio a memória da execução, o Projeto que ela traz e quantos vigentes o alcançavam no começo."""

    pasta: Path
    id_do_projeto: str
    vigentes: int

    def em_dicionario(self) -> dict[str, Any]:
        """O registro em `execucao.json`."""
        return {"pasta": str(self.pasta), "projeto": self.id_do_projeto, "vigentes": self.vigentes}


def herdar_memoria(anterior: Path, banco: Path) -> MemoriaHerdada:
    """Copia o banco da execução anterior para `banco` e lê da cópia o Projeto e os vigentes."""
    for sufixo in ("", *SUFIXOS_DO_SQLITE):
        if (anterior / f"{banco.name}{sufixo}").is_file():
            shutil.copyfile(anterior / f"{banco.name}{sufixo}", banco.with_name(f"{banco.name}{sufixo}"))
    id_goal = _id_do_goal(anterior / ARQUIVO_DA_PARADA)
    with SQLiteEventStore(banco) as store:
        view = montar_kernel_sqlite(store).obter_view()
        projeto = _projeto_do_goal(view, id_goal, anterior)
        return MemoriaHerdada(anterior, projeto, _vigentes_do_projeto(view, projeto))


def _id_do_goal(parada: Path) -> str:
    """O id do Goal que a execução anterior conduziu, de `orquestrar.json`."""
    try:
        dados = json.loads(parada.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as erro:
        raise ErroDaBancada("registro da bancada ausente ou ilegivel", {"arquivo": str(parada), "erro": str(erro)}) from erro
    return str(dados.get("id_goal", "")) if isinstance(dados, dict) else ""


def _projeto_do_goal(view: GrafoView, id_goal: str, anterior: Path) -> str:
    """O Projeto que contém o Goal da execução anterior."""
    for aresta in view.obter_arestas_entrada(id_goal, TipoAresta.CONTEM) if id_goal else ():
        origem = view.obter_no(aresta.origem_id)
        if origem is not None and origem.tipo == TipoNo.PROJETO:
            return origem.id
    raise ErroDaBancada("o Goal da execucao anterior nao esta num Projeto do banco dela", {"memoria": str(anterior), "id_goal": id_goal})


def _vigentes_do_projeto(view: GrafoView, id_do_projeto: str) -> int:
    """Os aprendizados vigentes que alcançam o Projeto: os promovidos a ele (ou a um Setor dele) e os globais."""
    agora = datetime.now(timezone.utc).isoformat()
    return sum(
        1
        for no in aprendizados_vigentes(view, agora)
        if {ALCANCE_GLOBAL, id_do_projeto}.intersection(alcances_efetivos(no, view))
    )
