"""Testes do RoleGate (Portão 2): quem escreve no grafo e o que cada papel pode escrever.

Escrevem o humano, o orquestrador (com contrato próprio) e o hook, que tem o
papel `sistema` e uma escrita só: o status da Sessao que já existe. Os quatro
papéis de agente (planejador, executor, revisor e árbitro) saíram na fase 1 e
toda proposta deles é recusada.
"""

import pytest

from graphow.core.falhas import ModoFalhaMAST
from graphow.core.models import ArestaGrafo, GrafoEstado, NoGrafo
from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch, ResultadoValidacao
from graphow.kernel.role_gate import RoleGate

PAPEIS_DE_AGENTE: tuple[PapelAutor, ...] = (
    PapelAutor.PLANEJADOR,
    PapelAutor.EXECUTOR,
    PapelAutor.REVISOR,
    PapelAutor.ARBITRO,
)


def _estado() -> GrafoEstado:
    """Projeto, Goal, Sessao, Task e Constraint, ligados por `contem`."""
    nos = {
        "proj": NoGrafo("proj", TipoNo.PROJETO, "Projeto", {"nivel_autonomia": "estrito"}),
        "goal": NoGrafo("goal", TipoNo.GOAL, "Goal"),
        "sess": NoGrafo("sess", TipoNo.SESSAO, "Sessao", {"status": "ativa"}),
        "task": NoGrafo("task", TipoNo.TASK, "Task", {"status": "pendente"}),
        "regra": NoGrafo("regra", TipoNo.CONSTRAINT, "Regra"),
    }
    arestas = {
        "c-goal": ArestaGrafo("c-goal", "proj", "goal", TipoAresta.CONTEM),
        "c-sess": ArestaGrafo("c-sess", "proj", "sess", TipoAresta.CONTEM),
        "c-task": ArestaGrafo("c-task", "goal", "task", TipoAresta.CONTEM),
    }
    return GrafoEstado(nos=nos, arestas=arestas)


def _no(id_no: str, tipo: TipoNo, **propriedades: object) -> ItemPatch:
    """A criação de um nó de rótulo igual ao id."""
    valor = {"id": id_no, "tipo": tipo.value, "rotulo": id_no, "propriedades": dict(propriedades)}
    return ItemPatch(op=OperacaoPatch.ADD, path=f"/nos/{id_no}", value=valor)


def _aresta(origem: str, destino: str, tipo: TipoAresta) -> ItemPatch:
    """A criação de uma aresta."""
    id_aresta = f"{tipo.value}-{origem}-{destino}"
    valor = {"id": id_aresta, "origem_id": origem, "destino_id": destino, "tipo": tipo.value}
    return ItemPatch(op=OperacaoPatch.ADD, path=f"/arestas/{id_aresta}", value=valor)


def _propriedade(id_no: str, chave: str, valor: object) -> ItemPatch:
    """A troca de uma propriedade de um nó que existe."""
    return ItemPatch(op=OperacaoPatch.REPLACE, path=f"/nos/{id_no}/propriedades/{chave}", value=valor)


def _validar(papel: PapelAutor, *operacoes: ItemPatch, estado: GrafoEstado | None = None) -> ResultadoValidacao:
    """Passa o lote pelo RoleGate sob o papel dado."""
    dados = DadosPropostaPatch(autor="autor-de-teste", papel=papel, operacoes=tuple(operacoes))
    return RoleGate().validar(PropostaPatch.criar(dados), estado or _estado())


LOTES_DE_AGENTE: tuple[tuple[ItemPatch, ...], ...] = (
    (_no("t-nova", TipoNo.TASK), _aresta("goal", "t-nova", TipoAresta.CONTEM)),
    (_no("ev-1", TipoNo.EVIDENCE), _aresta("sess", "ev-1", TipoAresta.PRODUZ)),
    (_no("ap-1", TipoNo.APRENDIZADO), _aresta("sess", "ap-1", TipoAresta.PRODUZ)),
    (_propriedade("task", "status", "concluido"),),
    (ItemPatch(op=OperacaoPatch.REPLACE, path="/nos/regra/rotulo", value="Regra burlada"),),
    (_propriedade("proj", "nivel_autonomia", "ilimitado"),),
    (ItemPatch(op=OperacaoPatch.REMOVE, path="/nos/task"),),
    (_aresta("goal", "task", TipoAresta.DECOMPOE),),
)


@pytest.mark.parametrize("papel", PAPEIS_DE_AGENTE)
@pytest.mark.parametrize("lote", LOTES_DE_AGENTE)
def test_nenhum_papel_de_agente_escreve_nada_edge_case(papel: PapelAutor, lote: tuple[ItemPatch, ...]) -> None:
    """T4i1.1: planejador, executor, revisor e árbitro são recusados, e a mensagem diz que o papel não escreve mais."""
    resultado = _validar(papel, *lote)

    assert resultado.aprovado is False
    assert resultado.modo == ModoFalhaMAST.VIOLACAO_PERMISSAO_PAPEL
    assert papel.value in str(resultado.mensagem_erro)
    assert "nao escreve" in str(resultado.mensagem_erro)


def test_humano_escreve_o_que_quiser_nominal() -> None:
    """O humano é o dono do grafo: o RoleGate o deixa passar, nó e propriedade reservada inclusive."""
    resultado = _validar(
        PapelAutor.HUMANO, _no("goal-2", TipoNo.GOAL), _propriedade("proj", "nivel_autonomia", "ilimitado")
    )

    assert resultado.aprovado is True


def test_orquestrador_segue_o_contrato_proprio_edge_case() -> None:
    """O lote do orquestrador sem o Goal que conduz cai no contrato dele, não na recusa dos agentes."""
    resultado = _validar(PapelAutor.ORQUESTRADOR, _propriedade("task", "status", "concluido"))

    assert resultado.aprovado is False
    assert "goal_conduzido" in str(resultado.mensagem_erro)


def test_sistema_troca_o_status_da_sessao_que_existe_nominal() -> None:
    """T4i1.8: a escrita do hook é o status de uma Sessao que já existe, com o resumo quando há um."""
    resultado = _validar(
        PapelAutor.SISTEMA, _propriedade("sess", "status", "concluida"), _propriedade("sess", "resumo", "feito")
    )

    assert resultado.aprovado is True


@pytest.mark.parametrize("tipo", [TipoNo.SESSAO, TipoNo.PROJETO, TipoNo.TASK])
def test_sistema_nao_cria_sessao_projeto_nem_trabalho_edge_case(tipo: TipoNo) -> None:
    """T4i1.8: o hook não cria Sessao nem Projeto, e nenhum nó de trabalho; a mensagem diz o que ele escreve."""
    resultado = _validar(PapelAutor.SISTEMA, _no("novo", tipo))

    assert resultado.aprovado is False
    assert resultado.modo == ModoFalhaMAST.VIOLACAO_PERMISSAO_PAPEL
    assert "'sistema'" in str(resultado.mensagem_erro)


@pytest.mark.parametrize("tipo", [TipoNo.SETOR, TipoNo.RUN])
def test_sistema_nao_cria_setor_nem_telemetria_edge_case(tipo: TipoNo) -> None:
    """T4i1.8: o Setor e o Run que o hook antigo criava seguem lidos no replay, mas já não se criam."""
    resultado = _validar(PapelAutor.SISTEMA, _no("novo", tipo))

    assert resultado.aprovado is False
    assert resultado.modo == ModoFalhaMAST.VIOLACAO_PERMISSAO_PAPEL


@pytest.mark.parametrize(
    "operacao",
    [
        _propriedade("task", "status", "concluido"),
        _propriedade("proj", "status", "ativa"),
        _propriedade("sess", "rotulo", "outro"),
        _propriedade("sess", "alcance", "global"),
        _propriedade("fantasma", "status", "concluida"),
        ItemPatch(op=OperacaoPatch.REMOVE, path="/nos/sess/propriedades/status"),
        ItemPatch(op=OperacaoPatch.REMOVE, path="/nos/sess"),
        ItemPatch(op=OperacaoPatch.REPLACE, path="/nos/sess/rotulo", value="outro"),
        _aresta("proj", "goal", TipoAresta.CONTEM),
        ItemPatch(op=OperacaoPatch.REMOVE, path="/arestas/c-sess"),
    ],
)
def test_sistema_so_escreve_o_status_da_sessao_edge_case(operacao: ItemPatch) -> None:
    """O hook não toca outro tipo de nó, outra propriedade da Sessao, nem as arestas, e a Sessao precisa existir."""
    resultado = _validar(PapelAutor.SISTEMA, operacao)

    assert resultado.aprovado is False
    assert resultado.modo == ModoFalhaMAST.VIOLACAO_PERMISSAO_PAPEL


def test_um_lote_do_sistema_com_uma_operacao_fora_cai_inteiro_edge_case() -> None:
    """Uma operação fora do que o hook escreve derruba o lote todo, não só a operação."""
    resultado = _validar(
        PapelAutor.SISTEMA, _propriedade("sess", "status", "concluida"), _propriedade("task", "status", "concluido")
    )

    assert resultado.aprovado is False
