"""Testes do protocolo de memória: o texto que chega ao agente sem ninguém lembrar de mandá-lo."""

import re

import pytest

from graphow.context.protocolo import NOME_DO_SERVIDOR_MCP, TITULO_DO_PROTOCOLO, montar_protocolo
from graphow.core.governanca import PoliticaGovernanca, PresetGovernanca, compor_politica_global, politica_do_preset, politica_padrao
from tests.mcp.apoio_as_doze import AS_DOZE

GESTOS_HUMANOS_DE_SEMPRE: str = "Promover aprendizado e encerrar a sessao sao gestos humanos"


def test_protocolo_nomeia_as_ferramentas_da_memoria_nominal() -> None:
    """Quem lê o protocolo sabe por qual ferramenta cada passo acontece."""
    texto = "\n".join(montar_protocolo())

    assert texto.startswith(TITULO_DO_PROTOCOLO)
    for ferramenta in ("`ler_vista`", "`registrar_evidencia`", "`registrar_decisao`", "`questoes`", "`registrar_aprendizado`"):
        assert ferramenta in texto
    assert "`condensar_sessao`" in texto and "`promover_aprendizado`" in texto


def _nomes_entre_crases(linhas: tuple[str, ...]) -> set[str]:
    """Os nomes entre crases do texto, sem o nome do servidor."""
    texto = "\n".join(linhas)
    return set(re.findall(r"`([^`]+)`", texto)) - {NOME_DO_SERVIDOR_MCP}


POLITICAS = (
    politica_do_preset(PresetGovernanca.GOVERNANCA_MAXIMA),
    politica_do_preset(PresetGovernanca.ARBITRAGEM_MAXIMA),
    compor_politica_global({"preset": "personalizada", "personalizada": {"excluir": "arbitro"}}),
)


@pytest.mark.parametrize("politica", POLITICAS, ids=["governanca_maxima", "arbitragem_maxima", "personalizada"])
def test_todo_nome_entre_crases_e_uma_das_doze_edge_case(politica: PoliticaGovernanca) -> None:
    """T4g2.4: o protocolo nao cita ferramenta que o servidor nao tem, em nenhuma governanca."""
    nomes = _nomes_entre_crases(montar_protocolo(id_sessao="sess-1", politica=politica))

    assert nomes and nomes <= set(AS_DOZE), nomes - set(AS_DOZE)


def test_protocolo_cita_a_sessao_quando_o_hook_a_conhece_nominal() -> None:
    """O hook sabe o id da sessão; o MCP não. A linha de leitura muda só nisso."""
    com_sessao = montar_protocolo(id_sessao="sess-1")
    sem_sessao = montar_protocolo()

    assert "`ler_vista` na sessao sess-1" in com_sessao[1]
    assert "sess-1" not in "\n".join(sem_sessao)
    assert len(com_sessao) == len(sem_sessao)


def test_protocolo_e_ascii_edge_case() -> None:
    """Caso de borda: o texto atravessa a saída padrão do hook, cuja codificação ninguém controla."""
    for linha in montar_protocolo(id_sessao="sess-1"):
        assert linha.isascii(), linha


def test_protocolo_diz_como_consolidar_aprendizados_nominal() -> None:
    """O agente que consolida aprendizados sabe pelo protocolo que registra com substitui."""
    texto = "\n".join(montar_protocolo())

    assert "consolidar aprendizados" in texto
    assert "substitui = os ids absorvidos" in texto


def test_governanca_maxima_mantem_o_texto_de_sempre_nominal() -> None:
    """Em governança máxima, com ou sem política explícita, o último passo é o texto de antes."""
    padrao = montar_protocolo()
    explicita = montar_protocolo(politica=politica_do_preset(PresetGovernanca.GOVERNANCA_MAXIMA))

    assert explicita == padrao == montar_protocolo(politica=politica_padrao())
    assert GESTOS_HUMANOS_DE_SEMPRE in padrao[-1]
    assert "arbitro" not in "\n".join(padrao)


def test_arbitragem_maxima_cita_os_gestos_do_arbitro_e_o_que_segue_humano_nominal() -> None:
    """Com o árbitro, o protocolo não afirma que promover e encerrar são do humano."""
    linhas = montar_protocolo(politica=politica_do_preset(PresetGovernanca.ARBITRAGEM_MAXIMA))
    passo = linhas[-1]

    assert GESTOS_HUMANOS_DE_SEMPRE not in "\n".join(linhas)
    assert passo.startswith("6. ")
    for gesto in ("responder_questao", "promover_aprendizado", "encerrar_sessao", "excluir", "liberar_posse_alheia"):
        assert gesto in passo.split("Seguem humanos:")[0], gesto
    assert "Governanca arbitragem_maxima" in passo
    assert "Seguem humanos: promocao global de aprendizado e a configuracao da governanca, responder_desvio;" in passo
    assert "aprovar_plano" in passo.split("Seguem humanos:")[0]


def test_personalizada_separa_o_que_e_do_arbitro_do_que_segue_humano_nominal() -> None:
    """Numa personalizada o gesto entregue vai para o árbitro, e o resto segue na lista dos humanos."""
    politica = compor_politica_global({"preset": "personalizada", "personalizada": {"excluir": "arbitro"}})

    passo = montar_protocolo(politica=politica)[-1]
    do_arbitro, humanos = passo.split("Seguem humanos:")

    assert "Governanca personalizada" in passo
    assert "a politica entrega ao papel arbitro excluir (" in do_arbitro
    assert "nenhum agente roda com esse papel desde a fase 1" in do_arbitro
    assert "promover_aprendizado" in humanos
    assert "encerrar_sessao" in humanos
    assert "excluir" not in humanos


def test_politica_sem_gesto_do_arbitro_diz_nenhum_edge_case() -> None:
    """Caso de borda: personalizada que só mexe na estrutura não lista gesto nenhum para o árbitro."""
    politica = compor_politica_global({"preset": "personalizada", "personalizada": {"estrutura": "ilimitado"}})

    passo = montar_protocolo(politica=politica)[-1]

    assert "a politica entrega ao papel arbitro nenhum gesto (" in passo


def test_protocolo_com_governanca_e_ascii_edge_case() -> None:
    """Caso de borda: o passo de governança também atravessa a saída padrão do hook."""
    politica = politica_do_preset(PresetGovernanca.ARBITRAGEM_MAXIMA)

    for linha in montar_protocolo(id_sessao="sess-1", politica=politica):
        assert linha.isascii(), linha
