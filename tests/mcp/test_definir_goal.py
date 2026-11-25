"""T4g1.1: `definir_goal` grava o Goal do gerente num lote só, sob o Projeto do repositório e sem Sessao."""

from pathlib import Path

import pytest

from graphow.core.repositorio import texto_da_raiz
from graphow.core.types import TipoAresta, TipoNo
from graphow.orquestrador.spec_do_goal import montar_spec_do_goal

from tests.harness.ambiente_do_hook import garantir_ambiente_do_hook
from tests.mcp.apoio_goal_do_gerente import argumentos_do_goal, servidor_do_humano
from tests.orquestrador.apoio_laco import Bancada, montar_bancada, roteiro_completo


def _pais(bancada: Bancada, id_no: str) -> list[str]:
    """Os nós que contêm o nó, pelas arestas `contem` que chegam nele."""
    return [aresta.origem_id for aresta in bancada.kernel.obter_view().obter_arestas_entrada(id_no, TipoAresta.CONTEM)]


def test_definir_goal_grava_um_lote_so_sob_o_projeto_do_repositorio_e_sem_sessao_nominal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """T4g1.1: dois critérios, uma decisão e uma restrição num repositório de brinquedo, num lote só."""
    bancada = montar_bancada(tmp_path, roteiro_completo())
    lotes: list[int] = []
    original = bancada.kernel.submeter_patch
    monkeypatch.setattr(bancada.kernel, "submeter_patch", lambda proposta: lotes.append(1) or original(proposta))

    resposta = servidor_do_humano(bancada.kernel).executar_ferramenta("definir_goal", argumentos_do_goal(str(bancada.repositorio)))

    assert resposta["sucesso"] is True, resposta
    assert len(lotes) == 1
    view = bancada.kernel.obter_view()
    id_goal = resposta["id_goal"]
    assert _pais(bancada, id_goal) == [resposta["id_projeto"]] == ["proj-brinquedo"]
    projeto = view.obter_no("proj-brinquedo")
    assert projeto is not None and projeto.obter_propriedade("repositorio") == texto_da_raiz(bancada.repositorio)
    assert view.listar_nos_por_tipo(TipoNo.SESSAO) == [] and view.listar_nos_por_tipo(TipoNo.SETOR) == []
    assert not [aresta for aresta in view.listar_todas_as_arestas() if aresta.tipo == TipoAresta.PRODUZ]
    for id_no in (*resposta["ids_criterios"], *resposta["ids_decisoes"]):
        assert _pais(bancada, id_no) == [id_goal]
    assert [view.obter_no(i).obter_propriedade("tipo") for i in resposta["ids_decisoes"]] == ["decisao", "restricao"]


def test_a_spec_do_goal_definido_traz_criterios_restricao_e_decisoes_por_extenso_nominal(tmp_path: Path) -> None:
    """T4g1.1: `montar_spec_do_goal` devolve os critérios, a restrição e as decisões inteiros, com o fora do escopo e o em aberto."""
    bancada = montar_bancada(tmp_path, roteiro_completo())
    resposta = servidor_do_humano(bancada.kernel).executar_ferramenta("definir_goal", argumentos_do_goal(str(bancada.repositorio)))

    spec = montar_spec_do_goal(bancada.kernel.obter_view(), resposta["id_goal"])

    assert "- C1 (crit-soma-1, teste): somar(2, 3) devolve 5" in spec.texto
    assert "- C2 (crit-soma-2, checagem): o README explica como usar somar" in spec.texto
    assert "## Restricoes\n- nao mexer em verificar.py" in spec.texto
    assert "- D1 (dec-soma-1): so a biblioteca padrao Motivo: o repositorio nao tem dependencias" in spec.texto
    assert "restricao" not in spec.texto.split("## Decisoes")[1] and "nao mexer em verificar.py" not in spec.texto.split("## Decisoes")[1]
    assert "## Fora do escopo\n- somar decimais: ninguem pediu" in spec.texto
    assert "## Em aberto\nnegativos entram?" in spec.texto
    assert spec.fixados.criterios == ("C1", "C2") and spec.fixados.decisoes == ("D1",)


def test_o_projeto_do_hook_sem_repositorio_o_ganha_no_mesmo_lote_do_goal_edge_case(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """O ambiente do hook que ainda não diz o repositório é o Projeto da pasta: o lote do Goal grava a raiz nele, sem criar outro Projeto."""
    bancada = montar_bancada(tmp_path, roteiro_completo())
    garantir_ambiente_do_hook(bancada.kernel, bancada.repositorio)
    antes = bancada.kernel.obter_view().obter_no("proj-brinquedo")
    assert antes is not None and antes.obter_propriedade("repositorio") is None
    lotes: list[int] = []
    original = bancada.kernel.submeter_patch
    monkeypatch.setattr(bancada.kernel, "submeter_patch", lambda proposta: lotes.append(1) or original(proposta))

    resposta = servidor_do_humano(bancada.kernel).executar_ferramenta("definir_goal", argumentos_do_goal(str(bancada.repositorio)))

    assert resposta["sucesso"] is True and resposta["id_projeto"] == "proj-brinquedo" and len(lotes) == 1
    view = bancada.kernel.obter_view()
    depois = view.obter_no("proj-brinquedo")
    assert depois is not None and depois.obter_propriedade("repositorio") == texto_da_raiz(bancada.repositorio)
    assert [no.id for no in view.listar_nos_por_tipo(TipoNo.PROJETO)] == ["proj-brinquedo"]
    assert _pais(bancada, resposta["id_goal"]) == ["proj-brinquedo"]
