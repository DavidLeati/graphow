"""Testes da vista de retomada: o que o hook de início imprime para o agente ler antes de trabalhar."""

from graphow.context.fechamento import ACAO_DE_CONDENSACAO
from graphow.context.protocolo import TITULO_DO_PROTOCOLO
from graphow.context.pendencias_de_memoria import LIMITE_DE_VIGENTES_POR_ALCANCE
from graphow.core.orquestracao import ACAO_DE_CONDENSAR, ACAO_DE_CONSOLIDAR
from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.harness.retomada import (
    LIMITE_DE_APRENDIZADOS,
    LIMITE_DE_PENDENCIAS,
    SEM_APRENDIZADOS,
    SEM_SESSAO_ANTERIOR,
    TITULO_DA_MEMORIA_POR_FAZER,
    TITULO_DA_SESSAO_RETOMADA,
    TITULO_DA_VISTA,
    TITULO_DOS_APRENDIZADOS_POR_PROMOVER,
    PedidoDeRetomada,
    montar_vista_de_retomada,
)
from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.kernel.write_kernel import WriteKernel
from tests.apoio_do_livro import gravar_legado
from tests.harness.ambiente_do_hook import DESCRICAO_DO_SETOR_DE_MEMORIA


def _no(id_no: str, tipo: TipoNo, rotulo: str, **propriedades: str) -> ItemPatch:
    """Operação de criação de nó com propriedades opcionais."""
    return ItemPatch(
        op=OperacaoPatch.ADD,
        path=f"/nos/{id_no}",
        value={"id": id_no, "tipo": tipo.value, "rotulo": rotulo, "propriedades": dict(propriedades)},
    )


def _aresta(origem: str, destino: str, tipo: TipoAresta) -> ItemPatch:
    """Operação de criação de aresta com id derivado das pontas."""
    id_aresta = f"{tipo.value}-{origem}-{destino}"
    return ItemPatch(
        op=OperacaoPatch.ADD,
        path=f"/arestas/{id_aresta}",
        value={"id": id_aresta, "origem_id": origem, "destino_id": destino, "tipo": tipo.value},
    )


def _submeter(kernel: WriteKernel, operacoes: list[ItemPatch]) -> None:
    """Submete o lote como humano, exigindo aceitação."""
    dados = DadosPropostaPatch(autor="david", papel=PapelAutor.HUMANO, operacoes=operacoes, justificativa="cenario")
    recibo = kernel.submeter_patch(PropostaPatch.criar(dados))
    assert recibo.sucesso, recibo.mensagem


def _aprendizado(id_no: str, sessao: str, origem: str, *, alcance: str = "") -> list[ItemPatch]:
    """Um Aprendizado produzido pela sessão, com origem e, se pedido, promovido a um alvo."""
    operacoes = [
        _no(id_no, TipoNo.APRENDIZADO, f"Licao {id_no}", como_aplicar=f"Aplique {id_no}"),
        _aresta(sessao, id_no, TipoAresta.PRODUZ),
        _aresta(id_no, origem, TipoAresta.DERIVA_DE),
    ]
    if alcance:
        operacoes.append(_aresta(id_no, alcance, TipoAresta.VALE_PARA))
    return operacoes


def _ambiente() -> WriteKernel:
    """Projeto, a sessão anterior encerrada com trabalho, e a sessão que abre, as duas penduradas no Projeto."""
    kernel = montar_kernel_em_memoria()
    _submeter(
        kernel,
        [
            _no("proj-1", TipoNo.PROJETO, "meu-repo"),
            _no("sess-antes", TipoNo.SESSAO, "Sessao anterior", status="concluida"),
            _aresta("proj-1", "sess-antes", TipoAresta.CONTEM),
            _no("dec-1", TipoNo.DECISION, "Usar SQLite"),
            _aresta("sess-antes", "dec-1", TipoAresta.PRODUZ),
            _no("evi-1", TipoNo.EVIDENCE, "Teste passou"),
            _aresta("sess-antes", "evi-1", TipoAresta.PRODUZ),
            _no("sess-nova", TipoNo.SESSAO, "Sessao nova", status="ativa"),
            _aresta("proj-1", "sess-nova", TipoAresta.CONTEM),
        ],
    )
    return kernel


def _vista(kernel: WriteKernel, id_sessao: str = "sess-nova", id_projeto: str = "proj-1") -> tuple[str, ...]:
    """A vista montada sobre a projeção atual do kernel, com o Projeto do repositório como alvo."""
    return montar_vista_de_retomada(PedidoDeRetomada(view=kernel.obter_view(), id_sessao=id_sessao, id_projeto=id_projeto))


def test_vista_traz_onde_aprendizados_sessao_anterior_e_protocolo_nominal() -> None:
    """Numa saída só: onde a sessão mora, o que vale aqui, o que a anterior deixou e o que fazer."""
    kernel = _ambiente()
    _submeter(kernel, _aprendizado("apr-prom", "sess-antes", "dec-1", alcance="proj-1"))
    _submeter(kernel, _aprendizado("apr-local", "sess-antes", "evi-1"))

    vista = _vista(kernel)
    texto = "\n".join(vista)

    assert vista[0] == f"## {TITULO_DA_VISTA}"
    assert vista[1] == "Projeto meu-repo (proj-1) | Sessao sess-nova"
    assert texto.index("[apr-prom]") < texto.index("[apr-local]")
    assert "- [sess-antes] Sessao anterior" in texto
    assert "status concluida | 2 Aprendizado, 1 Decision, 1 Evidence" in texto
    assert "vigora: dec-1" in texto
    assert TITULO_DO_PROTOCOLO in texto
    assert "`ler_vista`" in texto
    assert TITULO_DA_SESSAO_RETOMADA not in texto


def test_a_vista_termina_no_mesmo_protocolo_do_aperto_de_mao_nominal() -> None:
    """T4l1.4: as linhas finais da vista sao, uma a uma, as que o servidor MCP declara em `instructions`."""
    from graphow.context.protocolo import montar_protocolo

    vista = _vista(_ambiente())

    assert vista[-len(montar_protocolo()):] == montar_protocolo()


def test_primeira_sessao_sem_aprendizados_diz_isso_edge_case() -> None:
    """Caso de borda: sem memória ainda, a vista diz por onde ela começa em vez de calar."""
    kernel = montar_kernel_em_memoria()
    _submeter(
        kernel,
        [
            _no("proj-1", TipoNo.PROJETO, "meu-repo"),
            _no("sess-nova", TipoNo.SESSAO, "Sessao nova"),
            _aresta("proj-1", "sess-nova", TipoAresta.CONTEM),
        ],
    )

    vista = _vista(kernel)

    assert SEM_APRENDIZADOS in vista
    assert SEM_SESSAO_ANTERIOR in vista


def test_sessao_anterior_so_com_telemetria_e_pulada_edge_case() -> None:
    """Caso de borda: dezessete sessões só tinham o Run; a vista mostra a anterior que deixou trabalho, e sem nenhuma, diz isso."""
    kernel = montar_kernel_em_memoria()
    _submeter(
        kernel,
        [
            _no("proj-1", TipoNo.PROJETO, "meu-repo"),
            _no("sess-vazia", TipoNo.SESSAO, "Sessao vazia", status="concluida"),
            _aresta("proj-1", "sess-vazia", TipoAresta.CONTEM),
            _no("sess-nova", TipoNo.SESSAO, "Sessao nova"),
            _aresta("proj-1", "sess-nova", TipoAresta.CONTEM),
        ],
    )

    vista = _vista(kernel)

    assert SEM_SESSAO_ANTERIOR in vista
    assert "sess-vazia" not in "\n".join(vista)


def test_sessao_por_condensar_e_apontada_com_a_ferramenta_que_atende_nominal() -> None:
    """T4f6: a sessão encerrada com trabalho e sem Note chega ao agente seguinte com o id e a ferramenta."""
    texto = "\n".join(_vista(_ambiente()))

    assert TITULO_DA_MEMORIA_POR_FAZER in texto
    assert "- condensar a sessao sess-antes (Sessao anterior): `condensar_sessao` grava a condensacao." in texto


def test_task_antiga_de_condensar_nao_muda_a_pendencia_edge_case() -> None:
    """Caso de borda: a Task que o motor abria e ninguém pegou fica no log; a pendência é a mesma, com ou sem ela."""
    kernel = _ambiente()
    antes = "\n".join(_vista(kernel))
    gravar_legado(
        kernel,
        [
            _no("task-condensar-x", TipoNo.TASK, "Condensar sessao", status="pendente", acao=ACAO_DE_CONDENSAR, id_alvo="sess-antes"),
            _aresta("sess-antes", "task-condensar-x", TipoAresta.PRODUZ),
        ],
    )

    texto = "\n".join(_vista(kernel))

    assert "- condensar a sessao sess-antes" in texto
    assert "task-condensar-x" not in texto
    assert texto.count("Task") == antes.count("Task")


def test_condensacao_escrita_aparece_no_lugar_do_pedido_nominal() -> None:
    """Escrita a Note de condensação, a vista abre por ela e não pede outra."""
    kernel = _ambiente()
    gravar_legado(
        kernel,
        [
            _no(
                "note-cond",
                TipoNo.NOTE,
                "Condensacao",
                acao=ACAO_DE_CONDENSACAO,
                id_alvo="sess-antes",
                corpo="Decidimos SQLite\n  porque o log e append-only.",
            ),
            _aresta("sess-antes", "note-cond", TipoAresta.PRODUZ),
        ],
    )

    texto = "\n".join(_vista(kernel))

    assert "condensacao [note-cond]: Decidimos SQLite porque o log e append-only." in texto
    assert "condensar a sessao sess-antes" not in texto
    assert TITULO_DA_MEMORIA_POR_FAZER not in texto


def test_sessao_retomada_mostra_o_proprio_trabalho_edge_case() -> None:
    """Caso de borda: o ambiente retoma uma sessão que já registrou; ela se apresenta a si mesma."""
    kernel = _ambiente()
    _submeter(kernel, [_no("evi-nova", TipoNo.EVIDENCE, "Achado desta sessao"), _aresta("sess-nova", "evi-nova", TipoAresta.PRODUZ)])

    vista = _vista(kernel)

    assert TITULO_DA_SESSAO_RETOMADA in vista
    assert "  status ativa | 1 Evidence" in vista


def test_excedente_de_aprendizados_e_anunciado_edge_case() -> None:
    """Caso de borda: a vista tem teto; o que não coube é contado, não escondido."""
    kernel = _ambiente()
    for numero in range(LIMITE_DE_APRENDIZADOS + 2):
        _submeter(kernel, _aprendizado(f"apr-{numero:02d}", "sess-antes", "evi-1"))

    vista = _vista(kernel)

    assert sum(1 for linha in vista if linha.startswith("- [apr-")) == LIMITE_DE_APRENDIZADOS
    assert any("e mais 2" in linha for linha in vista)


def test_projeto_inexistente_devolve_so_a_sessao_e_o_protocolo_edge_case() -> None:
    """Caso de borda: sem Projeto não há onde a memória morar; a vista diz o id da sessão e o protocolo, sem lixo."""
    kernel = _ambiente()

    texto = "\n".join(_vista(kernel, id_sessao="s", id_projeto="proj-fantasma"))

    assert "Sessao s" in texto and TITULO_DO_PROTOCOLO in texto
    assert "proj-fantasma" not in texto and "### Aprendizados aplicaveis" not in texto


def test_aprendizado_local_substituido_por_promovido_nao_volta_edge_case() -> None:
    """Caso de borda: o substituto promovido é o que vale; o antigo fica no grafo, fora da vista."""
    kernel = _ambiente()
    _submeter(kernel, _aprendizado("apr-velho", "sess-antes", "dec-1"))
    _submeter(kernel, _aprendizado("apr-novo", "sess-antes", "dec-1", alcance="proj-1"))
    _submeter(kernel, [_aresta("apr-novo", "apr-velho", TipoAresta.SUBSTITUI)])

    texto = "\n".join(_vista(kernel))

    assert "[apr-velho]" not in texto
    assert "[substitui apr-velho]" in texto


def test_alcance_por_consolidar_e_apontado_com_a_contagem_nominal() -> None:
    """T4f6: o Projeto com mais de 12 vigentes é pedido de consolidação, com a contagem e a ferramenta."""
    kernel = _ambiente()
    for numero in range(LIMITE_DE_VIGENTES_POR_ALCANCE + 1):
        _submeter(kernel, _aprendizado(f"apr-{numero:02d}", "sess-antes", "dec-1", alcance="proj-1"))

    texto = "\n".join(_vista(kernel))

    assert "- consolidar proj-1: 13 aprendizados vigentes, passa de 12; `registrar_aprendizado` com `substitui`" in texto


def test_task_antiga_de_consolidar_nao_esconde_o_pedido_edge_case() -> None:
    """Caso de borda: a Task antiga pendente não vira pendência nem tira o pedido calculado."""
    kernel = _ambiente()
    for numero in range(LIMITE_DE_VIGENTES_POR_ALCANCE + 1):
        _submeter(kernel, _aprendizado(f"apr-{numero:02d}", "sess-antes", "dec-1", alcance="proj-1"))
    gravar_legado(
        kernel,
        [
            _no("task-consolidar-x", TipoNo.TASK, "Consolidar aprendizados: meu-repo", status="pendente", acao=ACAO_DE_CONSOLIDAR, id_alvo="proj-1"),
            _aresta("sess-antes", "task-consolidar-x", TipoAresta.PRODUZ),
        ],
    )

    texto = "\n".join(_vista(kernel))

    assert "- consolidar proj-1: 13 aprendizados vigentes" in texto
    assert "task-consolidar-x" not in texto
    assert "1 Task" not in texto


def test_protocolo_da_retomada_ignora_a_governanca_do_projeto_edge_case() -> None:
    """T4j3.2: a propriedade `governanca` de um Projeto antigo fica no grafo e o protocolo do hook nao a diz."""
    kernel = _ambiente()
    _submeter(
        kernel,
        [
            ItemPatch(
                op=OperacaoPatch.ADD,
                path="/nos/proj-2",
                value={
                    "id": "proj-2",
                    "tipo": "Projeto",
                    "rotulo": "outro-repo",
                    "propriedades": {"governanca": {"preset": "arbitragem_maxima"}},
                },
            ),
            _no("sess-2", TipoNo.SESSAO, "Sessao 2", status="ativa"),
            _aresta("proj-2", "sess-2", TipoAresta.CONTEM),
        ],
    )

    antiga = "\n".join(_vista(kernel, id_sessao="sess-2", id_projeto="proj-2"))
    padrao = "\n".join(_vista(kernel))

    assert "Nao edite o banco por fora" in antiga
    assert "Governanca" not in antiga and "arbitro" not in antiga
    assert "Governanca" not in padrao and "arbitro" not in padrao


def test_repositorio_sem_aprendizado_nao_recebe_o_de_outro_projeto_que_cita_harness_nominal() -> None:
    """T4p1.4: descricao fixa do Setor Memoria nao puxa aprendizado de outro Projeto que cita 'harness'."""
    kernel = montar_kernel_em_memoria()
    gravar_legado(
        kernel,
        [
            _no("proj-1", TipoNo.PROJETO, "meu-repo"),
            _no("setor-1", TipoNo.SETOR, "Memoria", descricao=DESCRICAO_DO_SETOR_DE_MEMORIA),
            _aresta("proj-1", "setor-1", TipoAresta.CONTEM),
            _no("sess-nova", TipoNo.SESSAO, "Sessao nova"),
            _aresta("setor-1", "sess-nova", TipoAresta.CONTEM),
            _no("proj-2", TipoNo.PROJETO, "outro-repo"),
            _no("setor-2", TipoNo.SETOR, "Memoria", descricao=DESCRICAO_DO_SETOR_DE_MEMORIA),
            _aresta("proj-2", "setor-2", TipoAresta.CONTEM),
            _no("sess-2", TipoNo.SESSAO, "Sessao 2", status="concluida"),
            _aresta("setor-2", "sess-2", TipoAresta.CONTEM),
            _no("evi-2", TipoNo.EVIDENCE, "Medicao"),
            _aresta("sess-2", "evi-2", TipoAresta.PRODUZ),
            _no("apr-harness", TipoNo.APRENDIZADO, "O harness de validacao mede o modelo"),
            _aresta("sess-2", "apr-harness", TipoAresta.PRODUZ),
            _aresta("apr-harness", "evi-2", TipoAresta.DERIVA_DE),
            _aresta("apr-harness", "setor-2", TipoAresta.VALE_PARA),
        ],
    )

    vista = _vista(kernel)

    assert SEM_APRENDIZADOS in vista
    assert "apr-harness" not in "\n".join(vista)


def test_retomada_compara_so_o_rotulo_sem_a_descricao_fixa_do_setor_nominal() -> None:
    """A vista de retomada compara apenas o rotulo do Setor, não a descricao fixa.

    O outro Setor mora em outro Projeto: o promovido a um Setor vale para o Projeto dele (T4o1), e dentro do mesmo
    Projeto o aprendizado chegaria por herança, não pela descrição.
    """
    kernel = montar_kernel_em_memoria()
    gravar_legado(
        kernel,
        [
            _no("proj-1", TipoNo.PROJETO, "meu-repo"),
            _no("setor-1", TipoNo.SETOR, "Memoria", descricao=DESCRICAO_DO_SETOR_DE_MEMORIA),
            _aresta("proj-1", "setor-1", TipoAresta.CONTEM),
            _no("sess-nova", TipoNo.SESSAO, "Sessao nova"),
            _aresta("setor-1", "sess-nova", TipoAresta.CONTEM),
            _no("proj-2", TipoNo.PROJETO, "outro-repo"),
            _no("setor-outro", TipoNo.SETOR, "Outro"),
            _aresta("proj-2", "setor-outro", TipoAresta.CONTEM),
            _no("sess-outro", TipoNo.SESSAO, "Sessao outro", status="concluida"),
            _aresta("setor-outro", "sess-outro", TipoAresta.CONTEM),
            _no("evi-1", TipoNo.EVIDENCE, "Medicao"),
            _aresta("sess-outro", "evi-1", TipoAresta.PRODUZ),
            _no("apr-desc", TipoNo.APRENDIZADO, "O harness cria o ambiente padrao"),
            _aresta("sess-outro", "apr-desc", TipoAresta.PRODUZ),
            _aresta("apr-desc", "evi-1", TipoAresta.DERIVA_DE),
            _aresta("apr-desc", "setor-outro", TipoAresta.VALE_PARA),
        ],
    )

    vista = _vista(kernel)

    assert SEM_APRENDIZADOS in vista
    assert "apr-desc" not in "\n".join(vista)


def _modo(kernel: WriteKernel, modo: str) -> None:
    """Grava o modo do Projeto, como o humano o escreve."""
    _submeter(kernel, [ItemPatch(op=OperacaoPatch.REPLACE, path="/nos/proj-1/propriedades/modo", value=modo)])


def test_o_que_espera_promocao_e_listado_com_a_regra_do_modo_autonomo_nominal() -> None:
    """T4o3.4 do cartão: no autônomo, cada aprendizado por promover vem com o id, e a regra diz que outra sessão promove."""
    kernel = _ambiente()
    _modo(kernel, "autonomo")
    _submeter(kernel, _aprendizado("apr-1", "sess-antes", "dec-1"))
    _submeter(kernel, _aprendizado("apr-2", "sess-antes", "dec-1"))
    _submeter(kernel, _aprendizado("apr-ja", "sess-antes", "dec-1", alcance="proj-1"))

    vista = _vista(kernel)

    indice = vista.index(TITULO_DOS_APRENDIZADOS_POR_PROMOVER)
    regra = vista[indice + 1]
    assert regra.startswith("Regra: modo autonomo") and "outra sessao promove" in regra and "`promover_aprendizado`" in regra
    assert [linha for linha in vista[indice + 2 :] if linha.startswith("- aguarda promocao")][:2] == [
        "- aguarda promocao [apr-2] Licao apr-2",
        "- aguarda promocao [apr-1] Licao apr-1",
    ]
    assert not any("aguarda promocao [apr-ja]" in linha for linha in vista)


def test_no_supervisionado_a_regra_manda_para_a_tela_de_memoria_nominal() -> None:
    """T4o3.5 do cartão: o Projeto sem modo é supervisionado, e a regra diz que o dono promove na tela."""
    kernel = _ambiente()
    _submeter(kernel, _aprendizado("apr-1", "sess-antes", "dec-1"))

    vista = _vista(kernel)

    regra = vista[vista.index(TITULO_DOS_APRENDIZADOS_POR_PROMOVER) + 1]
    assert regra.startswith("Regra: modo supervisionado") and "tela de Memoria" in regra
    assert "- aguarda promocao [apr-1] Licao apr-1" in vista


def test_sem_aprendizado_por_promover_a_secao_nao_aparece_edge_case() -> None:
    """Caso de borda: o promovido não espera, e sem nenhum a vista não abre a seção."""
    kernel = _ambiente()
    _submeter(kernel, _aprendizado("apr-ja", "sess-antes", "dec-1", alcance="proj-1"))

    assert TITULO_DOS_APRENDIZADOS_POR_PROMOVER not in _vista(kernel)


def test_o_excedente_da_promocao_e_contado_edge_case() -> None:
    """Caso de borda: a lista tem teto, e o que não coube vira a linha que diz quantos faltam."""
    kernel = _ambiente()
    for numero in range(LIMITE_DE_PENDENCIAS + 3):
        _submeter(kernel, _aprendizado(f"apr-{numero:02d}", "sess-antes", "dec-1"))

    vista = _vista(kernel)

    indice = vista.index(TITULO_DOS_APRENDIZADOS_POR_PROMOVER)
    trecho = vista[indice : indice + LIMITE_DE_PENDENCIAS + 4]
    assert sum(1 for linha in trecho if linha.startswith("- aguarda promocao")) == LIMITE_DE_PENDENCIAS
    assert any("e mais 3" in linha for linha in trecho)


def test_o_retirado_na_verificacao_nao_e_listado_como_por_promover_edge_case() -> None:
    """T5o1.3: o SessionStart nao oferece para promover a proposta que a conferencia retirou."""
    kernel = _ambiente()
    _submeter(kernel, _aprendizado("apr-falso", "sess-antes", "dec-1"))
    _submeter(kernel, [ItemPatch(op=OperacaoPatch.ADD, path="/nos/apr-falso/propriedades/retirado_na_verificacao", value=2)])
    _submeter(kernel, _aprendizado("apr-vale", "sess-antes", "dec-1"))

    vista = _vista(kernel)

    assert "- aguarda promocao [apr-vale] Licao apr-vale" in vista
    assert not any("apr-falso" in linha and "aguarda promocao" in linha for linha in vista)
