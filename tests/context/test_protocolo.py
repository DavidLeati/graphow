"""Testes do protocolo de memória: o texto que chega ao agente sem ninguém lembrar de mandá-lo."""

import re

from graphow.context.protocolo import NOME_DO_SERVIDOR_MCP, TITULO_DO_PROTOCOLO, montar_protocolo

MAXIMO_DE_PASSOS: int = 6
MAXIMO_DE_BYTES: int = 1_200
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
    nomes = _nomes_entre_crases(montar_protocolo())

    assert nomes and nomes <= set(AS_DOZE), nomes - set(AS_DOZE)


def test_protocolo_tem_no_maximo_seis_passos_e_menos_de_1200_bytes_nominal() -> None:
    """T4l1.4: o protocolo cabe na atencao do agente: seis passos numerados e o titulo em menos de 1.200 bytes."""
    linhas = montar_protocolo()

    assert linhas[0].startswith(TITULO_DO_PROTOCOLO)
    assert 1 <= len(linhas) - 1 <= MAXIMO_DE_PASSOS
    assert [linha.split(".", 1)[0] for linha in linhas[1:]] == [str(n) for n in range(1, len(linhas))]
    assert len("\n".join(linhas).encode("utf-8")) < MAXIMO_DE_BYTES


def test_protocolo_nao_depende_da_sessao_do_hook_edge_case() -> None:
    """T4l1.4: hook e MCP imprimem o mesmo texto; o id da sessao vem na vista, nao no protocolo."""
    assert montar_protocolo() == montar_protocolo()
    assert "ler_vista` na Task" not in "\n".join(montar_protocolo())
    assert "Task assumida" not in "\n".join(montar_protocolo())


def test_protocolo_e_ascii_edge_case() -> None:
    """Caso de borda: o texto atravessa a saída padrão do hook, cuja codificação ninguém controla."""
    for linha in montar_protocolo():
        assert linha.isascii(), linha


def test_protocolo_diz_como_consolidar_aprendizados_nominal() -> None:
    """O agente que consolida aprendizados sabe pelo protocolo que registra com substitui."""
    texto = "\n".join(montar_protocolo())

    assert "consolidar aprendizados" in texto
    assert "substitui = os ids absorvidos" in texto


def test_o_ultimo_passo_diz_quem_promove_e_nao_cita_a_politica_nominal() -> None:
    """T4l1: o protocolo fecha com a regra da promocao (T4o3) e o banco; sem preset, gesto nem arbitro."""
    linhas = montar_protocolo()
    texto = "\n".join(linhas)

    assert "`promover_aprendizado`" in linhas[-1] and "outra sessao" in linhas[-1] and "tela de Memoria" in linhas[-1]
    assert linhas[-1].endswith("Nao edite o banco por fora.")
    assert "arbitro" not in texto and "Governanca" not in texto and "Seguem humanos" not in texto
