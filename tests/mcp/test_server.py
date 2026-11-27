"""Testes unitários para o GraphowMCPServer e a identidade fixada por sessão."""

from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.kernel.write_kernel import WriteKernel
from graphow.mcp.identidade_sessao import IdentidadeSessaoMCP
from graphow.mcp.server import GraphowMCPServer
from graphow.storage.in_memory_store import InMemoryEventStore


def _construir_servidor(papel: str = "humano", autor: str = "david") -> tuple[GraphowMCPServer, WriteKernel]:
    """Cria um servidor MCP vazio sob a identidade informada."""
    kernel = WriteKernel(InMemoryEventStore())
    identidade = IdentidadeSessaoMCP.criar(autor, papel)
    return GraphowMCPServer(kernel, identidade), kernel


def _configurar_servidor_com_dados(papel: str = "humano") -> tuple[GraphowMCPServer, WriteKernel]:
    """Inicializa kernel, dados básicos e servidor MCP sob a identidade informada."""
    servidor, kernel = _construir_servidor(papel)
    kernel.submeter_patch(
        PropostaPatch.criar(
            DadosPropostaPatch(
                "david",
                PapelAutor.HUMANO,
                [
                    ItemPatch(
                        op=OperacaoPatch.ADD,
                        path="/nos/proj-1",
                        value={"id": "proj-1", "tipo": TipoNo.PROJETO.value, "rotulo": "Projeto 1"},
                    ),
                    ItemPatch(
                        op=OperacaoPatch.ADD,
                        path="/nos/setor-1",
                        value={"id": "setor-1", "tipo": TipoNo.SETOR.value, "rotulo": "Setor 1"},
                    ),
                    ItemPatch(
                        op=OperacaoPatch.ADD,
                        path="/arestas/e-contem-setor",
                        value={
                            "id": "e-contem-setor",
                            "origem_id": "proj-1",
                            "destino_id": "setor-1",
                            "tipo": TipoAresta.CONTEM.value,
                        },
                    ),
                    ItemPatch(
                        op=OperacaoPatch.ADD,
                        path="/nos/sess-1",
                        value={"id": "sess-1", "tipo": TipoNo.SESSAO.value, "rotulo": "Sessao 1"},
                    ),
                    ItemPatch(
                        op=OperacaoPatch.ADD,
                        path="/arestas/e-contem-sessao",
                        value={
                            "id": "e-contem-sessao",
                            "origem_id": "setor-1",
                            "destino_id": "sess-1",
                            "tipo": TipoAresta.CONTEM.value,
                        },
                    ),
                    ItemPatch(
                        op=OperacaoPatch.ADD,
                        path="/nos/t1",
                        value={"id": "t1", "tipo": TipoNo.TASK.value, "rotulo": "Desenvolver MCP"},
                    ),
                    ItemPatch(
                        op=OperacaoPatch.ADD,
                        path="/arestas/e1",
                        value={
                            "id": "e1",
                            "origem_id": "sess-1",
                            "destino_id": "t1",
                            "tipo": TipoAresta.PRODUZ.value,
                        },
                    ),
                ],
            )
        )
    )
    return servidor, kernel


def test_mcp_ferramentas_de_escopo_governado_sao_desconhecidas_edge_case() -> None:
    """T4e2.3: responder_desvio nao existe na listagem nem na execucao. (O aprovar_plano voltou na T4g1, como o portao do plano do orquestrador.)"""
    servidor, _ = _configurar_servidor_com_dados("humano")
    nomes = {ferramenta["name"] for ferramenta in servidor.listar_ferramentas()}
    assert "responder_desvio" not in nomes
    resposta = servidor.executar_ferramenta("responder_desvio", {"id_goal": "g1", "resposta": "ok"})
    assert resposta["sucesso"] is False
    assert "Ferramenta desconhecida" in resposta["erro"]


def test_mcp_schemas_nao_expoem_campo_papel_nominal() -> None:
    """O papel deixou de ser argumento: nenhum schema pode voltar a anunciá-lo."""
    servidor, _ = _configurar_servidor_com_dados()
    for ferramenta in servidor.listar_ferramentas():
        propriedades = ferramenta["inputSchema"]["properties"]
        assert "papel" not in propriedades, ferramenta["name"]


def test_mcp_ler_vista_e_expandir_no_nominal() -> None:
    """Testa execução de ler_vista e expandir_no."""
    servidor, _ = _configurar_servidor_com_dados()

    resultado_vista = servidor.executar_ferramenta("ler_vista", {"id_alvo": "t1", "orcamento_tokens": 1000})
    assert resultado_vista["sucesso"] is True
    assert "Desenvolver MCP" in resultado_vista["conteudo"]

    resultado_expansao = servidor.executar_ferramenta("expandir_no", {"id_no": "t1"})
    assert resultado_expansao["sucesso"] is True
    assert resultado_expansao["detalhes"]["id"] == "t1"
    assert len(resultado_expansao["detalhes"]["arestas_entrada"]) == 1


def test_mcp_recusa_papel_declarado_pelo_agente_edge_case() -> None:
    """Caso de borda: declarar 'papel' na chamada é recusado, nunca silenciosamente aceito."""
    servidor, _ = _configurar_servidor_com_dados()
    resultado = servidor.executar_ferramenta("ler_vista", {"id_alvo": "t1", "papel": "humano"})
    assert resultado["sucesso"] is False
    assert "'papel' nao e aceito" in resultado["erro"]


def test_mcp_ferramenta_desconhecida_e_erro_tratado_edge_case() -> None:
    """Caso de borda: ferramenta inexistente ou alvo inválido retorna erro estruturado."""
    servidor, _ = _configurar_servidor_com_dados()
    desconhecida = servidor.executar_ferramenta("ferramenta_fantasma", {})
    assert desconhecida["sucesso"] is False
    assert "Ferramenta desconhecida" in desconhecida["erro"]

    alvo_invalido = servidor.executar_ferramenta("ler_vista", {"id_alvo": "alvo_inexistente"})
    assert alvo_invalido["sucesso"] is False
    assert "ERRO" in alvo_invalido["erro"]


def test_buscar_devolve_a_posicao_de_cada_no_no_log_nominal() -> None:
    """Sem a sequência, o agente recebia um conjunto sem ordem: nada dizia o que veio antes."""
    servidor, _ = _configurar_servidor_com_dados()

    resultado = servidor.executar_ferramenta("buscar", {"termo": "MCP"})

    assert resultado["total"] >= 1
    assert all(item["seq_criacao"] > 0 for item in resultado["resultados"])


def test_mcp_argumento_obrigatorio_ausente_edge_case() -> None:
    """Caso de borda: argumento obrigatório ausente vira recusa nomeada, não exceção crua."""
    servidor, _ = _configurar_servidor_com_dados()

    resultado = servidor.executar_ferramenta("responder_questao", {})

    assert resultado["sucesso"] is False
    assert "id_questao" in resultado["erro"]


def test_mcp_responder_questao_destrava_o_que_ela_bloqueia_nominal() -> None:
    """O humano responde a Question e quem ela bloqueava deixa de estar bloqueado."""
    servidor, kernel = _configurar_servidor_com_dados()
    operacoes = [
        ItemPatch(op=OperacaoPatch.ADD, path="/nos/q1", value={"id": "q1", "tipo": TipoNo.QUESTION.value, "rotulo": "Qual formato?", "propriedades": {"status": "aberta"}}),
        ItemPatch(op=OperacaoPatch.ADD, path="/arestas/e-prod-q1", value={"id": "e-prod-q1", "origem_id": "sess-1", "destino_id": "q1", "tipo": TipoAresta.PRODUZ.value}),
        ItemPatch(op=OperacaoPatch.ADD, path="/arestas/e-bloq-q1", value={"id": "e-bloq-q1", "origem_id": "q1", "destino_id": "t1", "tipo": TipoAresta.BLOQUEIA.value}),
    ]
    dados = DadosPropostaPatch("david", PapelAutor.HUMANO, operacoes, "duvida")
    assert kernel.submeter_patch(PropostaPatch.criar(dados)).sucesso
    assert kernel.obter_view("main").esta_bloqueada("t1") is True

    resposta = servidor.executar_ferramenta("responder_questao", {"id_questao": "q1", "resposta": "Usar JSON puro"})

    assert resposta["sucesso"] is True, resposta
    assert kernel.obter_view("main").esta_bloqueada("t1") is False
    assert kernel.obter_view("main").obter_no("q1").obter_propriedade("respondida_por") == "david"
