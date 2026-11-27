"""Testes unitários para o InvariantGate (Portão 3)."""

from graphow.core.models import ArestaGrafo, GrafoEstado, NoGrafo
from graphow.core.types import (
    PapelAutor,
    StatusQuestion,
    StatusTask,
    TipoAresta,
    TipoNo,
)
from graphow.kernel.invariant_gate import InvariantGate
from graphow.kernel.patch_models import (
    DadosPropostaPatch,
    ItemPatch,
    OperacaoPatch,
    PropostaPatch,
)


def test_invariant_gate_aprovacao_nominal() -> None:
    """Testa aprovação de patch que não viola regras relacionais."""
    gate = InvariantGate()
    estado = GrafoEstado(nos={"sess-1": NoGrafo("sess-1", TipoNo.SESSAO, "Sessao 1")})
    dados = DadosPropostaPatch(
        autor="david",
        papel=PapelAutor.HUMANO,
        operacoes=[
            ItemPatch(op=OperacaoPatch.ADD, path="/nos/t1", value={"id": "t1", "tipo": TipoNo.TASK.value}),
            ItemPatch(op=OperacaoPatch.ADD, path="/arestas/e-prod-t1", value={
                "id": "e-prod-t1", "origem_id": "sess-1", "destino_id": "t1", "tipo": TipoAresta.PRODUZ.value
            }),
        ],
    )
    res = gate.validar(PropostaPatch.criar(dados), estado)
    assert res.aprovado is True


def test_invariant_gate_detecta_ciclo_dependencia_edge_case() -> None:
    """Caso de borda: rejeita aresta que cria ciclo A -> B -> C -> A em depende_de."""
    gate = InvariantGate()
    estado = GrafoEstado(
        nos={
            "t1": NoGrafo("t1", TipoNo.TASK, "T1"),
            "t2": NoGrafo("t2", TipoNo.TASK, "T2"),
            "t3": NoGrafo("t3", TipoNo.TASK, "T3"),
        },
        arestas={
            "e1": ArestaGrafo("e1", "t1", "t2", TipoAresta.DEPENDE_DE),
            "e2": ArestaGrafo("e2", "t2", "t3", TipoAresta.DEPENDE_DE),
        },
    )
    dados = DadosPropostaPatch(
        autor="david",
        papel=PapelAutor.HUMANO,
        operacoes=[
            ItemPatch(op=OperacaoPatch.ADD, path="/arestas/e_ciclo", value={
                "id": "e_ciclo", "origem_id": "t3", "destino_id": "t1", "tipo": TipoAresta.DEPENDE_DE.value
            }),
        ],
    )
    res = gate.validar(PropostaPatch.criar(dados), estado)
    assert res.aprovado is False
    assert "ciclo proibido" in str(res.mensagem_erro)


def test_invariant_gate_bloqueia_conclusao_com_question_aberta_edge_case() -> None:
    """Caso de borda: rejeita conclusão de Task que tem Question aberta bloqueante."""
    gate = InvariantGate()
    estado = GrafoEstado(
        nos={
            "t1": NoGrafo("t1", TipoNo.TASK, "T1"),
            "q1": NoGrafo("q1", TipoNo.QUESTION, "Dúvida", propriedades={"status": StatusQuestion.ABERTA.value}),
        },
        arestas={
            "e_bloq": ArestaGrafo("e_bloq", "q1", "t1", TipoAresta.BLOQUEIA),
        },
    )
    dados = DadosPropostaPatch(
        autor="graphow-orquestrar",
        papel=PapelAutor.ORQUESTRADOR,
        operacoes=[
            ItemPatch(op=OperacaoPatch.REPLACE, path="/nos/t1/propriedades/status", value=StatusTask.CONCLUIDO.value),
        ],
    )
    res = gate.validar(PropostaPatch.criar(dados), estado)
    assert res.aprovado is False
    assert "Question aberta bloqueante" in str(res.mensagem_erro)


def test_task_sob_goal_com_planos_sem_vinculo_e_aceita_nominal() -> None:
    """T4e3.2: Task criada sob Goal com `planos` gravados, sem vinculo de escopo, e aceita."""
    estado = GrafoEstado(
        nos={
            "sess-1": NoGrafo("sess-1", TipoNo.SESSAO, "Sessao 1"),
            "goal-1": NoGrafo(
                "goal-1",
                TipoNo.GOAL,
                "Goal 1",
                propriedades={"planos": [{"versao": 1, "seq": 1, "aprovado_por": "david", "papel": "humano"}]},
            ),
        },
        versao_log=5,
    )
    dados = DadosPropostaPatch(
        autor="david",
        papel=PapelAutor.HUMANO,
        operacoes=[
            ItemPatch(op=OperacaoPatch.ADD, path="/nos/t-nova", value={"id": "t-nova", "tipo": TipoNo.TASK.value}),
            ItemPatch(
                op=OperacaoPatch.ADD,
                path="/arestas/p-t-nova",
                value={"id": "p-t-nova", "origem_id": "sess-1", "destino_id": "t-nova", "tipo": TipoAresta.PRODUZ.value},
            ),
            ItemPatch(
                op=OperacaoPatch.ADD,
                path="/arestas/d-t-nova",
                value={"id": "d-t-nova", "origem_id": "goal-1", "destino_id": "t-nova", "tipo": TipoAresta.DECOMPOE.value},
            ),
        ],
    )

    res = InvariantGate().validar(PropostaPatch.criar(dados), estado)

    assert res.aprovado is True, f"{res.modo.value if res.modo else None}: {res.mensagem_erro}"
