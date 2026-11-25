"""T4g1.3 e T4g1.5: o schema das oito ferramentas é completo, o servidor recusa o argumento errado nomeando o campo, e as definições cabem em 6.000 bytes."""

import json
from typing import Any

import pytest

from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.mcp.definicoes_do_gerente_e_do_humano import DEFINICOES_DO_GERENTE_E_DO_HUMANO, NOMES_DAS_OITO
from graphow.mcp.server import GraphowMCPServer

from tests.mcp.apoio_goal_do_gerente import servidor_do_humano

OITO: set[str] = {"ler_vista", "expandir_no", "buscar", "responder_questao", "definir_goal", "registrar_decisao", "questoes", "aprovar_plano"}
LIMITE_DAS_OITO_BYTES: int = 6000
CRITERIO_OK: dict[str, str] = {"codigo": "C1", "texto": "t", "verificacao": "teste"}

# (ferramenta, argumentos, campo que a recusa tem de nomear)
DESCONHECIDOS: list[tuple[str, dict[str, Any], str]] = [
    ("ler_vista", {"id_alvo": "x", "perspectiva": "executor"}, "perspectiva"),
    ("expandir_no", {"id_no": "x", "id": "y"}, "id"),
    ("buscar", {"termo": "a", "termos": "b"}, "termos"),
    ("responder_questao", {"id_questao": "q", "resposta": "r", "respondida_por": "x"}, "respondida_por"),
    ("definir_goal", {"repositorio": "x", "criterio": [CRITERIO_OK]}, "criterio"),
    ("registrar_decisao", {"id_goal": "g", "texto": "t", "motivo": "m", "origem": "x"}, "origem"),
    ("questoes", {"id_goal": "g", "goal": "x"}, "goal"),
    ("aprovar_plano", {"id_goal": "g", "goal": "x"}, "goal"),
    ("definir_goal", {"repositorio": "x", "criterios": [{**CRITERIO_OK, "extra": 1}]}, "extra"),
    ("definir_goal", {"repositorio": "x", "decisoes": [{"texto": "t", "motivo": "m", "origem": "x"}]}, "origem"),
]
AUSENTES: list[tuple[str, dict[str, Any], str]] = [
    ("ler_vista", {}, "id_alvo"),
    ("expandir_no", {}, "id_no"),
    ("buscar", {}, "termo"),
    ("responder_questao", {"id_questao": "q"}, "resposta"),
    ("definir_goal", {}, "repositorio"),
    ("registrar_decisao", {"id_goal": "g", "texto": "t"}, "motivo"),
    ("questoes", {}, "id_goal"),
    ("aprovar_plano", {}, "id_goal"),
    ("definir_goal", {"repositorio": "x", "criterios": [{"codigo": "C1", "texto": "t"}]}, "verificacao"),
    ("definir_goal", {"repositorio": "x", "decisoes": [{"texto": "t"}]}, "motivo"),
]
TIPOS_ERRADOS: list[tuple[str, dict[str, Any], str]] = [
    ("ler_vista", {"id_alvo": "x", "orcamento_tokens": "mil"}, "orcamento_tokens"),
    ("expandir_no", {"id_no": 5}, "id_no"),
    ("buscar", {"termo": "a", "limite": "muitos"}, "limite"),
    ("responder_questao", {"id_questao": "q", "resposta": 5}, "resposta"),
    ("definir_goal", {"repositorio": "x", "criterios": "C1"}, "criterios"),
    ("registrar_decisao", {"id_goal": "g", "texto": 5, "motivo": "m"}, "texto"),
    ("questoes", {"id_goal": "g", "aguardar_segundos": "logo"}, "aguardar_segundos"),
    ("aprovar_plano", {"id_goal": 5}, "id_goal"),
    ("definir_goal", {"repositorio": "x", "criterios": [{**CRITERIO_OK, "verificacao": "manual"}]}, "verificacao"),
    ("definir_goal", {"repositorio": "x", "decisoes": [{"texto": "t", "motivo": "m", "tipo": "opiniao"}]}, "tipo"),
]


def _servidor() -> GraphowMCPServer:
    """O servidor do humano sobre um kernel vazio: a recusa do schema vem antes de qualquer leitura do grafo."""
    return servidor_do_humano(montar_kernel_em_memoria())


def _objetos_do_schema(esquema: dict[str, Any], caminho: str) -> list[tuple[str, dict[str, Any]]]:
    """Cada objeto do schema, o de dentro das listas inclusive, com o caminho dele."""
    achados = [(caminho, esquema)] if esquema.get("type") == "object" else []
    for nome, propriedade in esquema.get("properties", {}).items():
        achados += _objetos_do_schema(propriedade, f"{caminho}.{nome}")
        if isinstance(propriedade.get("items"), dict):
            achados += _objetos_do_schema(propriedade["items"], f"{caminho}.{nome}[]")
    return achados


def test_as_oito_sao_as_do_gerente_e_do_humano_nominal() -> None:
    """T4g1.3: as oito têm o nome certo e estão na listagem do servidor."""
    assert {d["name"] for d in DEFINICOES_DO_GERENTE_E_DO_HUMANO} == OITO == NOMES_DAS_OITO
    listadas = {ferramenta["name"] for ferramenta in _servidor().listar_ferramentas()}
    assert OITO <= listadas


@pytest.mark.parametrize("definicao", DEFINICOES_DO_GERENTE_E_DO_HUMANO, ids=lambda definicao: definicao["name"])
def test_todo_schema_e_fechado_e_descreve_cada_propriedade_nominal(definicao: dict[str, Any]) -> None:
    """T4g1.3: `additionalProperties: false`, tipo e descrição em cada propriedade, também nos itens das listas."""
    assert definicao["description"].strip()
    for caminho, objeto in _objetos_do_schema(definicao["inputSchema"], definicao["name"]):
        assert objeto.get("additionalProperties") is False, caminho
        assert set(objeto["required"]) <= set(objeto["properties"]), caminho
        for nome, propriedade in objeto["properties"].items():
            assert propriedade.get("type") and propriedade.get("description", "").strip(), f"{caminho}.{nome}"
            if propriedade["type"] == "array":
                assert propriedade["items"].get("type"), f"{caminho}.{nome}[]"
            if "enum" in propriedade:
                assert propriedade["enum"], f"{caminho}.{nome}"


@pytest.mark.parametrize(("ferramenta", "argumentos", "campo"), DESCONHECIDOS, ids=lambda valor: str(valor)[:24])
def test_campo_desconhecido_e_recusado_com_o_nome_e_os_aceitos_edge_case(ferramenta: str, argumentos: dict[str, Any], campo: str) -> None:
    """T4g1.3: `origem` no lugar de `origem_id`, `criterio` no lugar de `criterios`: a recusa nomeia o campo e lista os aceitos."""
    resposta = _servidor().executar_ferramenta(ferramenta, argumentos)

    assert resposta["sucesso"] is False
    assert f"campo nao previsto '{campo}'" in resposta["erro"] and "aceitos:" in resposta["erro"], resposta["erro"]


@pytest.mark.parametrize(("ferramenta", "argumentos", "campo"), AUSENTES, ids=lambda valor: str(valor)[:24])
def test_obrigatorio_ausente_e_recusado_com_o_nome_edge_case(ferramenta: str, argumentos: dict[str, Any], campo: str) -> None:
    """T4g1.3: o campo obrigatório que falta volta nomeado."""
    resposta = _servidor().executar_ferramenta(ferramenta, argumentos)

    assert resposta["sucesso"] is False
    assert campo in resposta["erro"], resposta["erro"]


@pytest.mark.parametrize(("ferramenta", "argumentos", "campo"), TIPOS_ERRADOS, ids=lambda valor: str(valor)[:24])
def test_tipo_errado_e_recusado_com_o_nome_edge_case(ferramenta: str, argumentos: dict[str, Any], campo: str) -> None:
    """T4g1.3: o valor de tipo errado (ou fora do enum) volta com o nome do campo."""
    resposta = _servidor().executar_ferramenta(ferramenta, argumentos)

    assert resposta["sucesso"] is False
    assert campo in resposta["erro"], resposta["erro"]


def test_as_oito_definicoes_somam_menos_de_6000_bytes_nominal() -> None:
    """T4g1.5: as oito, serializadas (com `ensure_ascii`, o pior caso), somam menos de 6.000 bytes."""
    tamanho = len(json.dumps(DEFINICOES_DO_GERENTE_E_DO_HUMANO).encode("utf-8"))

    assert tamanho < LIMITE_DAS_OITO_BYTES, tamanho


def test_a_ferramenta_antiga_segue_sem_conferir_o_schema_edge_case() -> None:
    """As ferramentas que a T4g2 apaga não mudam: o campo a mais não é recusado pelo schema (a falha, se houver, é a do manipulador)."""
    antiga = _servidor().executar_ferramenta("concluir_tarefa", {"id_task": "nao-existe", "campo_a_mais": 1})

    assert "campo nao previsto" not in str(antiga.get("erro", ""))
