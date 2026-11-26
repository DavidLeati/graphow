"""T4g1.2: o Goal que `definir_goal` gravou é adotado pelo orquestrador, e `aprovar_plano` pelo MCP abre o portão do plano."""

from pathlib import Path

from graphow.orquestrador import modelo_do_goal as m
from graphow.orquestrador.contexto_do_laco import MotivoDaParada, OpcoesDoLaco
from graphow.orquestrador.leitura_do_goal import ler_estado

from tests.mcp.apoio_goal_do_gerente import argumentos_do_goal, servidor_do_humano
from tests.orquestrador.apoio_laco import montar_bancada, roteiro_completo


def test_goal_do_mcp_e_adotado_para_no_portao_e_aprovar_plano_abre_a_primeira_fatia_nominal(tmp_path: Path) -> None:
    """T4g1.2: adotado com o claude roteirizado, para no portão; a aprovação do MCP deixa o passo seguinte executar a fatia F1."""
    bancada = montar_bancada(tmp_path, roteiro_completo())
    servidor = servidor_do_humano(bancada.kernel)
    id_goal = servidor.executar_ferramenta("definir_goal", argumentos_do_goal(str(bancada.repositorio)))["id_goal"]
    orquestrador = bancada.orquestrador()

    parada = orquestrador.rodar(id_goal, OpcoesDoLaco(), bancada.repositorio)

    assert parada.motivo == MotivoDaParada.AGUARDANDO_APROVACAO, parada.mensagem
    assert bancada.chamadas("executor") == []
    estado = ler_estado(bancada.kernel.obter_view(), id_goal)
    assert estado is not None and estado.plano is not None and estado.aceite is not None
    assert [criterio["no"] for criterio in estado.plano["criterios"]] == ["crit-soma-1", "crit-soma-2"]

    aprovado = servidor.executar_ferramenta("aprovar_plano", {"id_goal": id_goal})
    assert aprovado["sucesso"] is True, aprovado
    estado = ler_estado(bancada.kernel.obter_view(), id_goal)
    assert estado is not None
    aprovacao = estado.propriedades[m.CAMPO_APROVACAO_DO_PLANO]
    assert (aprovacao["papel"], aprovacao["por"], aprovacao["documento"]) == ("humano", "david", estado.aceite["commit"])

    seguinte = orquestrador.rodar(id_goal, OpcoesDoLaco(), bancada.repositorio)

    assert seguinte.motivo != MotivoDaParada.AGUARDANDO_APROVACAO, seguinte.mensagem
    estado = ler_estado(bancada.kernel.obter_view(), id_goal)
    assert estado is not None and estado.fatias[0].status == m.STATUS_CONCLUIDO
    assert len(bancada.chamadas("executor")) >= 1


def test_com_o_plano_feito_criterio_novo_ou_reescrito_e_o_resto_da_spec_sao_recusados_edge_case(tmp_path: Path) -> None:
    """Depois do plano, o critério que muda ou entra não chega a ele: a recusa manda para `--retirar-criterio`; o resto da spec (achado A) também é recusado."""
    bancada = montar_bancada(tmp_path, roteiro_completo())
    servidor = servidor_do_humano(bancada.kernel)
    id_goal = servidor.executar_ferramenta("definir_goal", argumentos_do_goal(str(bancada.repositorio)))["id_goal"]
    assert bancada.orquestrador().rodar(id_goal, OpcoesDoLaco(), bancada.repositorio).motivo == MotivoDaParada.AGUARDANDO_APROVACAO

    novo = {"codigo": "C3", "texto": "somar(-1, 1) devolve 0", "verificacao": "teste"}
    recusado = servidor.executar_ferramenta("definir_goal", {"id_goal": id_goal, "criterios": [novo]})
    atualizado = servidor.executar_ferramenta("definir_goal", {"id_goal": id_goal, "em_aberto": "nada"})

    assert recusado["sucesso"] is False and "--retirar-criterio" in recusado["erro"] and "campo=criterios" in recusado["erro"]
    assert atualizado["sucesso"] is False and "campo=em_aberto" in atualizado["erro"], atualizado
