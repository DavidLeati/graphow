"""T4g1.4: `questoes` lista a dúvida que o laço abriu e espera por ela, e `responder_questao` destrava a fatia."""

import copy
from collections.abc import Callable
from pathlib import Path

from graphow.mcp.espera import PoliticaEspera, RelogioSimulado
from graphow.mcp.ferramentas_do_gerente import FerramentasDoGerente
from graphow.mcp.identidade_sessao import IdentidadeSessaoMCP
from graphow.mcp.submissao import ContextoFerramentaMCP
from graphow.orquestrador.contexto_do_laco import MotivoDaParada, OpcoesDoLaco

from tests.mcp.apoio_goal_do_gerente import argumentos_do_goal, servidor_do_humano
from tests.orquestrador.apoio_laco import PLANO, Bancada, montar_bancada, roteiro_completo

AUTONOMO: OpcoesDoLaco = OpcoesDoLaco(modo="autonomo")


class RelogioQueRodaOLaco(RelogioSimulado):
    """A espera do `questoes` passa o tempo e, a cada intervalo dormido, roda a ação: o laço que abre a dúvida enquanto o gerente espera."""

    def __init__(self, acao: Callable[[], None]) -> None:
        super().__init__()
        self._acao: Callable[[], None] = acao

    def aguardar(self, segundos: float) -> None:
        """Avança o relógio e deixa o laço trabalhar."""
        super().aguardar(segundos)
        self._acao()


def _roteiro_com_a_duvida_da_fatia_f1() -> dict[str, list[dict[str, object]]]:
    """F1 pergunta, F2 (que não depende dela) segue, e depois a resposta deixa F1 e o resto fecharem."""
    plano = copy.deepcopy(PLANO)
    plano["fatias"][1]["depende_de"] = []
    roteiro = roteiro_completo()
    roteiro["planejador"] = [{"saida": plano, "custo": 0.4}]
    duvida = {"saida": {"status": "duvida", "resumo": "parei", "arquivos": [], "testes": [], "duvida": "Inteiros ou decimais?"},
              "arquivos": {"rascunho.py": "x = 1\n"}, "custo": 0.1}
    roteiro["executor"] = [duvida, roteiro["executor"][1], roteiro["executor"][0], roteiro["executor"][2]]
    return roteiro


def _ferramentas_do_gerente(bancada: Bancada, relogio: RelogioSimulado) -> FerramentasDoGerente:
    """As ferramentas do gerente com o relógio dado, sobre o kernel da bancada."""
    contexto = ContextoFerramentaMCP(kernel=bancada.kernel, identidade=IdentidadeSessaoMCP.criar("david", "humano"))
    return FerramentasDoGerente(contexto, relogio, PoliticaEspera(intervalo_segundos=1.0))


def test_questoes_espera_a_duvida_do_laco_lista_e_responder_questao_destrava_a_fatia_nominal(tmp_path: Path) -> None:
    """T4g1.4: com `aguardar_segundos` a chamada volta quando o laço abre a dúvida; a resposta pelo MCP deixa o Goal fechar."""
    bancada = montar_bancada(tmp_path, _roteiro_com_a_duvida_da_fatia_f1())
    servidor = servidor_do_humano(bancada.kernel)
    id_goal = servidor.executar_ferramenta("definir_goal", argumentos_do_goal(str(bancada.repositorio)))["id_goal"]
    orquestrador = bancada.orquestrador()
    assert orquestrador.rodar(id_goal, OpcoesDoLaco(), bancada.repositorio).motivo == MotivoDaParada.AGUARDANDO_APROVACAO
    assert servidor.executar_ferramenta("aprovar_plano", {"id_goal": id_goal})["sucesso"] is True
    assert servidor.executar_ferramenta("questoes", {"id_goal": id_goal})["total"] == 0
    paradas: list[MotivoDaParada] = []
    relogio = RelogioQueRodaOLaco(lambda: paradas.append(orquestrador.rodar(id_goal, OpcoesDoLaco()).motivo))

    esperada = _ferramentas_do_gerente(bancada, relogio).questoes({"id_goal": id_goal, "aguardar_segundos": 30})

    assert paradas == [MotivoDaParada.AGUARDANDO_RESPOSTA]
    assert relogio.esperas_registradas == (1.0,)
    assert esperada["sucesso"] is True and esperada["expirou"] is False and esperada["total"] == 1
    duvida = esperada["questoes"][0]
    assert (duvida["status"], duvida["pergunta"], duvida["id_goal"]) == ("aberta", "Inteiros ou decimais?", id_goal)
    assert duvida["fatia"] == "task-soma-f1"
    pelo_repositorio = servidor.executar_ferramenta("questoes", {"repositorio": str(bancada.repositorio), "status": "aberta"})
    assert [q["id"] for q in pelo_repositorio["questoes"]] == [duvida["id"]]
    assert servidor.executar_ferramenta("questoes", {"id_goal": id_goal, "status": "respondida"})["total"] == 0

    resposta = servidor.executar_ferramenta("responder_questao", {"id_questao": duvida["id"], "resposta": "So inteiros"})
    assert resposta["sucesso"] is True, resposta
    fechado = orquestrador.rodar(id_goal, AUTONOMO)

    assert fechado.motivo == MotivoDaParada.FECHADO, fechado.mensagem
    assert "Resposta: So inteiros" in bancada.chamadas("executor")[2]["stdin"]
    respondidas = servidor.executar_ferramenta("questoes", {"id_goal": id_goal, "status": "respondida"})
    assert [(q["id"], q["resposta"]) for q in respondidas["questoes"]] == [(duvida["id"], "So inteiros")]


def test_questoes_sem_duvida_espera_o_prazo_e_diz_que_expirou_edge_case(tmp_path: Path) -> None:
    """T4g1.4: sem dúvida aberta a espera dorme até o prazo e volta com `expirou`; sem `aguardar_segundos` não dorme."""
    bancada = montar_bancada(tmp_path, roteiro_completo())
    id_goal = servidor_do_humano(bancada.kernel).executar_ferramenta("definir_goal", argumentos_do_goal(str(bancada.repositorio)))["id_goal"]
    relogio = RelogioSimulado()
    ferramentas = _ferramentas_do_gerente(bancada, relogio)

    sem_esperar = ferramentas.questoes({"id_goal": id_goal})
    assert relogio.esperas_registradas == ()
    esperando = ferramentas.questoes({"id_goal": id_goal, "aguardar_segundos": 3})

    assert "expirou" not in sem_esperar and sem_esperar["total"] == 0
    assert relogio.esperas_registradas == (1.0, 1.0, 1.0)
    assert esperando["expirou"] is True and esperando["total"] == 0
