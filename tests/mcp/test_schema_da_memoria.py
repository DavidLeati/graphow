"""T4o2.6 e T4o3.7: nas ferramentas de registro, de condensacao e de promocao, o campo desconhecido, o obrigatorio ausente e o tipo errado voltam recusados com o nome do campo."""

from typing import Any

import pytest

from graphow.mcp.definicoes_da_memoria import DEFINICOES_DA_MEMORIA

from tests.mcp.apoio_memoria_da_sessao import EVIDENCIA_DE_ARQUIVO, banco_vazio, total_de_nos
from tests.mcp.test_schema_das_oito import _objetos_do_schema

BASE_DA_EVIDENCIA: dict[str, Any] = {"id_sessao": "s", "repositorio": ".", **EVIDENCIA_DE_ARQUIVO}
BASE_DO_APRENDIZADO: dict[str, Any] = {"id_sessao": "s", "repositorio": ".", "afirmacao": "a", "como_aplicar": "c", "origens": ["x"]}
BASE_DA_DECISAO: dict[str, Any] = {"id_sessao": "s", "repositorio": ".", "texto": "t", "motivo": "m"}
BASE_DA_CONDENSACAO: dict[str, Any] = {"id_sessao": "s", "corpo": "c", "origens": ["x"]}
BASE_DA_PROMOCAO: dict[str, Any] = {"id_aprendizado": "a", "id_sessao": "s", "alvo": "projeto"}
EVIDENCIA_EMBUTIDA: dict[str, Any] = {"afirmacao": "a", "fonte": "f", "trecho": "t"}


def _sem(base: dict[str, Any], campo: str) -> dict[str, Any]:
    """A base sem o campo."""
    return {chave: valor for chave, valor in base.items() if chave != campo}


DESCONHECIDOS: list[tuple[str, dict[str, Any], str]] = [
    ("registrar_evidencia", {**BASE_DA_EVIDENCIA, "caminho": "x"}, "caminho"),
    ("registrar_aprendizado", {**BASE_DO_APRENDIZADO, "origem": "x"}, "origem"),
    ("registrar_aprendizado", {**BASE_DO_APRENDIZADO, "evidencias": [{**EVIDENCIA_EMBUTIDA, "linha": 1}]}, "linha"),
    ("registrar_decisao", {**BASE_DA_DECISAO, "origem": "x"}, "origem"),
    ("condensar_sessao", {**BASE_DA_CONDENSACAO, "origem": "x"}, "origem"),
    ("promover_aprendizado", {**BASE_DA_PROMOCAO, "id_alvo": "proj"}, "id_alvo"),
    ("promover_aprendizado", {**BASE_DA_PROMOCAO, "global": True}, "global"),
]
AUSENTES: list[tuple[str, dict[str, Any], str]] = [
    ("registrar_evidencia", _sem(BASE_DA_EVIDENCIA, "afirmacao"), "afirmacao"),
    ("registrar_evidencia", _sem(BASE_DA_EVIDENCIA, "id_sessao"), "id_sessao"),
    ("registrar_evidencia", _sem(BASE_DA_EVIDENCIA, "repositorio"), "repositorio"),
    ("registrar_aprendizado", _sem(BASE_DO_APRENDIZADO, "afirmacao"), "afirmacao"),
    ("registrar_aprendizado", _sem(BASE_DO_APRENDIZADO, "como_aplicar"), "como_aplicar"),
    ("registrar_aprendizado", _sem(BASE_DO_APRENDIZADO, "id_sessao"), "id_sessao"),
    ("registrar_aprendizado", _sem(BASE_DO_APRENDIZADO, "repositorio"), "repositorio"),
    ("registrar_aprendizado", {**BASE_DO_APRENDIZADO, "evidencias": [{"fonte": "f", "trecho": "t"}]}, "afirmacao"),
    ("registrar_decisao", _sem(BASE_DA_DECISAO, "motivo"), "motivo"),
    ("registrar_decisao", _sem(BASE_DA_DECISAO, "texto"), "texto"),
    ("condensar_sessao", _sem(BASE_DA_CONDENSACAO, "id_sessao"), "id_sessao"),
    ("condensar_sessao", _sem(BASE_DA_CONDENSACAO, "corpo"), "corpo"),
    ("condensar_sessao", _sem(BASE_DA_CONDENSACAO, "origens"), "origens"),
    ("promover_aprendizado", _sem(BASE_DA_PROMOCAO, "id_aprendizado"), "id_aprendizado"),
    ("promover_aprendizado", _sem(BASE_DA_PROMOCAO, "id_sessao"), "id_sessao"),
    ("promover_aprendizado", _sem(BASE_DA_PROMOCAO, "alvo"), "alvo"),
]
TIPOS_ERRADOS: list[tuple[str, dict[str, Any], str]] = [
    ("registrar_evidencia", {**BASE_DA_EVIDENCIA, "afirmacao": 5}, "afirmacao"),
    ("registrar_evidencia", {**BASE_DA_EVIDENCIA, "linhas": ["1", "2"]}, "linhas"),
    ("registrar_aprendizado", {**BASE_DO_APRENDIZADO, "origens": "ev-1"}, "origens"),
    ("registrar_aprendizado", {**BASE_DO_APRENDIZADO, "substitui": "apr-1"}, "substitui"),
    ("registrar_aprendizado", {**BASE_DO_APRENDIZADO, "evidencias": ["uma evidencia"]}, "evidencias"),
    ("registrar_aprendizado", {**BASE_DO_APRENDIZADO, "evidencias": [{**EVIDENCIA_EMBUTIDA, "trecho": 7}]}, "trecho"),
    ("registrar_decisao", {**BASE_DA_DECISAO, "tipo": "opiniao"}, "tipo"),
    ("registrar_decisao", {**BASE_DA_DECISAO, "id_sessao": 5}, "id_sessao"),
    ("condensar_sessao", {**BASE_DA_CONDENSACAO, "corpo": 5}, "corpo"),
    ("condensar_sessao", {**BASE_DA_CONDENSACAO, "origens": "ev-1"}, "origens"),
    ("condensar_sessao", {**BASE_DA_CONDENSACAO, "origens": [3]}, "origens"),
    ("promover_aprendizado", {**BASE_DA_PROMOCAO, "id_sessao": 5}, "id_sessao"),
    ("promover_aprendizado", {**BASE_DA_PROMOCAO, "alvo": "setor"}, "alvo"),
    ("promover_aprendizado", {**BASE_DA_PROMOCAO, "alvo": True}, "alvo"),
]


def test_as_novas_tem_schema_fechado_e_descrito_nominal() -> None:
    """`additionalProperties: false`, tipo e descricao em cada propriedade, tambem nos itens das listas."""
    assert {definicao["name"] for definicao in DEFINICOES_DA_MEMORIA} == {"registrar_evidencia", "registrar_aprendizado", "condensar_sessao", "promover_aprendizado"}
    for definicao in DEFINICOES_DA_MEMORIA:
        assert definicao["description"].strip()
        for caminho, objeto in _objetos_do_schema(definicao["inputSchema"], definicao["name"]):
            assert objeto.get("additionalProperties") is False and set(objeto["required"]) <= set(objeto["properties"]), caminho
            for nome, propriedade in objeto["properties"].items():
                assert propriedade.get("type") and propriedade.get("description", "").strip(), f"{caminho}.{nome}"


@pytest.mark.parametrize(("ferramenta", "argumentos", "campo"), DESCONHECIDOS, ids=lambda valor: str(valor)[:24])
def test_campo_desconhecido_e_recusado_com_o_nome_e_os_aceitos_edge_case(ferramenta: str, argumentos: dict[str, Any], campo: str) -> None:
    """Campo que o schema nao conhece volta nomeado, com a lista dos aceitos."""
    servidor, kernel = banco_vazio()

    resposta = servidor.executar_ferramenta(ferramenta, argumentos)

    assert resposta["sucesso"] is False
    assert f"campo nao previsto '{campo}'" in resposta["erro"] and "aceitos:" in resposta["erro"], resposta["erro"]
    assert total_de_nos(kernel) == 0


@pytest.mark.parametrize(("ferramenta", "argumentos", "campo"), AUSENTES, ids=lambda valor: str(valor)[:24])
def test_obrigatorio_ausente_e_recusado_com_o_nome_edge_case(ferramenta: str, argumentos: dict[str, Any], campo: str) -> None:
    """O campo obrigatorio que falta volta nomeado."""
    servidor, kernel = banco_vazio()

    resposta = servidor.executar_ferramenta(ferramenta, argumentos)

    assert resposta["sucesso"] is False and campo in resposta["erro"], resposta["erro"]
    assert total_de_nos(kernel) == 0


@pytest.mark.parametrize(("ferramenta", "argumentos", "campo"), TIPOS_ERRADOS, ids=lambda valor: str(valor)[:24])
def test_tipo_errado_e_recusado_com_o_nome_edge_case(ferramenta: str, argumentos: dict[str, Any], campo: str) -> None:
    """O valor de tipo errado (ou fora do enum) volta com o nome do campo."""
    servidor, kernel = banco_vazio()

    resposta = servidor.executar_ferramenta(ferramenta, argumentos)

    assert resposta["sucesso"] is False and campo in resposta["erro"], resposta["erro"]
    assert total_de_nos(kernel) == 0
