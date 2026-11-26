"""Achados B e C da revisão do T4g1: o Goal repetido e o texto vazio são recusados, sem gravar nada."""

from pathlib import Path
from typing import Any

import pytest

from graphow.core.types import TipoNo

from tests.mcp.apoio_goal_do_gerente import argumentos_do_goal, servidor_do_humano
from tests.orquestrador.apoio_laco import Bancada, montar_bancada, roteiro_completo


def _quantos_nos(bancada: Bancada) -> int:
    """Os nós do grafo agora."""
    return len(bancada.kernel.obter_view().listar_todos_os_nos())


@pytest.mark.parametrize("titulo", ["Soma", "  soma ", "SOMA"])
def test_definir_goal_repetido_e_recusado_sem_gravar_e_aponta_o_id_goal_edge_case(tmp_path: Path, titulo: str) -> None:
    """Achado B: o mesmo rótulo no Projeto (sem caixa nem espaços nas pontas) volta recusado com o id do Goal e a dica do `id_goal`."""
    bancada = montar_bancada(tmp_path, roteiro_completo())
    servidor = servidor_do_humano(bancada.kernel)
    assert servidor.executar_ferramenta("definir_goal", argumentos_do_goal(str(bancada.repositorio)))["sucesso"] is True
    antes = _quantos_nos(bancada)

    repetido = servidor.executar_ferramenta("definir_goal", argumentos_do_goal(str(bancada.repositorio), titulo=titulo))

    assert repetido["sucesso"] is False and "goal-soma" in repetido["erro"] and "id_goal" in repetido["erro"], repetido
    assert _quantos_nos(bancada) == antes
    assert bancada.kernel.obter_view().contem_no("goal-soma-2") is False


def test_definir_goal_com_outro_titulo_segue_criando_edge_case(tmp_path: Path) -> None:
    """Contraprova do achado B: só o rótulo igual é recusado; outro título cria o segundo Goal do mesmo Projeto."""
    bancada = montar_bancada(tmp_path, roteiro_completo())
    servidor = servidor_do_humano(bancada.kernel)
    servidor.executar_ferramenta("definir_goal", argumentos_do_goal(str(bancada.repositorio)))

    outro = servidor.executar_ferramenta("definir_goal", argumentos_do_goal(str(bancada.repositorio), titulo="Subtracao"))

    assert outro["sucesso"] is True and outro["id_goal"] == "goal-subtracao", outro


def _com_criterio_em_branco(texto: str) -> dict[str, Any]:
    """Um critério cujo texto é o dado."""
    return {"criterios": [{"codigo": "C1", "texto": texto, "verificacao": "teste"}]}


def _com_decisao_em_branco(campo: str, texto: str) -> dict[str, Any]:
    """Uma decisão que traz o campo dado no lugar do texto certo."""
    return {"decisoes": [{"texto": "so a biblioteca padrao", "motivo": "sem dependencias", campo: texto}]}


@pytest.mark.parametrize(
    ("campos", "campo"),
    [
        ({"titulo": ""}, "titulo"),
        ({"titulo": "   "}, "titulo"),
        (_com_criterio_em_branco(""), "texto"),
        (_com_criterio_em_branco("  \t "), "texto"),
        (_com_decisao_em_branco("texto", "  "), "texto"),
        (_com_decisao_em_branco("motivo", ""), "motivo"),
        (_com_decisao_em_branco("motivo", "   "), "motivo"),
    ],
)
def test_definir_goal_recusa_texto_vazio_ou_so_espacos_e_nomeia_o_campo_edge_case(tmp_path: Path, campos: dict[str, Any], campo: str) -> None:
    """Achado C: título, texto de critério e texto ou motivo de decisão em branco são recusados com o nome do campo, sem gravar."""
    bancada = montar_bancada(tmp_path, roteiro_completo())

    resposta = servidor_do_humano(bancada.kernel).executar_ferramenta("definir_goal", {**argumentos_do_goal(str(bancada.repositorio)), **campos})

    assert resposta["sucesso"] is False and campo in resposta["erro"], resposta
    assert bancada.kernel.obter_view().listar_nos_por_tipo(TipoNo.GOAL) == []


@pytest.mark.parametrize(("campo", "valor"), [("texto", "  "), ("texto", ""), ("motivo", " "), ("motivo", "")])
def test_registrar_decisao_recusa_texto_ou_motivo_vazio_e_nomeia_o_campo_edge_case(tmp_path: Path, campo: str, valor: str) -> None:
    """Achado C: a Decision sem texto ou sem motivo não grava; o `motivo` é obrigatório e não pode ser vazio."""
    bancada = montar_bancada(tmp_path, roteiro_completo())
    servidor = servidor_do_humano(bancada.kernel)
    id_goal = servidor.executar_ferramenta("definir_goal", argumentos_do_goal(str(bancada.repositorio)))["id_goal"]
    antes = _quantos_nos(bancada)

    resposta = servidor.executar_ferramenta("registrar_decisao", {"id_goal": id_goal, "texto": "t", "motivo": "m", campo: valor})

    assert resposta["sucesso"] is False and campo in resposta["erro"], resposta
    assert _quantos_nos(bancada) == antes
