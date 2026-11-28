"""T5o2.2: o `tirar_da_ponta` nao deixa o Goal preso quando o humano tem a branch do Goal aberta no checkout dele."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import cast

import pytest

from graphow.notas.conhecimento import CAMINHO_DO_ARQUIVO
from graphow.orquestrador.commit_do_conhecimento import TRAILER_DO_CONHECIMENTO, tirar_da_ponta
from graphow.orquestrador.contexto_do_laco import ContextoDoGoal
from graphow.orquestrador.git_do_goal import AreaDoGoal, FalhaDoGitDoGoal, GitDoGoal, preparar_area, sincronizar_ramo

from tests.orquestrador.apoio_git import criar_repositorio, git


@dataclass
class _Contexto:
    """O que o `tirar_da_ponta` le do contexto: o git da area, a area e o registro da ponta, que so conta as chamadas."""

    git: GitDoGoal
    area: Path
    area_do_goal: AreaDoGoal
    registros: list[str] = field(default_factory=list)

    def registrar_ponta(self) -> None:
        """Conta a chamada."""
        self.registros.append(self.git.head())


def _cenario(tmp_path: Path) -> tuple[_Contexto, Path, str, str]:
    """A branch do Goal com um commit de codigo e um do arquivo de conhecimento no topo, aberta no checkout do humano.

    Devolve (contexto, repositorio do humano, head, pai do commit do arquivo).
    """
    humano = criar_repositorio(tmp_path / "humano")
    git(humano, "branch", "goal")
    area = AreaDoGoal(humano, tmp_path / "clone", "goal", "main")
    preparar_area(area)
    for chave, valor in (("user.name", "Teste"), ("user.email", "teste@exemplo.invalid")):
        git(area.pasta, "config", chave, valor)
    (area.pasta / "codigo.txt").write_text("codigo\n", encoding="utf-8")
    git(area.pasta, "add", "-A")
    git(area.pasta, "commit", "-q", "-m", "Codigo do Goal")
    pai = git(area.pasta, "rev-parse", "HEAD").strip()
    (area.pasta / "k.md").write_text("k\n", encoding="utf-8")
    git(area.pasta, "add", "-A")
    git(area.pasta, "commit", "-q", "-m", f"Atualiza o conhecimento\n\n{TRAILER_DO_CONHECIMENTO}: {CAMINHO_DO_ARQUIVO}")
    sincronizar_ramo(area)
    git(humano, "checkout", "-q", "goal")
    return _Contexto(GitDoGoal(area.pasta), area.pasta, area), humano, git(area.pasta, "rev-parse", "HEAD").strip(), pai


def test_a_branch_aberta_no_checkout_do_humano_para_o_tirar_da_ponta_sem_mover_ref_edge_case(tmp_path: Path) -> None:
    """T5o2.2: o clone nao anda, o humano tambem nao, a ponta nao e registrada, e a recusa e a da branch aberta."""
    contexto, humano, head, _ = _cenario(tmp_path)

    with pytest.raises(FalhaDoGitDoGoal, match="aberta no checkout do humano"):
        tirar_da_ponta(cast(ContextoDoGoal, contexto))

    assert git(contexto.area, "rev-parse", "refs/heads/goal").strip() == head
    assert git(humano, "rev-parse", "refs/heads/goal").strip() == head
    assert contexto.registros == []


def test_a_chamada_seguinte_com_o_humano_fora_da_branch_tira_o_commit_e_a_area_prepara_nominal(tmp_path: Path) -> None:
    """T5o2.2: sem registro de rebase preso, a chamada que vem depois da saida do humano segue, e as refs andam juntas."""
    contexto, humano, head, pai = _cenario(tmp_path)
    with pytest.raises(FalhaDoGitDoGoal):
        tirar_da_ponta(cast(ContextoDoGoal, contexto))
    git(humano, "checkout", "-q", "main")

    assert tirar_da_ponta(cast(ContextoDoGoal, contexto)) is True

    assert git(contexto.area, "rev-parse", "refs/heads/goal").strip() == pai
    assert git(humano, "rev-parse", "refs/heads/goal").strip() == pai
    assert contexto.registros == [pai]
    preparar_area(contexto.area_do_goal)
