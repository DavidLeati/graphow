"""Testes do protocolo de memória: o texto que chega ao agente sem ninguém lembrar de mandá-lo."""

import re

from graphow.context.protocolo import NOME_DO_SERVIDOR_MCP, TITULO_DO_PROTOCOLO, montar_protocolo
from tests.mcp.apoio_as_doze import AS_DOZE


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


def test_todo_nome_entre_crases_e_uma_das_doze_edge_case() -> None:
    """T4g2.4: o protocolo nao cita ferramenta que o servidor nao tem."""
    nomes = _nomes_entre_crases(montar_protocolo(id_sessao="sess-1"))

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


def test_o_ultimo_passo_e_so_o_do_banco_e_nao_cita_a_politica_nominal() -> None:
    """T4j3.2: o protocolo termina em `Nao edite o banco por fora`; sem preset, gesto nem arbitro."""
    linhas = montar_protocolo(id_sessao="sess-1")
    texto = "\n".join(linhas)

    assert linhas[-1] == "6. Nao edite o banco por fora: toda escrita passa pelas ferramentas."
    assert "arbitro" not in texto and "Governanca" not in texto and "Seguem humanos" not in texto
