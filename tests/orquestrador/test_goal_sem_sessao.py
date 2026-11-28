"""T4f4: o laço grava o Goal sem Sessao, sem Setor e sem Note, só por `contem`."""

from pathlib import Path

from graphow.core.models import NoGrafo
from graphow.core.types import TipoAresta, TipoNo
from graphow.orquestrador import modelo_do_goal as m
from graphow.orquestrador.contexto_do_laco import OpcoesDoLaco
from graphow.orquestrador.leitura_do_goal import ler_estado
from graphow.orquestrador.status import formatar_status
from graphow.projection.graph_view import GrafoView

from tests.orquestrador.apoio_laco import SOMA_CERTA, VERIFICAR, executor_pronto, montar_bancada, roteiro_completo

AUTONOMO: OpcoesDoLaco = OpcoesDoLaco(modo="autonomo")
DESLIGA: str = '{"disableAllHooks": true}'
TIPOS_DO_LIVRO: tuple[TipoNo, ...] = (
    TipoNo.CRITERIO, TipoNo.DECISION, TipoNo.TASK, TipoNo.ARTIFACT, TipoNo.EVIDENCE, TipoNo.ACHADO, TipoNo.QUESTION,
)


def _pais_por_contem(view: GrafoView, id_no: str) -> list[str]:
    """Quem contém o nó."""
    return [aresta.origem_id for aresta in view.obter_arestas_entrada(id_no, TipoAresta.CONTEM)]


def _do_livro(view: GrafoView) -> list[NoGrafo]:
    """Os nós de cada tipo que o laço grava sob o Goal."""
    return [no for tipo in TIPOS_DO_LIVRO for no in view.listar_nos_por_tipo(tipo)]


def _evidencias(view: GrafoView, acao: str) -> list[NoGrafo]:
    """As Evidence com a `acao`, na ordem do log."""
    achadas = [no for no in view.listar_nos_por_tipo(TipoNo.EVIDENCE) if no.obter_propriedade("acao") == acao]
    return sorted(achadas, key=lambda no: no.ordem.seq_criacao)


def test_goal_de_ponta_a_ponta_nao_cria_sessao_setor_nem_note_nominal(tmp_path: Path) -> None:
    """T4f4.1: do plano ao fechamento, nenhum `Sessao`, `Setor` ou `Note`, nenhuma `produz`; o Projeto contém o Goal, que contém o resto."""
    bancada = montar_bancada(tmp_path, roteiro_completo())

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    view = bancada.kernel.obter_view()
    for tipo in (TipoNo.SESSAO, TipoNo.SETOR, TipoNo.NOTE):
        assert view.listar_nos_por_tipo(tipo) == [], tipo
    assert [aresta.id for aresta in view.estado.arestas.values() if aresta.tipo == TipoAresta.PRODUZ] == []
    (projeto,) = view.listar_nos_por_tipo(TipoNo.PROJETO)
    assert _pais_por_contem(view, "goal-soma") == [projeto.id]
    livro = _do_livro(view)
    assert {no.tipo for no in livro} >= {TipoNo.CRITERIO, TipoNo.DECISION, TipoNo.TASK, TipoNo.ARTIFACT, TipoNo.EVIDENCE}
    assert [no.id for no in livro if _pais_por_contem(view, no.id) != ["goal-soma"]] == []
    for tarefa in view.listar_nos_por_tipo(TipoNo.TASK):
        assert "goal-soma" in [aresta.origem_id for aresta in view.obter_arestas_entrada(tarefa.id, TipoAresta.DECOMPOE)]


def _roteiro_com_a_primeira_fatia_que_mexe_na_trava() -> dict[str, list[dict[str, object]]]:
    """O executor da primeira tentativa cria o settings que desliga o hook; o da segunda acerta."""
    roteiro = roteiro_completo()
    criou = executor_pronto({"soma.py": SOMA_CERTA, "verificar.py": VERIFICAR, ".claude/settings.json": DESLIGA})
    certa = executor_pronto({"soma.py": SOMA_CERTA, "verificar.py": VERIFICAR})
    roteiro["executor"] = [criou, certa, *roteiro["executor"][1:]]
    return roteiro


def test_tentativa_que_falhou_fica_na_lista_da_task_e_no_status_nominal(tmp_path: Path) -> None:
    """T4f4.2: a tentativa que falha vira entrada da Task (número, erro, patch), aparece no `--status`, e não nasce Note."""
    bancada = montar_bancada(tmp_path, _roteiro_com_a_primeira_fatia_que_mexe_na_trava())

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    view = bancada.kernel.obter_view()
    assert view.obter_no("nota-task-soma-f1-t1") is None and view.listar_nos_por_tipo(TipoNo.NOTE) == []
    tarefa = view.obter_no("task-soma-f1")
    assert tarefa is not None
    (falha,) = tarefa.obter_propriedade(m.CAMPO_TENTATIVAS_QUE_FALHARAM)
    assert falha["tentativa"] == 1 and ".claude/settings.json" in falha["erro"] and Path(falha["patch"]).name.endswith(".patch")
    estado = ler_estado(view, "goal-soma")
    assert estado is not None
    linhas = "\n".join(formatar_status(estado, [], view))
    assert "falhou na tentativa 1" in linhas and ".claude/settings.json" in linhas


def test_trava_mexida_vira_evidence_do_goal_e_da_fatia_com_o_commit_do_clone_nominal(tmp_path: Path) -> None:
    """T4f4.2: a sessão que mexeu na trava deixa Evidence `trava_mexida` que deriva do Goal e da fatia, com `acao` e `commit`."""
    bancada = montar_bancada(tmp_path, _roteiro_com_a_primeira_fatia_que_mexe_na_trava())

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    view = bancada.kernel.obter_view()
    (evidencia,) = _evidencias(view, m.ACAO_DA_TRAVA_MEXIDA)
    assert evidencia.obter_propriedade("papel") == "executor" and ".claude/settings.json" in str(evidencia.obter_propriedade("motivo"))
    assert len(str(evidencia.obter_propriedade("commit"))) == 40
    derivadas = {aresta.destino_id for aresta in view.obter_arestas_saida(evidencia.id, TipoAresta.DERIVA_DE)}
    assert derivadas == {"goal-soma", "task-soma-f1"}
    assert _pais_por_contem(view, evidencia.id) == ["goal-soma"]


def test_a_task_sem_falha_nao_tem_a_lista_nem_linha_de_falha_no_status_edge_case(tmp_path: Path) -> None:
    """Caso de borda: o Goal sem tentativa que falha não leva a lista na Task, e o status não ganha linha nova."""
    bancada = montar_bancada(tmp_path, roteiro_completo())

    assert bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO).fechou

    view = bancada.kernel.obter_view()
    estado = ler_estado(view, "goal-soma")
    assert estado is not None
    assert all(not no.obter_propriedade(m.CAMPO_TENTATIVAS_QUE_FALHARAM) for no in view.listar_nos_por_tipo(TipoNo.TASK))
    assert "falhou na tentativa" not in "\n".join(formatar_status(estado, [], view))
