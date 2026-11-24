"""T4f4.3: o Goal do gerente, na forma nova e na antiga, é adotado sem Sessao e chega ao portão do plano."""

from pathlib import Path

from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.kernel.composicao import abrir_kernel_sqlite
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.kernel.write_kernel import WriteKernel
from graphow.orquestrador.contexto_do_laco import MotivoDaParada, OpcoesDoLaco
from graphow.orquestrador.leitura_do_goal import ler_estado
from graphow.projection.graph_view import GrafoView
from graphow.storage.sqlite_store import SQLiteEventStore

from tests.compat.test_goals_conduzidos import _evento_de, _ler_registros
from tests.orquestrador.apoio_laco import Bancada, montar_bancada, roteiro_completo

PRIMEIRO_SEQ_DO_GERENTE: int = 171
ULTIMO_SEQ_DO_GERENTE: int = 186


def _no(id_no: str, tipo: TipoNo, rotulo: str, **propriedades: object) -> ItemPatch:
    """A criação de um nó, como o gerente a faz."""
    return ItemPatch(OperacaoPatch.ADD, f"/nos/{id_no}", {"id": id_no, "tipo": tipo.value, "rotulo": rotulo, "propriedades": propriedades})


def _aresta(origem: str, destino: str, tipo: TipoAresta) -> ItemPatch:
    """A criação de uma aresta, com id derivado das pontas."""
    valor = {"id": f"{tipo.value}--{origem}--{destino}", "origem_id": origem, "destino_id": destino, "tipo": tipo.value}
    return ItemPatch(OperacaoPatch.ADD, f"/arestas/{valor['id']}", valor)


def _goal_do_gerente_na_forma_nova(kernel: WriteKernel) -> None:
    """O Goal do gerente sob o Projeto, o critério e a decisão sob o Goal (só `contem`, mais `escopa` e `orienta`)."""
    operacoes = (
        _no("proj-calc", TipoNo.PROJETO, "Calculadora"),
        _no("goal-calc", TipoNo.GOAL, "Somar", descricao="O time quer somar dois inteiros."), _aresta("proj-calc", "goal-calc", TipoAresta.CONTEM),
        _no("crit-calc-1", TipoNo.CRITERIO, "C1: somar(2, 3) devolve 5", codigo="C1", texto="somar(2, 3) devolve 5", verificacao="teste"),
        _aresta("goal-calc", "crit-calc-1", TipoAresta.CONTEM), _aresta("crit-calc-1", "goal-calc", TipoAresta.ESCOPA),
        _no("dec-calc-1", TipoNo.DECISION, "so a biblioteca padrao", motivo="o repositorio nao tem dependencias"),
        _aresta("goal-calc", "dec-calc-1", TipoAresta.CONTEM), _aresta("dec-calc-1", "goal-calc", TipoAresta.ORIENTA),
    )
    proposta = PropostaPatch.criar(DadosPropostaPatch(autor="david", papel=PapelAutor.HUMANO, operacoes=operacoes, justificativa="gerente"))
    recibo = kernel.submeter_patch(proposta)
    assert recibo.sucesso, recibo.mensagem


def _kernel_com_o_gerente_dos_eventos_da_t4c(tmp_path: Path) -> tuple[SQLiteEventStore, WriteKernel]:
    """Um banco só com o que o gerente gravou no `goal-calc` dos eventos da T4c (forma antiga: Sessao, Setor, `produz`, Constraint)."""
    eventos = [_evento_de(r) for r in _ler_registros() if PRIMEIRO_SEQ_DO_GERENTE <= int(r["seq"]) <= ULTIMO_SEQ_DO_GERENTE]
    banco = tmp_path / "gerente" / "graphow.db"
    banco.parent.mkdir(parents=True)
    with SQLiteEventStore(banco) as store:
        store.append_eventos(eventos)
    return abrir_kernel_sqlite(banco)


def _sem_sessao_do_orquestrador(view: GrafoView) -> bool:
    """O laço não criou Sessao nem Setor nem Note para o Goal."""
    return not view.contem_no("orq-sessao-goal-calc") and view.listar_nos_por_tipo(TipoNo.NOTE) == []


def _ate_o_portao(bancada: Bancada, kernel: WriteKernel) -> MotivoDaParada:
    """Adota `goal-calc` no modo supervisionado e devolve onde o laço parou."""
    parada = bancada.orquestrador(kernel=kernel).rodar("goal-calc", OpcoesDoLaco(), bancada.repositorio)
    return parada.motivo


def test_goal_do_gerente_na_forma_nova_e_adotado_e_chega_ao_portao_nominal(tmp_path: Path) -> None:
    """T4f4.3: o Goal sob o Projeto, sem Sessao, é adotado (spec e configuração) e o plano para no portão do humano."""
    bancada = montar_bancada(tmp_path, roteiro_completo())
    _goal_do_gerente_na_forma_nova(bancada.kernel)

    assert _ate_o_portao(bancada, bancada.kernel) == MotivoDaParada.AGUARDANDO_APROVACAO

    view = bancada.kernel.obter_view()
    estado = ler_estado(view, "goal-calc")
    assert estado is not None and estado.configuracao is not None and estado.plano is not None
    assert [c["no"] for c in estado.plano["criterios"]][0] == "crit-calc-1"
    assert _sem_sessao_do_orquestrador(view)
    assert view.obter_no("task-calc-f1") is not None
    assert [a.origem_id for a in view.obter_arestas_entrada("task-calc-f1", TipoAresta.CONTEM)] == ["goal-calc"]


def test_goal_do_gerente_dos_eventos_da_t4c_na_forma_antiga_e_adotado_e_chega_ao_portao_nominal(tmp_path: Path) -> None:
    """T4f4.3: o Goal do gerente de antes da ontologia 2.0 (Sessao do humano, `produz`, Constraint) também é adotado, sem Sessao do orquestrador."""
    bancada = montar_bancada(tmp_path, roteiro_completo())
    store, kernel = _kernel_com_o_gerente_dos_eventos_da_t4c(tmp_path)
    try:
        assert _ate_o_portao(bancada, kernel) == MotivoDaParada.AGUARDANDO_APROVACAO
        view = kernel.obter_view()
        estado = ler_estado(view, "goal-calc")
        assert estado is not None and estado.configuracao is not None and estado.plano is not None
        assert _sem_sessao_do_orquestrador(view)
        assert view.contem_no("sess-calc") and view.contem_no("const-calc-fronteira")
    finally:
        store.fechar()
