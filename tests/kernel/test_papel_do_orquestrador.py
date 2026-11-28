"""O papel `orquestrador` pode o que o laço precisa no Goal que conduz, e nada fora dele nem nas reservas do humano."""

from collections.abc import Sequence
from typing import Any

import pytest

from graphow.api.cli_parser import construir_parser
from graphow.core.exceptions import ErroPermissaoPapel
from graphow.core.falhas import ModoFalhaMAST
from graphow.core.models import GrafoEstado
from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.kernel.papel_do_orquestrador import validar_escrita_do_orquestrador
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.kernel.write_kernel import ResultadoSubmissao, WriteKernel
from graphow.mcp.identidade_sessao import IdentidadeSessaoMCP

ORQUESTRADOR: PapelAutor = PapelAutor.ORQUESTRADOR
CONDUCAO: dict[str, Any] = {"orquestracao": {"modo": "autonomo"}}


def _submeter(
    kernel: WriteKernel, operacoes: Sequence[ItemPatch], papel: PapelAutor = ORQUESTRADOR, *, goal: str = "goal"
) -> ResultadoSubmissao:
    """Um lote sob o papel dado; o do orquestrador diz o Goal que conduz."""
    autor = "humano-teste" if papel == PapelAutor.HUMANO else "graphow-orquestrar"
    conduzido = goal if papel == ORQUESTRADOR else None
    dados = DadosPropostaPatch(autor=autor, papel=papel, operacoes=tuple(operacoes), justificativa="teste", goal_conduzido=conduzido)
    return kernel.submeter_patch(PropostaPatch.criar(dados))


def _no(id_no: str, tipo: TipoNo, propriedades: dict[str, Any] | None = None) -> ItemPatch:
    """Cria um nó com as propriedades dadas."""
    valor = {"id": id_no, "tipo": tipo.value, "rotulo": id_no, "propriedades": propriedades or {}}
    return ItemPatch(OperacaoPatch.ADD, f"/nos/{id_no}", valor)


def _aresta(origem: str, destino: str, tipo: TipoAresta) -> ItemPatch:
    """Cria a aresta tipada entre os dois nós."""
    id_aresta = f"{tipo.value}-{origem}-{destino}"
    valor = {"id": id_aresta, "origem_id": origem, "destino_id": destino, "tipo": tipo.value}
    return ItemPatch(OperacaoPatch.ADD, f"/arestas/{id_aresta}", valor)


def _propriedade(id_no: str, chave: str, valor: object) -> ItemPatch:
    """Escreve uma propriedade de nó existente."""
    return ItemPatch(OperacaoPatch.REPLACE, f"/nos/{id_no}/propriedades/{chave}", valor)


def _produzido(id_no: str, tipo: TipoNo, propriedades: dict[str, Any] | None = None, *, goal: str = "goal") -> list[ItemPatch]:
    """O nó de trabalho pendurado no Goal por `contem`."""
    return [_no(id_no, tipo, propriedades), _aresta(goal, id_no, TipoAresta.CONTEM)]


def _prova_do_fechamento(id_goal: str = "goal") -> list[ItemPatch]:
    """A ponta da branch, um critério e a verificação final limpa nela, com ele atendido: o que o kernel exige para fechar."""
    id_ver, id_criterio = f"ver-{id_goal}", f"criterio-{id_goal}"
    propriedades = {"acao": "verificacao_do_goal", "numero": 1, "final": True, "veredito": "aprovado", "commit_do_codigo": "abc123",
                    "commit": "abc123" + "0" * 34,
                    "pareceres": [{"id": "C1", "no": id_criterio, "veredito": "atende", "prova": "aceite verde"}]}
    return [_propriedade(id_goal, "ponta_do_ramo", {"commit": "abc123", "commit_do_codigo": "abc123"}),
            *_produzido(id_criterio, TipoNo.CRITERIO, {"codigo": "C1", "texto": "c", "verificacao": "teste"}, goal=id_goal),
            _aresta(id_criterio, id_goal, TipoAresta.ESCOPA),
            *_produzido(id_ver, TipoNo.EVIDENCE, propriedades, goal=id_goal), _aresta(id_ver, id_goal, TipoAresta.DERIVA_DE)]


def _kernel_com_goal_e_fatias() -> WriteKernel:
    """Projeto, o Goal conduzido sob ele com critério e decisão, e duas fatias."""
    kernel = montar_kernel_em_memoria()
    recibo = _submeter(
        kernel,
        [
            _no("proj", TipoNo.PROJETO),
            _no("goal", TipoNo.GOAL, {"status": "pendente", **CONDUCAO}), _aresta("proj", "goal", TipoAresta.CONTEM),
            *_produzido("dec-1", TipoNo.DECISION, {"motivo": "pedido do humano"}), _aresta("dec-1", "goal", TipoAresta.ORIENTA),
            *_produzido("f1", TipoNo.TASK, {"status": "pendente"}), _aresta("goal", "f1", TipoAresta.DECOMPOE),
            *_produzido("f2", TipoNo.TASK, {"status": "pendente"}), _aresta("goal", "f2", TipoAresta.DECOMPOE),
            _aresta("f2", "f1", TipoAresta.DEPENDE_DE),
        ],
    )
    assert recibo.sucesso, recibo.mensagem
    return kernel


def _concluir_fatia(kernel: WriteKernel, id_task: str) -> ResultadoSubmissao:
    """Grava o commit da fatia como Artifact e conclui a Task, sem posse nem revisor."""
    return _submeter(
        kernel,
        [
            _propriedade(id_task, "status", "em_andamento"),
            *_produzido(f"art-{id_task}", TipoNo.ARTIFACT, {"commit": "abc1230000000000000000000000000000000000"}),
            _aresta(f"art-{id_task}", id_task, TipoAresta.DERIVA_DE),
            _propriedade(id_task, "status", "concluido"),
        ],
    )


def test_orquestrador_grava_o_goal_conclui_fatias_e_fecha_sem_posse_nem_revisor_nominal() -> None:
    """O laço inteiro no kernel: plano, fatias concluídas, verificação ligada ao Goal e o Goal fechado."""
    kernel = _kernel_com_goal_e_fatias()

    assert _concluir_fatia(kernel, "f1").sucesso
    assert _concluir_fatia(kernel, "f2").sucesso
    verificacao = _submeter(kernel, _prova_do_fechamento())
    fechamento = _submeter(kernel, [_propriedade("goal", "status", "concluido")])

    assert verificacao.sucesso, verificacao.mensagem
    assert fechamento.sucesso, fechamento.mensagem
    view = kernel.obter_view()
    assert view.obter_no("goal").obter_propriedade("status") == "concluido"
    assert view.obter_no("f2").proveniencia.papel == "orquestrador"


def test_duvida_aberta_pausa_a_fatia_ate_o_humano_responder_nominal() -> None:
    """A Question que o orquestrador abre trava a Task também para ele; a resposta é do humano."""
    kernel = _kernel_com_goal_e_fatias()
    abertura = _submeter(kernel, [*_produzido("q-1", TipoNo.QUESTION, {"status": "aberta"}), _aresta("q-1", "f1", TipoAresta.BLOQUEIA)])

    travada = _concluir_fatia(kernel, "f1")
    resposta = _submeter(kernel, [_propriedade("q-1", "status", "respondida")], PapelAutor.HUMANO)

    assert abertura.sucesso, abertura.mensagem
    assert not travada.sucesso
    assert travada.modo_de_falha == ModoFalhaMAST.FECHAMENTO_COM_BLOQUEIO_PENDENTE.value
    assert resposta.sucesso
    assert _concluir_fatia(kernel, "f1").sucesso


@pytest.mark.parametrize(
    "operacoes",
    [
        _produzido("q-fechada", TipoNo.QUESTION, {"status": "respondida"}),
        [_propriedade("proj", "governanca", {"preset": "arbitragem_maxima"})],
        [_propriedade("proj", "nivel_autonomia", "ilimitado")],
        [_propriedade("goal", "aprovacao_do_plano", {"papel": "humano", "por": "orquestrador"})],
        [ItemPatch(OperacaoPatch.REMOVE, "/nos/f2")],
        [ItemPatch(OperacaoPatch.REMOVE, "/arestas/depende_de-f2-f1")],
    ],
)
def test_reservas_do_humano_ficam_fora_do_contrato_edge_case(operacoes: list[ItemPatch]) -> None:
    """Caso de borda: governança, memória, aprovação do plano e remoção são do humano."""
    kernel = _kernel_com_goal_e_fatias()

    recibo = _submeter(kernel, operacoes)

    assert not recibo.sucesso
    assert recibo.modo_de_falha == ModoFalhaMAST.VIOLACAO_PERMISSAO_PAPEL.value
    assert "orquestrador" in recibo.mensagem


def test_orquestrador_nao_cria_aprendizado_solto_edge_case() -> None:
    """Caso de borda: o Aprendizado do laço pende do Goal que ele conduz (T5b); solto, fora do Goal, o contrato o recusa."""
    kernel = _kernel_com_goal_e_fatias()
    proposta = PropostaPatch.criar(DadosPropostaPatch(autor="graphow-orquestrar", papel=ORQUESTRADOR, operacoes=(_no("apr", TipoNo.APRENDIZADO),),
                                                      goal_conduzido="goal"))

    resultado = validar_escrita_do_orquestrador(proposta, kernel.obter_estado())

    assert not resultado.aprovado
    assert resultado.modo == ModoFalhaMAST.VIOLACAO_PERMISSAO_PAPEL
    assert "'apr' nasce fora do Goal que o lote conduz" in (resultado.mensagem_erro or "")


def _kernel_com_nos_do_humano() -> WriteKernel:
    """O Goal do gerente com uma Decision e um Criterio do humano sob ele, ainda não adotado."""
    kernel = montar_kernel_em_memoria()
    humano = [
        _no("proj", TipoNo.PROJETO),
        _no("goal", TipoNo.GOAL), _aresta("proj", "goal", TipoAresta.CONTEM),
        *_produzido("dec-h", TipoNo.DECISION, {"motivo": "do humano"}),
        *_produzido("crit-h", TipoNo.CRITERIO, {"codigo": "C9", "texto": "t", "verificacao": "teste"}),
    ]
    assert _submeter(kernel, humano, PapelAutor.HUMANO).sucesso
    return kernel


def _adocao() -> list[ItemPatch]:
    """Adotar o Goal do gerente: a spec e a configuração do laço."""
    return [_propriedade("goal", "spec", "texto"), _propriedade("goal", "orquestracao", {"modo": "autonomo"})]


@pytest.mark.parametrize(
    "operacao",
    [
        ItemPatch(OperacaoPatch.REPLACE, "/nos/dec-h/rotulo", "decisao reescrita"),
        _propriedade("dec-h", "motivo", "outro motivo"),
        _propriedade("crit-h", "texto", "outro texto"),
        _propriedade("proj", "descricao", "outro"),
        ItemPatch(OperacaoPatch.REPLACE, "/nos/goal/rotulo", "outro titulo"),
        _propriedade("goal", "status", "concluido"),
        _aresta("dec-h", "goal", TipoAresta.ORIENTA),
    ],
)
def test_orquestrador_nao_mexe_no_que_e_do_humano_edge_case(operacao: ItemPatch) -> None:
    """Caso de borda: rótulo e propriedades dos nós do humano, o Goal que ele não conduz e a aresta entre dois nós do humano."""
    kernel = _kernel_com_nos_do_humano()

    recibo = _submeter(kernel, [operacao])

    assert not recibo.sucesso
    assert recibo.modo_de_falha == ModoFalhaMAST.VIOLACAO_PERMISSAO_PAPEL.value


def test_adocao_do_goal_do_gerente_abre_o_alcance_do_orquestrador_nominal() -> None:
    """Adotar grava `spec` e `orquestracao`; depois disso o Goal é conduzido, e o laço o fecha."""
    kernel = _kernel_com_nos_do_humano()

    adocao = _submeter(kernel, _adocao())
    fatia = _submeter(kernel, [*_produzido("f1", TipoNo.TASK, {"status": "pendente"}), _aresta("goal", "f1", TipoAresta.DECOMPOE)])
    prova = _submeter(kernel, _prova_do_fechamento())
    fechamento = _submeter(kernel, [_propriedade("goal", "status", "concluido")])

    assert adocao.sucesso, adocao.mensagem
    assert fatia.sucesso, fatia.mensagem
    assert prova.sucesso, prova.mensagem
    assert fechamento.sucesso, fechamento.mensagem


def _kernel_com_dois_goals_e_o_humano() -> WriteKernel:
    """Dois Goals conduzidos no mesmo Projeto (A e B, cada um com uma fatia) e um Goal do humano com Decision e Task."""
    kernel = _kernel_com_nos_do_humano()
    assert _submeter(kernel, [
        *_produzido("h-task", TipoNo.TASK, {"status": "pendente"}), _aresta("goal", "h-task", TipoAresta.DECOMPOE),
        _no("h-goal2", TipoNo.GOAL, {"status": "pendente"}), _aresta("proj", "h-goal2", TipoAresta.CONTEM),
    ], PapelAutor.HUMANO).sucesso
    for nome in ("a", "b"):
        id_goal = f"goal-{nome}"
        recibo = _submeter(kernel, [
            _no(id_goal, TipoNo.GOAL, {"status": "pendente", **CONDUCAO}), _aresta("proj", id_goal, TipoAresta.CONTEM),
            *_produzido(f"{id_goal}-dec", TipoNo.DECISION, {"motivo": "plano"}, goal=id_goal),
            *_produzido(f"{id_goal}-q", TipoNo.QUESTION, {"status": "aberta"}, goal=id_goal),
            *_produzido(f"{id_goal}-f1", TipoNo.TASK, {"status": "pendente"}, goal=id_goal),
            _aresta(id_goal, f"{id_goal}-f1", TipoAresta.DECOMPOE),
        ], goal=id_goal)
        assert recibo.sucesso, recibo.mensagem
    return kernel


@pytest.mark.parametrize(
    ("operacoes", "goal", "trecho"),
    [
        ([_aresta("goal-a-dec", "dec-h", TipoAresta.SUBSTITUI)], "goal-a", "'substitui' consolida memoria"),
        ([_aresta("goal-a-q", "h-task", TipoAresta.BLOQUEIA)], "goal-a", "'h-task' esta fora do Goal"),
        ([_aresta("goal-a", "h-task", TipoAresta.DECOMPOE)], "goal-a", "'h-task' esta fora do Goal"),
        ([_aresta("goal-a-dec", "h-goal2", TipoAresta.ORIENTA)], "goal-a", "'h-goal2' esta fora do Goal"),
        ([_aresta("goal-a-q", "goal-b-f1", TipoAresta.BLOQUEIA)], "goal-a", "'goal-b-f1' esta fora do Goal"),
        ([_propriedade("goal-b", "status", "concluido")], "goal-a", "'goal-b' esta fora do Goal"),
        ([_propriedade("goal-b-f1", "status", "concluido")], "goal-a", "'goal-b-f1' esta fora do Goal"),
        (_produzido("intruso", TipoNo.DECISION, goal="goal-b"), "goal-a", "'intruso' nasce fora do Goal"),
        ([_no("solto", TipoNo.DECISION)], "goal-a", "'solto' nasce fora do Goal"),
        (_produzido("t-h", TipoNo.TASK, goal="goal-a") + [_aresta("h-goal2", "t-h", TipoAresta.DECOMPOE)],
         "h-goal2", "nao e conduzido pelo orquestrador"),
    ],
)
def test_lote_do_orquestrador_fica_dentro_do_goal_que_conduz_edge_case(operacoes: list[ItemPatch], goal: str, trecho: str) -> None:
    """Caso de borda: aresta para nó do humano ou de outro Goal, lote do Goal A no Goal B e Goal que ele não conduz."""
    kernel = _kernel_com_dois_goals_e_o_humano()

    recibo = _submeter(kernel, operacoes, goal=goal)

    assert not recibo.sucesso
    assert recibo.modo_de_falha == ModoFalhaMAST.VIOLACAO_PERMISSAO_PAPEL.value
    assert trecho in recibo.mensagem, recibo.mensagem


def test_aresta_que_ja_existe_nao_se_edita_edge_case() -> None:
    """Caso de borda: trocar a ponta de uma aresta é refazer a ligação; o contrato a recusa antes de qualquer forma."""
    kernel = _kernel_com_dois_goals_e_o_humano()
    troca = ItemPatch(OperacaoPatch.REPLACE, "/arestas/decompoe-goal-a-goal-a-f1/destino_id", "h-task")
    proposta = PropostaPatch.criar(DadosPropostaPatch(autor="graphow-orquestrar", papel=ORQUESTRADOR, operacoes=(troca,), goal_conduzido="goal-a"))

    resultado = validar_escrita_do_orquestrador(proposta, kernel.obter_view().estado)

    assert not resultado.aprovado
    assert "nao edita aresta" in (resultado.mensagem_erro or "")


def test_lote_sem_o_goal_conduzido_e_recusado_edge_case() -> None:
    """Caso de borda: o lote do orquestrador que não diz o Goal que conduz não passa, nem para o próprio Goal."""
    kernel = _kernel_com_goal_e_fatias()
    dados = DadosPropostaPatch(autor="graphow-orquestrar", papel=ORQUESTRADOR, operacoes=(_propriedade("f1", "status", "em_andamento"),))

    recibo = kernel.submeter_patch(PropostaPatch.criar(dados))

    assert not recibo.sucesso
    assert "diz o Goal que conduz" in recibo.mensagem


def test_cada_goal_do_mesmo_setor_segue_no_proprio_lote_nominal() -> None:
    """Dois Goals conduzidos no mesmo Projeto: cada lote fecha a fatia e o Goal dele."""
    kernel = _kernel_com_dois_goals_e_o_humano()

    for nome in ("a", "b"):
        id_goal = f"goal-{nome}"
        operacoes = [_propriedade(f"{id_goal}-f1", "status", "concluido"), *_prova_do_fechamento(id_goal)]
        assert _submeter(kernel, operacoes, goal=id_goal).sucesso
        recibo = _submeter(kernel, [_propriedade(id_goal, "status", "concluido")], goal=id_goal)
        assert recibo.sucesso, recibo.mensagem


def test_governanca_fica_fora_do_contrato_edge_case() -> None:
    """Caso de borda: o contrato recusa criar a Governanca, que só o humano escreve."""
    proposta = PropostaPatch.criar(
        DadosPropostaPatch(autor="graphow-orquestrar", papel=ORQUESTRADOR, operacoes=(_no("gov", TipoNo.GOVERNANCA),), goal_conduzido="goal")
    )

    resultado = validar_escrita_do_orquestrador(proposta, GrafoEstado())

    assert not resultado.aprovado
    assert resultado.modo == ModoFalhaMAST.VIOLACAO_PERMISSAO_PAPEL


def test_orquestrador_nao_encerra_a_duvida_que_abriu_edge_case() -> None:
    """Caso de borda: responder ao executor é do humano, mesmo para quem abriu a Question."""
    kernel = _kernel_com_goal_e_fatias()
    assert _submeter(kernel, [*_produzido("q-1", TipoNo.QUESTION, {"status": "aberta"}), _aresta("q-1", "f1", TipoAresta.BLOQUEIA)]).sucesso

    recibo = _submeter(kernel, [_propriedade("q-1", "status", "descartada")])

    assert not recibo.sucesso
    assert kernel.obter_view().obter_no("q-1").obter_propriedade("status") == "aberta"


def test_nenhuma_sessao_mcp_abre_com_o_papel_do_orquestrador_edge_case() -> None:
    """Caso de borda: nem a identidade da sessão nem a linha de comando do servidor aceitam o papel."""
    with pytest.raises(ErroPermissaoPapel):
        IdentidadeSessaoMCP.criar("agente", "orquestrador")
    with pytest.raises(SystemExit):
        construir_parser().parse_args(["mcp", "--papel", "orquestrador"])
