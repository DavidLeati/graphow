"""T4g1.4 e as bordas do `definir_goal`: a decisão que substitui, o Goal que se atualiza, o que é recusado e o que é só do humano."""

from pathlib import Path

import pytest

from graphow.core.types import TipoAresta
from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.mcp.identidade_sessao import IdentidadeSessaoMCP
from graphow.mcp.server import GraphowMCPServer
from graphow.orquestrador.spec_do_goal import montar_spec_do_goal

from tests.mcp.apoio_goal_do_gerente import argumentos_do_goal, servidor_do_humano
from tests.orquestrador.apoio_laco import Bancada, montar_bancada, roteiro_completo


@pytest.fixture
def goal_definido(tmp_path: Path) -> tuple[Bancada, GraphowMCPServer, str]:
    """Um Goal `goal-soma` definido pelo servidor do humano, sem laço."""
    bancada = montar_bancada(tmp_path, roteiro_completo())
    servidor = servidor_do_humano(bancada.kernel)
    return bancada, servidor, servidor.executar_ferramenta("definir_goal", argumentos_do_goal(str(bancada.repositorio)))["id_goal"]


def test_registrar_decisao_com_substitui_grava_a_aresta_e_a_substituida_sai_da_spec_nominal(
    goal_definido: tuple[Bancada, GraphowMCPServer, str],
) -> None:
    """T4g1.4: a Decision nova substitui a antiga: aresta `substitui` da nova para a antiga, e a spec traz só a vigente."""
    bancada, servidor, id_goal = goal_definido

    resposta = servidor.executar_ferramenta(
        "registrar_decisao",
        {"id_goal": id_goal, "texto": "pytest puro, sem plugins", "motivo": "o time pediu", "substitui": "dec-soma-1"},
    )

    assert resposta["sucesso"] is True, resposta
    view = bancada.kernel.obter_view()
    substituicoes = view.obter_arestas_entrada("dec-soma-1", TipoAresta.SUBSTITUI)
    assert [(aresta.origem_id, aresta.destino_id) for aresta in substituicoes] == [(resposta["id_decisao"], "dec-soma-1")]
    contidas = [aresta.origem_id for aresta in view.obter_arestas_entrada(resposta["id_decisao"], TipoAresta.CONTEM)]
    assert contidas == [id_goal]
    texto = montar_spec_do_goal(view, id_goal).texto
    assert "pytest puro, sem plugins Motivo: o time pediu" in texto and "so a biblioteca padrao" not in texto


def test_registrar_restricao_entra_na_secao_de_restricoes_da_spec_nominal(goal_definido: tuple[Bancada, GraphowMCPServer, str]) -> None:
    """A Decision `tipo: restricao` pende só do Goal e aparece em Restricoes, sem código D."""
    bancada, servidor, id_goal = goal_definido

    resposta = servidor.executar_ferramenta(
        "registrar_decisao", {"id_goal": id_goal, "texto": "sem rede nos testes", "motivo": "CI isolado", "tipo": "restricao"}
    )

    view = bancada.kernel.obter_view()
    assert resposta["sucesso"] is True and not view.obter_arestas_saida(resposta["id_decisao"], TipoAresta.ORIENTA)
    spec = montar_spec_do_goal(view, id_goal)
    assert "- sem rede nos testes" in spec.texto and spec.fixados.decisoes == ("D1",)


@pytest.mark.parametrize(
    ("argumentos", "campo"),
    [
        ({"id_goal": "goal-nao-existe", "texto": "t", "motivo": "m"}, "id_goal"),
        ({"id_goal": "goal-soma", "texto": "t", "motivo": "m", "substitui": "crit-soma-1"}, "substitui"),
        ({"id_goal": "goal-soma", "texto": "t", "motivo": "m", "substitui": "nao-existe"}, "substitui"),
    ],
)
def test_registrar_decisao_recusa_goal_ou_substituida_que_nao_servem_edge_case(
    goal_definido: tuple[Bancada, GraphowMCPServer, str], argumentos: dict[str, str], campo: str
) -> None:
    """O Goal que não existe e a substituída que não é Decision do Goal voltam recusados com o campo."""
    _, servidor, _ = goal_definido

    resposta = servidor.executar_ferramenta("registrar_decisao", argumentos)

    assert resposta["sucesso"] is False and f"campo={campo}" in resposta["erro"], resposta


def test_definir_goal_atualiza_titulo_reescreve_criterio_e_acrescenta_o_novo_antes_do_plano_nominal(
    goal_definido: tuple[Bancada, GraphowMCPServer, str],
) -> None:
    """Com `id_goal`: o título e as propriedades mudam, o critério de código que existe é reescrito e o de código novo nasce."""
    bancada, servidor, id_goal = goal_definido

    resposta = servidor.executar_ferramenta(
        "definir_goal",
        {
            "id_goal": id_goal,
            "titulo": "Somar inteiros",
            "em_aberto": "negativos entram: sim",
            "criterios": [
                {"codigo": "C2", "texto": "o README mostra somar(2, 3)", "verificacao": "checagem"},
                {"codigo": "C3", "texto": "somar(-1, 1) devolve 0", "verificacao": "teste"},
            ],
            "decisoes": [{"texto": "sem numpy", "motivo": "peso", "tipo": "decisao"}],
        },
    )

    assert resposta["sucesso"] is True and resposta["ids_criterios"] == ["crit-soma-3"], resposta
    view = bancada.kernel.obter_view()
    goal = view.obter_no(id_goal)
    assert goal is not None and goal.rotulo == "Somar inteiros" and goal.obter_propriedade("em_aberto") == "negativos entram: sim"
    texto = montar_spec_do_goal(view, id_goal).texto
    assert "- C2 (crit-soma-2, checagem): o README mostra somar(2, 3)" in texto
    assert "- C3 (crit-soma-3, teste): somar(-1, 1) devolve 0" in texto and "- D2 (dec-soma-3): sem numpy" in texto


def test_definir_goal_com_o_mesmo_slug_cria_outro_goal_no_mesmo_projeto_nominal(
    goal_definido: tuple[Bancada, GraphowMCPServer, str],
) -> None:
    """O segundo Goal do repositório (título diferente, mesmo slug) leva o primeiro sufixo livre e pende do mesmo Projeto, que não é criado de novo."""
    bancada, servidor, _ = goal_definido

    segundo = servidor.executar_ferramenta("definir_goal", argumentos_do_goal(str(bancada.repositorio), titulo="Soma!"))

    assert segundo["sucesso"] is True and segundo["id_goal"] == "goal-soma-2" and segundo["id_projeto"] == "proj-brinquedo"
    view = bancada.kernel.obter_view()
    assert [aresta.destino_id for aresta in view.obter_arestas_saida("proj-brinquedo", TipoAresta.CONTEM)] == ["goal-soma", "goal-soma-2"]
    assert view.contem_no("crit-soma-2-1") and view.contem_no("dec-soma-2-2")


@pytest.mark.parametrize(
    ("campos", "campo"),
    [
        ({"repositorio": "pasta/que/nao/existe"}, "repositorio"),
        ({"titulo": ""}, "titulo"),
        ({"criterios": []}, "criterios"),
        ({"criterios": [{"codigo": "C1", "texto": "a", "verificacao": "teste"}, {"codigo": "c1", "texto": "b", "verificacao": "teste"}]}, "criterios[1].codigo"),
        ({"criterios": [{"codigo": "criterio-1", "texto": "a", "verificacao": "teste"}]}, "criterios[0].codigo"),
    ],
)
def test_definir_goal_recusa_o_que_nao_da_para_gravar_e_nao_grava_nada_edge_case(
    tmp_path: Path, campos: dict[str, object], campo: str
) -> None:
    """Repositório que não existe, título ou critérios vazios e código repetido ou fora de `C<n>`: recusa nomeada, grafo intacto."""
    bancada = montar_bancada(tmp_path, roteiro_completo())

    resposta = servidor_do_humano(bancada.kernel).executar_ferramenta("definir_goal", {**argumentos_do_goal(str(bancada.repositorio)), **campos})

    assert resposta["sucesso"] is False and campo in resposta["erro"], resposta
    assert bancada.kernel.obter_view().listar_todos_os_nos() == ()


def test_atualizar_exige_so_o_id_e_recusa_o_repositorio_edge_case(goal_definido: tuple[Bancada, GraphowMCPServer, str]) -> None:
    """Com `id_goal`, o `repositorio` não vale (o Goal já tem o Projeto), e o Goal que não existe é recusado."""
    bancada, servidor, id_goal = goal_definido

    com_repositorio = servidor.executar_ferramenta("definir_goal", {"id_goal": id_goal, "repositorio": str(bancada.repositorio)})
    inexistente = servidor.executar_ferramenta("definir_goal", {"id_goal": "goal-nao-existe", "titulo": "x"})

    assert com_repositorio["sucesso"] is False and "campo=repositorio" in com_repositorio["erro"]
    assert inexistente["sucesso"] is False and "campo=id_goal" in inexistente["erro"]


@pytest.mark.parametrize("papel", ["planejador", "executor", "revisor", "arbitro"])
@pytest.mark.parametrize("ferramenta", ["definir_goal", "registrar_decisao", "aprovar_plano"])
def test_so_o_humano_define_o_goal_registra_a_decisao_e_aprova_o_plano_edge_case(ferramenta: str, papel: str) -> None:
    """O gerente grava como o humano, e o portão do plano é do humano: o papel de agente é recusado antes de qualquer escrita."""
    servidor = GraphowMCPServer(montar_kernel_em_memoria(), IdentidadeSessaoMCP.criar("agente", papel))
    argumentos = {"definir_goal": {"id_goal": "g"}, "registrar_decisao": {"id_goal": "g", "texto": "t", "motivo": "m"}, "aprovar_plano": {"id_goal": "g"}}

    resposta = servidor.executar_ferramenta(ferramenta, argumentos[ferramenta])

    assert resposta["sucesso"] is False and "exige uma sessao humana" in resposta["erro"]
