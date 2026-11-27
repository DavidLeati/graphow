"""O contrato do papel `orquestrador` na forma nova: o Goal pende do Projeto e o plano pende do Goal, sem a Sessao (T4f3)."""

from collections.abc import Sequence
from typing import Any

import pytest

from graphow.core.falhas import ModoFalhaMAST
from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.kernel.papel_do_orquestrador import sessao_do_goal, validar_escrita_do_orquestrador
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch, ResultadoValidacao
from graphow.kernel.write_kernel import ResultadoSubmissao, WriteKernel
from tests.apoio_do_livro import gravar_legado

ORQUESTRADOR: PapelAutor = PapelAutor.ORQUESTRADOR
COMMIT: str = "abc1230000000000000000000000000000000000"
CONDUCAO: dict[str, Any] = {"orquestracao": {"modo": "autonomo"}}


def _submeter(kernel: WriteKernel, operacoes: Sequence[ItemPatch], papel: PapelAutor = ORQUESTRADOR, *, goal: str = "goal") -> ResultadoSubmissao:
    """Um lote sob o papel dado; o do orquestrador diz o Goal que conduz."""
    conduzido = goal if papel == ORQUESTRADOR else None
    dados = DadosPropostaPatch(autor=f"autor-{papel.value}", papel=papel, operacoes=tuple(operacoes), justificativa="teste", goal_conduzido=conduzido)
    return kernel.submeter_patch(PropostaPatch.criar(dados))


def _contrato(kernel: WriteKernel, operacoes: Sequence[ItemPatch], goal: str = "goal") -> ResultadoValidacao:
    """O veredito do contrato do orquestrador sobre o lote, sem passar antes pelo SchemaGate."""
    dados = DadosPropostaPatch(autor="graphow-orquestrar", papel=ORQUESTRADOR, operacoes=tuple(operacoes), justificativa="teste", goal_conduzido=goal)
    return validar_escrita_do_orquestrador(PropostaPatch.criar(dados), kernel.obter_estado())


def _confere_recusa(resultado: ResultadoValidacao, trecho: str) -> None:
    """O contrato recusou por violação de papel, e a mensagem diz o trecho."""
    assert not resultado.aprovado, "o contrato aceitou o lote"
    assert resultado.modo == ModoFalhaMAST.VIOLACAO_PERMISSAO_PAPEL
    assert trecho in (resultado.mensagem_erro or ""), resultado.mensagem_erro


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


def _contido(id_no: str, tipo: TipoNo, propriedades: dict[str, Any] | None = None, *, goal: str = "goal") -> list[ItemPatch]:
    """O nó de trabalho pendurado no Goal por `contem`."""
    return [_no(id_no, tipo, propriedades), _aresta(goal, id_no, TipoAresta.CONTEM)]


def _plano(goal: str = "goal", projeto: str = "proj", *, com_projeto: bool = True, adotar: bool = False) -> list[ItemPatch]:
    """O Projeto (se pedido), o Goal pendurado nele (ou, adotando, o Goal do gerente) e o plano inteiro pendurado no Goal."""
    abertura = [_no(projeto, TipoNo.PROJETO)] if com_projeto else []
    goal_do_lote = [_propriedade(goal, "orquestracao", CONDUCAO["orquestracao"])] if adotar else [
        _no(goal, TipoNo.GOAL, {"status": "pendente", **CONDUCAO}), _aresta(projeto, goal, TipoAresta.CONTEM)]
    return [
        *abertura, *goal_do_lote,
        *_contido(f"{goal}-crit", TipoNo.CRITERIO, {"codigo": "C1", "texto": "c", "verificacao": "teste"}, goal=goal),
        _aresta(f"{goal}-crit", goal, TipoAresta.ESCOPA),
        *_contido(f"{goal}-dec", TipoNo.DECISION, {"motivo": "plano"}, goal=goal), _aresta(f"{goal}-dec", goal, TipoAresta.ORIENTA),
        *_contido(f"{goal}-f1", TipoNo.TASK, {"status": "pendente"}, goal=goal), _aresta(goal, f"{goal}-f1", TipoAresta.DECOMPOE),
        *_contido(f"{goal}-f2", TipoNo.TASK, {"status": "pendente"}, goal=goal), _aresta(goal, f"{goal}-f2", TipoAresta.DECOMPOE),
        _aresta(f"{goal}-f2", f"{goal}-f1", TipoAresta.DEPENDE_DE),
        *_contido(f"{goal}-q", TipoNo.QUESTION, {"status": "aberta"}, goal=goal),
    ]


def test_lote_que_cria_projeto_goal_e_plano_sem_sessao_e_aceito_nominal() -> None:
    """T4f3.1: Projeto, Goal por `contem` do Projeto e o plano por `contem` do Goal; nenhuma Sessao no lote."""
    kernel = montar_kernel_em_memoria()

    recibo = _submeter(kernel, _plano())

    assert recibo.sucesso, recibo.mensagem
    estado = kernel.obter_estado()
    assert sessao_do_goal("goal") not in estado.nos
    assert {"contem-proj-goal", "contem-goal-goal-crit", "decompoe-goal-goal-f2", "depende_de-goal-f2-goal-f1"} <= set(estado.arestas)


def test_laco_inteiro_sem_sessao_conclui_fatias_e_fecha_o_goal_nominal() -> None:
    """Plano, fatias concluídas, verificação do Goal e fechamento, tudo pendurado no Goal e sem Sessao."""
    kernel = montar_kernel_em_memoria()
    assert _submeter(kernel, _plano()).sucesso
    for fatia in ("goal-f1", "goal-f2"):
        concluir = _submeter(kernel, [
            _propriedade(fatia, "status", "em_andamento"), *_contido(f"art-{fatia}", TipoNo.ARTIFACT, {"commit": COMMIT}),
            _aresta(f"art-{fatia}", fatia, TipoAresta.DERIVA_DE), _propriedade(fatia, "status", "concluido"),
        ])
        assert concluir.sucesso, concluir.mensagem
    prova = {"acao": "verificacao_do_goal", "numero": 1, "final": True, "veredito": "aprovado", "commit_do_codigo": "abc123",
             "commit": "abc123" + "0" * 34, "pareceres": [{"id": "C1", "no": "goal-crit", "veredito": "atende", "prova": "aceite verde"}]}

    verificacao = _submeter(kernel, [
        _propriedade("goal", "ponta_do_ramo", {"commit": "abc123", "commit_do_codigo": "abc123"}),
        *_contido("ver-1", TipoNo.EVIDENCE, prova), _aresta("ver-1", "goal", TipoAresta.DERIVA_DE),
    ])
    fechamento = _submeter(kernel, [_propriedade("goal", "status", "concluido")])

    assert verificacao.sucesso, verificacao.mensagem
    assert fechamento.sucesso, fechamento.mensagem


def _kernel_com_dois_goals_e_o_humano() -> WriteKernel:
    """O Goal A do gerente (com Decision e Critério), adotado, e o Goal B criado, ambos sem Sessao, e um Goal do humano com Task, no mesmo Projeto."""
    kernel = montar_kernel_em_memoria()
    humano = [
        _no("proj", TipoNo.PROJETO),
        _no("h-goal", TipoNo.GOAL), _aresta("proj", "h-goal", TipoAresta.CONTEM),
        *_contido("h-task", TipoNo.TASK, {"status": "pendente"}, goal="h-goal"),
        _no("goal-a", TipoNo.GOAL), _aresta("proj", "goal-a", TipoAresta.CONTEM),
        *_contido("dec-h", TipoNo.DECISION, {"motivo": "do humano"}, goal="goal-a"), _aresta("dec-h", "goal-a", TipoAresta.ORIENTA),
        *_contido("crit-h", TipoNo.CRITERIO, {"codigo": "C9", "texto": "t", "verificacao": "teste"}, goal="goal-a"),
        _aresta("crit-h", "goal-a", TipoAresta.ESCOPA),
    ]
    assert _submeter(kernel, humano, PapelAutor.HUMANO).sucesso
    adocao = _submeter(kernel, _plano("goal-a", com_projeto=False, adotar=True), goal="goal-a")
    criacao = _submeter(kernel, _plano("goal-b", com_projeto=False), goal="goal-b")
    assert adocao.sucesso, adocao.mensagem
    assert criacao.sucesso, criacao.mensagem
    return kernel


@pytest.mark.parametrize(
    ("operacoes", "trecho"),
    [
        pytest.param(_contido("intruso", TipoNo.NOTE, goal="goal-b"), "'intruso' nasce fora do Goal", id="no-novo-pendurado-no-goal-b"),
        pytest.param([_aresta("goal-b", "goal-a-f1", TipoAresta.CONTEM)], "'goal-b' esta fora do Goal", id="no-do-goal-a-puxado-pelo-goal-b"),
        pytest.param([_aresta("goal-a", "goal-b-f1", TipoAresta.CONTEM)], "'goal-b-f1' esta fora do Goal", id="no-do-goal-b-puxado-pelo-goal-a"),
        pytest.param([_aresta("goal-a", "h-task", TipoAresta.DECOMPOE)], "'h-task' esta fora do Goal", id="task-do-humano-puxada"),
        pytest.param([_aresta("goal-a", "h-goal", TipoAresta.CONTEM)], "'h-goal' esta fora do Goal", id="goal-do-humano-puxado"),
        pytest.param([_aresta("goal-a-dec", "goal-b", TipoAresta.ORIENTA)], "'goal-b' esta fora do Goal", id="orienta-o-goal-b"),
        pytest.param([_aresta("goal-a-q", "goal-b-f1", TipoAresta.BLOQUEIA)], "'goal-b-f1' esta fora do Goal", id="bloqueia-fatia-do-goal-b"),
        pytest.param([_propriedade("goal-b-f1", "status", "concluido")], "'goal-b-f1' esta fora do Goal", id="escreve-fatia-do-goal-b"),
        pytest.param([_propriedade("goal-b", "status", "concluido")], "'goal-b' esta fora do Goal", id="escreve-o-goal-b"),
        pytest.param([_propriedade("h-task", "status", "concluido")], "'h-task' esta fora do Goal", id="escreve-task-do-humano"),
        pytest.param([_no("solto", TipoNo.NOTE)], "'solto' nasce fora do Goal", id="no-novo-sem-pai"),
    ],
)
def test_lote_do_goal_a_nao_escreve_fora_do_goal_edge_case(operacoes: list[ItemPatch], trecho: str) -> None:
    """T4f3.2, caso de borda: o lote do Goal A que pendura, puxa ou escreve em nó do Goal B ou do humano é recusado."""
    kernel = _kernel_com_dois_goals_e_o_humano()

    _confere_recusa(_contrato(kernel, operacoes, "goal-a"), trecho)


@pytest.mark.parametrize(
    ("operacao", "trecho"),
    [
        pytest.param(_propriedade("dec-h", "motivo", "outro"), "e de ", id="propriedade-da-decision-do-humano"),
        pytest.param(ItemPatch(OperacaoPatch.REPLACE, "/nos/dec-h/rotulo", "reescrita"), "e de ", id="rotulo-da-decision-do-humano"),
        pytest.param(_propriedade("crit-h", "texto", "outro"), "e de ", id="texto-do-criterio-do-humano"),
        pytest.param(_propriedade("crit-h", "verificacao", "fronteira"), "e de ", id="verificacao-do-criterio-do-humano"),
        pytest.param(_propriedade("proj", "descricao", "outra"), "e de ", id="propriedade-do-projeto"),
        pytest.param(_propriedade("proj", "nivel_autonomia", "ilimitado"), "e de ", id="autonomia-do-projeto"),
    ],
)
def test_orquestrador_nao_edita_no_que_nao_criou_edge_case(operacao: ItemPatch, trecho: str) -> None:
    """T4f3.2, caso de borda: a Decision e o Critério do gerente, pendurados no Goal, e o Projeto ficam como o humano os gravou."""
    kernel = _kernel_com_dois_goals_e_o_humano()

    _confere_recusa(_contrato(kernel, [operacao], "goal-a"), trecho)


@pytest.mark.parametrize(
    ("operacoes", "trecho"),
    [
        pytest.param([_aresta("goal-a-dec", "dec-h", TipoAresta.SUBSTITUI)], "nao cria aresta 'substitui'", id="substitui"),
        pytest.param([_aresta("goal-a-dec", "goal-a-f1", TipoAresta.MOTIVADA_POR)], "nao cria aresta 'motivada_por'", id="motivada-por"),
        pytest.param([_aresta("goal-a-dec", "goal-a-f1", TipoAresta.VALE_PARA)], "promove memoria", id="vale-para"),
        pytest.param([_aresta("goal-a", "goal-a-f1", TipoAresta.PRODUZ)], "nada produz", id="produz-sem-sessao"),
        pytest.param([_aresta("goal-a", "goal-a", TipoAresta.CONTEM)], "contem liga so", id="contem-do-goal-nele-mesmo"),
        pytest.param([_aresta("goal-a-f1", "goal-a", TipoAresta.CONTEM)], "contem liga so", id="contem-do-contido-no-goal"),
        pytest.param([_aresta("proj", "goal-a-f1", TipoAresta.CONTEM)], "contem liga so", id="contem-do-projeto-na-fatia"),
        pytest.param([_aresta("proj", "goal-a-dec", TipoAresta.ORIENTA)], "esta fora do Goal", id="orienta-saindo-do-projeto"),
        pytest.param([_aresta("goal-a-f1", "dec-h", TipoAresta.DERIVA_DE)], "esta fora do Goal", id="deriva-da-decision-do-humano"),
        pytest.param([_aresta("goal-a-f1", "dec-h", TipoAresta.DEPENDE_DE)], "esta fora do Goal", id="depende-da-decision-do-humano"),
    ],
)
def test_orquestrador_nao_cria_aresta_que_o_laco_nao_usa_edge_case(operacoes: list[ItemPatch], trecho: str) -> None:
    """T4f3.2, caso de borda: só as arestas do livro-razão, entre nós do Goal; nenhuma produz, nenhuma contenção fora do desenho."""
    kernel = _kernel_com_dois_goals_e_o_humano()

    _confere_recusa(_contrato(kernel, operacoes, "goal-a"), trecho)


@pytest.mark.parametrize(
    "operacao",
    [
        pytest.param(ItemPatch(OperacaoPatch.REMOVE, "/nos/goal-a-f2"), id="remove-no"),
        pytest.param(ItemPatch(OperacaoPatch.REMOVE, "/nos/dec-h"), id="remove-decision-do-humano"),
        pytest.param(ItemPatch(OperacaoPatch.REMOVE, "/arestas/depende_de-goal-a-f2-goal-a-f1"), id="remove-aresta"),
        pytest.param(ItemPatch(OperacaoPatch.REMOVE, "/arestas/contem-proj-goal-a"), id="remove-o-contem-do-projeto"),
        pytest.param(ItemPatch(OperacaoPatch.REPLACE, "/arestas/decompoe-goal-a-goal-a-f1/destino_id", "h-task"), id="troca-ponta-de-aresta"),
    ],
)
def test_orquestrador_nao_remove_nada_edge_case(operacao: ItemPatch) -> None:
    """T4f3.2, caso de borda: o livro-razão só cresce, e a aresta existente não se edita."""
    kernel = _kernel_com_dois_goals_e_o_humano()

    resultado = _contrato(kernel, [operacao], "goal-a")

    _confere_recusa(resultado, "orquestrador nao ")
    assert "remove" in resultado.mensagem_erro or "edita" in resultado.mensagem_erro


@pytest.mark.parametrize(
    ("operacoes", "trecho"),
    [
        pytest.param([_propriedade("goal-a-q", "status", "respondida")], "encerrar a Question", id="responde"),
        pytest.param([_propriedade("goal-a-q", "status", "descartada")], "encerrar a Question", id="descarta"),
        pytest.param(_contido("q-fechada", TipoNo.QUESTION, {"status": "respondida"}, goal="goal-a"), "a Question nasce aberta", id="nasce-respondida"),
    ],
)
def test_orquestrador_nao_encerra_question_edge_case(operacoes: list[ItemPatch], trecho: str) -> None:
    """T4f3.2, caso de borda: responder ao executor é do humano, mesmo para a Question que o orquestrador abriu."""
    kernel = _kernel_com_dois_goals_e_o_humano()

    _confere_recusa(_contrato(kernel, operacoes, "goal-a"), trecho)
    assert kernel.obter_view().obter_no("goal-a-q").obter_propriedade("status") == "aberta"


@pytest.mark.parametrize(
    ("operacoes", "goal"),
    [
        pytest.param([_propriedade("goal-a", "aprovacao_do_plano", {"papel": "humano", "por": "orquestrador"})], "goal-a", id="no-goal-existente"),
        pytest.param([_no("goal-c", TipoNo.GOAL, {**CONDUCAO, "aprovacao_do_plano": {"papel": "humano"}}), _aresta("proj", "goal-c", TipoAresta.CONTEM)],
                     "goal-c", id="no-goal-novo"),
    ],
)
def test_orquestrador_nao_escreve_a_aprovacao_do_plano_edge_case(operacoes: list[ItemPatch], goal: str) -> None:
    """T4f3.2, caso de borda: a aprovação do plano é o portão do humano, na criação do Goal e depois dela."""
    kernel = _kernel_com_dois_goals_e_o_humano()

    _confere_recusa(_contrato(kernel, operacoes, goal), "aprovacao_do_plano")


@pytest.mark.parametrize(
    "operacoes",
    [
        pytest.param(_contido("intruso", TipoNo.TASK, goal="goal-b"), id="no-pendurado-no-goal-b"),
        pytest.param([_propriedade("goal-b-f1", "status", "concluido")], id="escreve-fatia-do-goal-b"),
        pytest.param([_aresta("goal-a-q", "goal-b-f1", TipoAresta.BLOQUEIA)], id="bloqueia-fatia-do-goal-b"),
        pytest.param([_propriedade("goal-a-q", "status", "respondida")], id="encerra-question"),
        pytest.param([ItemPatch(OperacaoPatch.REMOVE, "/nos/goal-a-f2")], id="remove-no"),
        pytest.param([_propriedade("goal-a", "aprovacao_do_plano", {"papel": "humano"})], id="aprova-o-plano"),
    ],
)
def test_a_recusa_chega_ao_recibo_do_kernel_pelo_portao_de_papel_edge_case(operacoes: list[ItemPatch]) -> None:
    """Caso de borda: pelos quatro portões, e não só pelo contrato solto, a recusa sai do RoleGate com o modo de violação de papel."""
    kernel = _kernel_com_dois_goals_e_o_humano()

    recibo = _submeter(kernel, operacoes, goal="goal-a")

    assert not recibo.sucesso
    assert recibo.diagnostico is not None and recibo.diagnostico.portao == "RoleGate"
    assert recibo.modo_de_falha == ModoFalhaMAST.VIOLACAO_PERMISSAO_PAPEL.value


def _kernel_com_projeto(papel: PapelAutor) -> WriteKernel:
    """O Projeto sem `repositorio`, criado pelo papel dado (o hook é `sistema`).

    O hook já não cria nó: o Projeto dele entra como evento, do jeito que o banco do dono o guarda.
    """
    kernel = montar_kernel_em_memoria()
    if papel == PapelAutor.SISTEMA:
        gravar_legado(kernel, [_no("proj", TipoNo.PROJETO)], papel)
    else:
        assert _submeter(kernel, [_no("proj", TipoNo.PROJETO)], papel).sucesso
    return kernel


def test_goal_sem_sessao_adota_o_repositorio_do_projeto_do_hook_nominal() -> None:
    """O Projeto que o hook criou ganha a raiz do repositório no mesmo lote que pendura o Goal nele."""
    kernel = _kernel_com_projeto(PapelAutor.SISTEMA)

    recibo = _submeter(kernel, [_propriedade("proj", "repositorio", "C:/dev/app"), *_plano(com_projeto=False)])

    assert recibo.sucesso, recibo.mensagem
    assert kernel.obter_view().obter_no("proj").obter_propriedade("repositorio") == "C:/dev/app"


def test_repositorio_so_se_adota_no_projeto_do_hook_edge_case() -> None:
    """Caso de borda: o Projeto do humano, mesmo sem `repositorio` e com o Goal dentro, não ganha a propriedade do orquestrador."""
    kernel = _kernel_com_projeto(PapelAutor.HUMANO)

    resultado = _contrato(kernel, [_propriedade("proj", "repositorio", "C:/dev/app"), *_plano(com_projeto=False)])

    _confere_recusa(resultado, "o orquestrador so edita os nos que criou")


def _kernel_do_gerente(ligacao: str) -> WriteKernel:
    """O Goal do gerente com Critério e Decision, ligados por `escopa`/`orienta` ou só por `contem`, e adotado sem Sessao."""
    kernel = montar_kernel_em_memoria()
    escopo = ligacao == "escopa"
    humano = [
        _no("proj", TipoNo.PROJETO), _no("goal", TipoNo.GOAL), _aresta("proj", "goal", TipoAresta.CONTEM),
        *_contido("crit-1", TipoNo.CRITERIO, {"codigo": "C1", "texto": "somar(2, 3) == 5", "verificacao": "teste"}),
        *_contido("dec-1", TipoNo.DECISION, {"texto": "so stdlib", "motivo": "sem dependencia"}),
        *([_aresta("crit-1", "goal", TipoAresta.ESCOPA), _aresta("dec-1", "goal", TipoAresta.ORIENTA)] if escopo else []),
        *_contido("goal-b", TipoNo.GOAL, {"status": "pendente"}, goal="proj"), *_contido("dec-b", TipoNo.DECISION, {"motivo": "outro"}, goal="goal-b"),
        _aresta("dec-b", "goal-b", TipoAresta.ORIENTA),
    ]
    assert _submeter(kernel, humano, PapelAutor.HUMANO).sucesso
    adocao = _submeter(kernel, [
        _propriedade("goal", "spec", "somar"), _propriedade("goal", "orquestracao", {"modo": "autonomo"}),
        *_contido("ver-1", TipoNo.EVIDENCE, {"acao": "verificacao_do_goal", "numero": 1, "final": False, "veredito": "rejeitado", "commit": "c0de" * 10}),
        _aresta("ver-1", "goal", TipoAresta.DERIVA_DE),
    ])
    assert adocao.sucesso, adocao.mensagem
    return kernel


def _achado(*destinos: str) -> list[ItemPatch]:
    """O Achado da verificação ver-1, pendurado no Goal, ferindo os nós dados."""
    return [*_contido("achado-1", TipoNo.ACHADO, {"gravidade": "bloqueante", "estado": "aberto"}), _aresta("achado-1", "ver-1", TipoAresta.DERIVA_DE),
            *(_aresta("achado-1", destino, TipoAresta.FERE) for destino in destinos)]


@pytest.mark.parametrize("ligacao", ["escopa", "contem"])
def test_achado_fere_o_criterio_e_a_decisao_do_gerente_nominal(ligacao: str) -> None:
    """T4f3.3: o Achado do orquestrador fere o Critério e a Decision que o gerente gravou para o Goal."""
    kernel = _kernel_do_gerente(ligacao)

    recibo = _submeter(kernel, _achado("crit-1", "dec-1"))

    assert recibo.sucesso, recibo.mensagem
    feridos = {aresta.destino_id for aresta in kernel.obter_view().obter_arestas_saida("achado-1", TipoAresta.FERE)}
    assert feridos == {"crit-1", "dec-1"}


@pytest.mark.parametrize("ligacao", ["escopa", "contem"])
def test_commit_dos_testes_de_aceite_deriva_do_criterio_do_gerente_nominal(ligacao: str) -> None:
    """T4f3.3: o Artifact dos testes de aceite deriva do Critério do gerente, e o orquestrador escreve só as derivadas dele."""
    kernel = _kernel_do_gerente(ligacao)

    derivacao = _submeter(kernel, [*_contido("art-aceite", TipoNo.ARTIFACT, {"commit": COMMIT}), _aresta("art-aceite", "crit-1", TipoAresta.DERIVA_DE)])
    derivadas = _submeter(kernel, [_propriedade("crit-1", "estado", "atende"), _propriedade("crit-1", "testes_de_aceite", [{"arquivo": "aceite/c1.py"}])])

    assert derivacao.sucesso, derivacao.mensagem
    assert derivadas.sucesso, derivadas.mensagem


@pytest.mark.parametrize(
    ("operacoes", "trecho"),
    [
        pytest.param(_achado("dec-b"), "'dec-b' esta fora do Goal", id="fere-decision-de-outro-goal"),
        pytest.param([*_contido("nota", TipoNo.NOTE), _aresta("nota", "dec-1", TipoAresta.DERIVA_DE)], "esta fora do Goal", id="deriva-da-decision"),
        pytest.param([_propriedade("crit-1", "texto", "outro")], "e de ", id="texto-do-criterio"),
        pytest.param([_propriedade("crit-1", "codigo", "C7")], "e de ", id="codigo-do-criterio"),
        pytest.param([_propriedade("dec-1", "motivo", "outro")], "e de ", id="motivo-da-decision"),
    ],
)
def test_porta_estreita_continua_estreita_sem_sessao_edge_case(operacoes: list[ItemPatch], trecho: str) -> None:
    """T4f3.3, caso de borda: `fere` e `deriva_de` chegam só ao que governa o Goal, e o texto do humano não se edita."""
    kernel = _kernel_do_gerente("escopa")

    _confere_recusa(_contrato(kernel, operacoes), trecho)


def test_a_forma_antiga_e_a_nova_nao_se_misturam_no_lote_edge_case() -> None:
    """Caso de borda: com a Sessao do Goal no grafo vale a regra antiga (o Goal não contém nada); sem ela, a nova (ninguém produz)."""
    kernel = montar_kernel_em_memoria()
    sessao = sessao_do_goal("goal")
    antigo = [
        _no("proj", TipoNo.PROJETO), _no("setor", TipoNo.SETOR), _aresta("proj", "setor", TipoAresta.CONTEM),
        _no(sessao, TipoNo.SESSAO, {"status": "ativa"}), _aresta("setor", sessao, TipoAresta.CONTEM),
        _no("goal", TipoNo.GOAL, CONDUCAO), _aresta(sessao, "goal", TipoAresta.PRODUZ),
    ]
    assert _submeter(kernel, antigo).sucesso

    contem_no_goal_antigo = _submeter(kernel, _contido("f1", TipoNo.TASK, {"status": "pendente"}))
    produz_no_goal_antigo = _submeter(kernel, [_no("f2", TipoNo.TASK, {"status": "pendente"}), _aresta(sessao, "f2", TipoAresta.PRODUZ)])

    assert not contem_no_goal_antigo.sucesso
    assert "a Sessao" in contem_no_goal_antigo.mensagem
    assert produz_no_goal_antigo.sucesso, produz_no_goal_antigo.mensagem
