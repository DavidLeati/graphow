"""T5k.1 (parte do laco): o Projeto do Goal pode ser dito por argumento, sem tocar o ambiente do processo."""

import dataclasses
import os
from pathlib import Path

import pytest

from graphow.core.types import TipoAresta, TipoNo
from graphow.orquestrador.contexto_do_laco import MotivoDaParada, OpcoesDoLaco
from graphow.projection.projeto_do_repositorio import VARIAVEL_DO_PROJETO

from tests.orquestrador.apoio_laco import Bancada, montar_bancada, roteiro_completo

SEM_ORCAMENTO: OpcoesDoLaco = OpcoesDoLaco(modo="autonomo", orcamento_usd=0.0)


def _segundo_repositorio_no_mesmo_livro(primeira: Bancada, tmp_path: Path) -> Bancada:
    """Outro repositorio de brinquedo, com a mesma spec, sobre o livro-razao da primeira."""
    segunda = montar_bancada(tmp_path / "segunda", roteiro_completo())
    return dataclasses.replace(segunda, kernel=primeira.kernel, telemetria=primeira.telemetria)


def _projetos(bancada: Bancada) -> list[str]:
    """Os ids dos Projetos do livro-razao."""
    return [no.id for no in bancada.kernel.obter_view().listar_nos_por_tipo(TipoNo.PROJETO)]


def _projeto_do_goal(bancada: Bancada, id_goal: str) -> str:
    """O Projeto que contem o Goal."""
    arestas = bancada.kernel.obter_view().obter_arestas_entrada(id_goal, TipoAresta.CONTEM)
    return next(aresta.origem_id for aresta in arestas)


def test_o_goal_novo_mora_no_projeto_declarado_e_o_ambiente_fica_intacto_nominal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """T5k.1: outro repositorio, mesmo livro: com o id declarado nao nasce Projeto novo, e `os.environ` nao muda."""
    monkeypatch.delenv(VARIAVEL_DO_PROJETO, raising=False)
    primeira = montar_bancada(tmp_path / "primeira", roteiro_completo())
    parada = primeira.orquestrador().iniciar_da_spec(primeira.spec, primeira.repositorio, SEM_ORCAMENTO)
    assert parada.motivo == MotivoDaParada.ORCAMENTO, parada.mensagem
    (projeto,) = _projetos(primeira)
    segunda = _segundo_repositorio_no_mesmo_livro(primeira, tmp_path)

    parada = segunda.orquestrador().iniciar_da_spec(
        segunda.spec, segunda.repositorio, dataclasses.replace(SEM_ORCAMENTO, projeto=projeto)
    )

    assert parada.motivo == MotivoDaParada.ORCAMENTO, parada.mensagem
    assert parada.id_goal == "goal-soma-2" and _projetos(segunda) == [projeto]
    assert _projeto_do_goal(segunda, parada.id_goal) == projeto
    assert VARIAVEL_DO_PROJETO not in os.environ


def test_sem_o_id_o_repositorio_novo_ganha_um_projeto_novo_como_hoje_nominal(tmp_path: Path) -> None:
    """T5k.6: sem o argumento, o Projeto sai do caminho do repositorio, como antes."""
    primeira = montar_bancada(tmp_path / "primeira", roteiro_completo())
    primeira.orquestrador().iniciar_da_spec(primeira.spec, primeira.repositorio, SEM_ORCAMENTO)
    segunda = _segundo_repositorio_no_mesmo_livro(primeira, tmp_path)

    segunda.orquestrador().iniciar_da_spec(segunda.spec, segunda.repositorio, SEM_ORCAMENTO)

    assert len(_projetos(segunda)) == 2


def test_o_projeto_que_nao_existe_recusa_com_o_id_edge_case(tmp_path: Path) -> None:
    """O id declarado tem de ser de um Projeto do grafo; a parada diz qual."""
    bancada = montar_bancada(tmp_path, roteiro_completo())

    parada = bancada.orquestrador().iniciar_da_spec(
        bancada.spec, bancada.repositorio, dataclasses.replace(SEM_ORCAMENTO, projeto="proj-que-nao-existe")
    )

    assert parada.motivo == MotivoDaParada.FALHA and "proj-que-nao-existe" in parada.mensagem
