"""Testes do controlador de memória: o painel lê aprendizados e sessões, e o humano registra e promove."""

from graphow.context.fechamento import ACAO_DE_CONDENSACAO
from graphow.core.types import TipoAresta, TipoNo
from graphow.kernel.write_kernel import WriteKernel
from graphow.storage.in_memory_store import InMemoryEventStore
from graphow.web.dto import (
    RequisicaoEdicaoNo,
    RequisicaoNovoNo,
    RequisicaoPromocaoDeAprendizado,
    RequisicaoRegistroDeAprendizado,
)
from graphow.web.rest_canvas_controller import CanvasWebController
from tests.apoio_do_livro import aresta, kernel_com, no
from tests.web.legado_da_web import gravar, no_rotulado
from tests.web.cenario_de_memoria_por_projeto import (
    PROJETO_A,
    PROJETO_B,
    PROMOVIDO_A,
    PROMOVIDO_AO_SETOR_A,
    SEM_PROMOCAO_A,
    SEM_PROMOCAO_B,
    SESSAO_ANTIGA_A,
    SESSAO_B,
    SESSAO_COM_TRABALHO_A,
    SESSAO_SO_RUN_A,
    SETOR_A,
    kernel_de_dois_projetos,
    kernel_do_alcance_lotado,
)
from graphow.web.rest_memoria_controller import (
    CONDENSACAO_FEITA,
    CONDENSACAO_NENHUMA,
    CONDENSACAO_PENDENTE,
    MemoriaWebController,
)


def _montar() -> tuple[WriteKernel, CanvasWebController, MemoriaWebController]:
    """Projeto, Setor e Sessão (o andaime antigo, gravado como legado) com uma Decision e uma Evidence produzidas pela sessão."""
    kernel = WriteKernel(InMemoryEventStore())
    canvas = CanvasWebController(kernel)
    gravar(
        kernel,
        no_rotulado("proj-01", "Projeto", "Projeto 1"),
        no_rotulado("setor-01", "Setor", "Memoria"),
        aresta("proj-01", "setor-01", "contem"),
        no_rotulado("sess-01", "Sessao", "Sessao 1"),
        aresta("setor-01", "sess-01", "contem"),
    )
    requisicoes = (
        RequisicaoNovoNo(tipo="Decision", rotulo="Transacao unica por lote", id_no="dec-1", sessao_id="sess-01"),
        RequisicaoNovoNo(tipo="Evidence", rotulo="Sonda de 17 casos", id_no="ev-1", sessao_id="sess-01"),
    )
    for req in requisicoes:
        assert canvas.criar_no(req).sucesso is True
    return kernel, canvas, MemoriaWebController(kernel)


def _registro(**extras: object) -> RequisicaoRegistroDeAprendizado:
    """Um pedido de registro completo, com o que o teste quiser sobrescrever."""
    base: dict[str, object] = {
        "afirmacao": "Lote com no novo sem contencao e recusado inteiro",
        "id_sessao": "sess-01",
        "origens": ("dec-1", "ev-1"),
        "como_aplicar": "Traga o produz no mesmo lote",
        "id_aprendizado": "apr-1",
    }
    base.update(extras)
    return RequisicaoRegistroDeAprendizado(**base)  # type: ignore[arg-type]


def test_registrar_cria_o_aprendizado_pendurado_na_sessao_e_derivado_das_origens_nominal() -> None:
    """O nó, o `produz` da sessão e um `deriva_de` por origem saem no mesmo lote."""
    kernel, _, memoria = _montar()

    recibo = memoria.registrar_aprendizado(_registro())

    assert recibo.sucesso is True, recibo.mensagem
    view = kernel.obter_view()
    assert view.obter_no("apr-1").tipo == TipoNo.APRENDIZADO
    assert [a.origem_id for a in view.obter_arestas_entrada("apr-1", TipoAresta.PRODUZ)] == ["sess-01"]
    assert sorted(a.destino_id for a in view.obter_arestas_saida("apr-1", TipoAresta.DERIVA_DE)) == ["dec-1", "ev-1"]


def test_registrar_sem_origem_e_recusado_antes_do_kernel_edge_case() -> None:
    """Caso de borda: a interface não manda ao portão um pedido que ele recusaria de qualquer jeito."""
    kernel, _, memoria = _montar()

    recibo = memoria.registrar_aprendizado(_registro(origens=()))

    assert recibo.sucesso is False
    assert "origem" in recibo.mensagem
    assert kernel.obter_view().contem_no("apr-1") is False


def test_promover_global_e_por_conteiner_nominal() -> None:
    """A marca global vira propriedade; o alcance por Projeto vira `vale_para`."""
    kernel, _, memoria = _montar()
    memoria.registrar_aprendizado(_registro())

    global_ = memoria.promover_aprendizado(RequisicaoPromocaoDeAprendizado(id_aprendizado="apr-1", eh_global=True))
    projeto = memoria.promover_aprendizado(RequisicaoPromocaoDeAprendizado(id_aprendizado="apr-1", id_alvo="proj-01"))

    assert global_.sucesso is True, global_.mensagem
    assert projeto.sucesso is True, projeto.mensagem
    view = kernel.obter_view()
    assert view.obter_no("apr-1").obter_propriedade("alcance") == "global"
    assert [a.destino_id for a in view.obter_arestas_saida("apr-1", TipoAresta.VALE_PARA)] == ["proj-01"]


def test_promover_de_novo_para_o_mesmo_projeto_nao_e_recusado_edge_case() -> None:
    """Caso de borda: a segunda promoção recriava `vale-apr-1-proj-01`, e `add` passou a só criar."""
    kernel, _, memoria = _montar()
    memoria.registrar_aprendizado(_registro())
    pedido = RequisicaoPromocaoDeAprendizado(id_aprendizado="apr-1", id_alvo="proj-01")
    primeira = memoria.promover_aprendizado(pedido)

    segunda = memoria.promover_aprendizado(pedido)

    assert primeira.sucesso is True, primeira.mensagem
    assert segunda.sucesso is True, segunda.mensagem
    assert len(kernel.obter_view().obter_arestas_saida("apr-1", TipoAresta.VALE_PARA)) == 1


def test_promover_sem_alvo_e_recusado_edge_case() -> None:
    """Caso de borda: promover sem dizer para onde não é promover."""
    _, _, memoria = _montar()
    memoria.registrar_aprendizado(_registro())

    recibo = memoria.promover_aprendizado(RequisicaoPromocaoDeAprendizado(id_aprendizado="apr-1"))

    assert recibo.sucesso is False


def test_painel_lista_o_aprendizado_com_origem_alcance_e_sessao_nominal() -> None:
    """O painel vê o aprendizado como o acervo o veria, mais a sessão em que nasceu."""
    _, _, memoria = _montar()
    memoria.registrar_aprendizado(_registro())
    memoria.promover_aprendizado(RequisicaoPromocaoDeAprendizado(id_aprendizado="apr-1", id_alvo="proj-01"))

    resposta = memoria.obter_memoria()

    assert resposta.sucesso is True
    assert [aprendizado.id for aprendizado in resposta.aprendizados] == ["apr-1"]
    aprendizado = resposta.aprendizados[0]
    assert aprendizado.sessao_id == "sess-01"
    assert aprendizado.promovido is True and aprendizado.vigente is True
    assert aprendizado.alcances == ("proj-01",)
    assert [(origem.id, origem.tipo) for origem in aprendizado.origens] == [("dec-1", "Decision"), ("ev-1", "Evidence")]
    assert aprendizado.como_aplicar == "Traga o produz no mesmo lote"


def test_aprendizado_nao_promovido_aparece_sem_alcance_nominal() -> None:
    """O acervo só tem os promovidos; o painel mostra também o que ainda vale só onde nasceu."""
    _, _, memoria = _montar()
    memoria.registrar_aprendizado(_registro())

    aprendizado = memoria.obter_memoria().aprendizados[0]

    assert aprendizado.promovido is False
    assert aprendizado.alcances == ()


def test_painel_traz_quem_promoveu_e_com_que_papel_nominal() -> None:
    """O selo "pelo árbitro" da tela lê `promovido_por` e `promovido_por_papel`; sem promoção, vêm vazios."""
    _, canvas, memoria = _montar()
    memoria.registrar_aprendizado(_registro())
    assert memoria.obter_memoria().aprendizados[0].promovido_por_papel == ""

    marcas = {"promovido_por": "arbitro-1", "promovido_por_papel": "arbitro"}
    assert canvas.editar_no(RequisicaoEdicaoNo(id_no="apr-1", novas_propriedades=marcas)).sucesso

    aprendizado = memoria.obter_memoria().aprendizados[0]
    assert (aprendizado.promovido_por, aprendizado.promovido_por_papel) == ("arbitro-1", "arbitro")


def test_painel_descreve_a_sessao_com_fechamento_e_estado_da_condensacao_nominal() -> None:
    """Sessão ativa: nenhuma condensação. Encerrada com trabalho: pendente, sem gravar nada. Com a Note: feita."""
    kernel, canvas, memoria = _montar()

    ativa = memoria.obter_memoria().sessoes[0]
    assert ativa.id == "sess-01" and ativa.status == "ativa"
    assert ativa.setor_id == "setor-01"
    assert ativa.condensacao == CONDENSACAO_NENHUMA
    assert any("vigora: dec-1" in linha for linha in ativa.fechamento)

    assert canvas.editar_no(RequisicaoEdicaoNo(id_no="sess-01", novas_propriedades={"status": "concluida"})).sucesso
    encerrada = memoria.obter_memoria().sessoes[0]
    assert encerrada.status == "concluida"
    assert encerrada.condensacao == CONDENSACAO_PENDENTE

    gravar(  # a Note de condensação é legado: o banco antigo a guarda, o portão de hoje não a cria
        kernel,
        no_rotulado("note-cond", "Note", "Condensacao", acao=ACAO_DE_CONDENSACAO, id_alvo="sess-01", corpo="vigora dec-1"),
        aresta("sess-01", "note-cond", "produz"),
    )
    condensada = memoria.obter_memoria().sessoes[0]
    assert condensada.condensacao == CONDENSACAO_FEITA
    assert condensada.id_condensacao == "note-cond"


def test_sessoes_saem_da_mais_recente_para_a_mais_antiga_nominal() -> None:
    """A sessão de hoje interessa mais que a do mês passado."""
    kernel, canvas, memoria = _montar()
    gravar(kernel, no_rotulado("sess-02", "Sessao", "Sessao 2"), aresta("setor-01", "sess-02", "contem"))
    # Só a sessão com trabalho aparece por padrão (T4o4.3): a segunda precisa ter produzido algo.
    assert canvas.criar_no(RequisicaoNovoNo(tipo="Decision", rotulo="Outra", id_no="dec-2", sessao_id="sess-02")).sucesso

    assert [sessao.id for sessao in memoria.obter_memoria().sessoes] == ["sess-02", "sess-01"]


# --- T4o4: a tela de Memória por Projeto ---------------------------------------------


def _ids(itens: object) -> list[str]:
    """Os ids de uma sequência de DTOs com `id`."""
    return [item.id for item in itens]  # type: ignore[attr-defined]


def test_memoria_do_projeto_traz_so_os_aprendizados_e_as_sessoes_dele_nominal() -> None:
    """T4o4.1: com o Projeto, nada do outro Projeto entra; sem ele, tudo entra."""
    memoria = MemoriaWebController(kernel_de_dois_projetos())

    do_a = memoria.obter_memoria(projeto_id=PROJETO_A, com_telemetria=True)
    do_b = memoria.obter_memoria(projeto_id=PROJETO_B, com_telemetria=True)
    tudo = memoria.obter_memoria(com_telemetria=True)

    assert do_a.projeto_id == PROJETO_A
    assert set(_ids(do_a.aprendizados)) == {SEM_PROMOCAO_A, PROMOVIDO_A, PROMOVIDO_AO_SETOR_A}
    assert set(_ids(do_a.sessoes)) == {SESSAO_COM_TRABALHO_A, SESSAO_SO_RUN_A, SESSAO_ANTIGA_A}
    assert _ids(do_b.aprendizados) == [SEM_PROMOCAO_B]
    assert _ids(do_b.sessoes) == [SESSAO_B]
    assert len(tudo.aprendizados) == 4 and len(tudo.sessoes) == 4
    assert tudo.projeto_id == ""


def test_cada_aprendizado_traz_o_alcance_efetivo_nominal() -> None:
    """T4o4.1: o promovido ao Projeto vale para ele, o promovido ao Setor vale para o Projeto que o contém, o resto não vale em lugar nenhum."""
    memoria = MemoriaWebController(kernel_de_dois_projetos())

    do_a = {item.id: item for item in memoria.obter_memoria(projeto_id=PROJETO_A).aprendizados}

    assert do_a[PROMOVIDO_A].alcances_efetivos == (PROJETO_A,)
    assert do_a[PROMOVIDO_AO_SETOR_A].alcances == (SETOR_A,)
    assert do_a[PROMOVIDO_AO_SETOR_A].alcances_efetivos == (PROJETO_A,)
    assert do_a[SEM_PROMOCAO_A].alcances_efetivos == ()


def test_projeto_que_nao_existe_e_recusado_com_o_id_edge_case() -> None:
    """Caso de borda: o Projeto desconhecido não devolve a memória inteira como se fosse o filtro."""
    resposta = MemoriaWebController(kernel_de_dois_projetos()).obter_memoria(projeto_id="proj-fantasma")

    assert resposta.sucesso is False
    assert "proj-fantasma" in resposta.mensagem
    assert resposta.aprendizados == () and resposta.sessoes == ()


def test_sessao_que_so_tem_run_fica_de_fora_ate_ser_pedida_nominal() -> None:
    """T4o4.3: a telemetria não é trabalho; o pedido a traz de volta, e a resposta diz quantas escondeu."""
    memoria = MemoriaWebController(kernel_de_dois_projetos())

    padrao = memoria.obter_memoria(projeto_id=PROJETO_A)
    pedida = memoria.obter_memoria(projeto_id=PROJETO_A, com_telemetria=True)

    assert SESSAO_SO_RUN_A not in _ids(padrao.sessoes)
    assert padrao.sessoes_so_com_telemetria == 1
    assert SESSAO_SO_RUN_A in _ids(pedida.sessoes)
    assert pedida.sessoes_so_com_telemetria == 1
    assert memoria.obter_memoria().sessoes_so_com_telemetria == 1


def test_sessao_sem_nada_produzido_tambem_conta_como_so_telemetria_edge_case() -> None:
    """Caso de borda: a Sessao recém-aberta, sem Run nem nó, não é trabalho."""
    kernel = kernel_com((no("proj", "Projeto"), no("sess", "Sessao"), aresta("proj", "sess", "contem")))

    resposta = MemoriaWebController(kernel).obter_memoria(projeto_id="proj")

    assert resposta.sessoes == () and resposta.sessoes_so_com_telemetria == 1


def test_pendencias_mostram_a_sessao_por_condensar_e_o_aprendizado_a_promover_nominal() -> None:
    """T4o4.4: a sessão encerrada com trabalho e sem condensação, e o aprendizado sem alcance, vêm do cálculo do estado."""
    memoria = MemoriaWebController(kernel_de_dois_projetos())

    pendencias = memoria.obter_memoria(projeto_id=PROJETO_A).pendencias

    assert set(pendencias.sessoes_por_condensar) == {SESSAO_COM_TRABALHO_A, SESSAO_ANTIGA_A}
    assert pendencias.aprendizados_por_promover == (SEM_PROMOCAO_A,)
    assert pendencias.alcances_por_consolidar == ()
    do_b = memoria.obter_memoria(projeto_id=PROJETO_B).pendencias
    assert do_b.sessoes_por_condensar == () and do_b.aprendizados_por_promover == (SEM_PROMOCAO_B,)


def test_pendencias_sem_projeto_somam_os_de_todos_edge_case() -> None:
    """Caso de borda: sem filtro a tela mostra as pendências de todos os Projetos, cada uma uma vez."""
    pendencias = MemoriaWebController(kernel_de_dois_projetos()).obter_memoria().pendencias

    assert set(pendencias.aprendizados_por_promover) == {SEM_PROMOCAO_A, SEM_PROMOCAO_B}
    assert set(pendencias.sessoes_por_condensar) == {SESSAO_COM_TRABALHO_A, SESSAO_ANTIGA_A}


def test_alcance_com_mais_de_12_vigentes_e_por_consolidar_nominal() -> None:
    """T4o4.4: o Projeto com 13 vigentes aparece, com o rótulo e a contagem."""
    pendencias = MemoriaWebController(kernel_do_alcance_lotado()).obter_memoria(projeto_id=PROJETO_A).pendencias

    assert [(alcance.id, alcance.total) for alcance in pendencias.alcances_por_consolidar] == [(PROJETO_A, 13)]
    assert pendencias.alcances_por_consolidar[0].rotulo == PROJETO_A


def test_promocao_pela_tela_grava_quem_promoveu_nominal() -> None:
    """T4o4.3 da tela: o promovido pela web mostra o autor e o papel que o servidor fixou."""
    kernel = kernel_de_dois_projetos()
    memoria = MemoriaWebController(kernel)

    recibo = memoria.promover_aprendizado(RequisicaoPromocaoDeAprendizado(id_aprendizado=SEM_PROMOCAO_A, id_alvo=PROJETO_A))

    assert recibo.sucesso is True, recibo.mensagem
    item = {i.id: i for i in memoria.obter_memoria(projeto_id=PROJETO_A).aprendizados}[SEM_PROMOCAO_A]
    assert item.promovido_por == "humano-ui" and item.promovido_por_papel == "humano"
    assert SEM_PROMOCAO_A not in memoria.obter_memoria(projeto_id=PROJETO_A).pendencias.aprendizados_por_promover
