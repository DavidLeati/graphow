"""O protocolo da memória dito ao agente: o mesmo texto no hook de início e no aperto de mão do MCP.

Dezessete sessões do harness nasceram e morreram com um Run cada. Os hooks
abriam e fechavam a Sessao, as ferramentas estavam no servidor, e ninguém dizia
ao agente o que fazer com elas: a skill só carrega quando ele a julga
pertinente, e o CLAUDE.md de cada projeto não fala de memória. Este é o texto
que chega sem depender de ninguém lembrar. O hook de início o imprime, e o
ambiente injeta a saída no contexto do agente; o servidor MCP o declara em
`instructions`, que o cliente mostra ao agente junto das ferramentas. Uma
fonte só, para as duas superfícies dizerem a mesma coisa. O texto é ASCII
porque atravessa canos cuja codificação ninguém controla.
"""

from graphow.context.governanca_vigente import (
    SEMPRE_HUMANOS,
    esta_toda_com_o_humano,
    gestos_com_o_arbitro,
    gestos_com_o_humano,
    nome_do_preset,
)
from graphow.core.governanca import PoliticaGovernanca, politica_padrao

TITULO_DO_PROTOCOLO: str = "Protocolo de memoria do graphow"
NOME_DO_SERVIDOR_MCP: str = "graphow"

PASSOS_DO_PROTOCOLO: tuple[str, ...] = (
    "Durante o trabalho, registre no grafo o que descobriu e decidiu, assim que acontece: `registrar_evidencia` "
    "para fato observado (leitura, fonte consultada, saida de verificacao, com o ponteiro de onde viu) e "
    "`registrar_decisao` para escolha com motivo.",
    "As duvidas que o orquestrador abre estao em `questoes` (com aguardar_segundos, a chamada espera uma aberta); "
    "quem as responde e a pessoa, por `responder_questao`.",
    "Antes de terminar, destile o que vale alem desta sessao com `registrar_aprendizado` "
    "(afirmacao, como_aplicar, origens = ids dos nos de onde saiu).",
    "Se a vista pedir condensar uma sessao, chame `condensar_sessao` (id_sessao, corpo, origens = ids dos nos "
    "que a sessao produziu); se pedir consolidar aprendizados, `registrar_aprendizado` por tema, com "
    "substitui = os ids absorvidos e origens = as origens deles. `promover_aprendizado` da alcance ao Projeto, "
    "pela regra do modo dele.",
)

# O último passo do protocolo depende da governança do projeto: em governança
# máxima ele é o texto de sempre; fora dela diz o que está com o árbitro.
PASSO_DO_BANCO: str = "Nao edite o banco por fora: toda escrita passa pelas ferramentas."
GESTOS_HUMANOS_NA_GOVERNANCA_MAXIMA: str = "Promover aprendizado e encerrar a sessao sao gestos humanos"
FECHO_DO_PASSO_DE_GOVERNANCA: str = "o hook de fim encerra esta."
SEM_ARBITRO_EM_EXECUCAO: str = "nenhum agente roda com esse papel desde a fase 1: na pratica, ficam com a sessao humana"


def montar_protocolo(
    *,
    id_sessao: str = "",
    politica: PoliticaGovernanca | None = None,
) -> tuple[str, ...]:
    """As linhas do protocolo, numeradas, com a sessão e a governança quando são conhecidas.

    Sem política vale a governança máxima, o texto de antes da política ser configurável.
    """
    passos = (_passo_de_leitura(id_sessao), *PASSOS_DO_PROTOCOLO, _passo_de_governanca(politica or politica_padrao()))
    return (
        f"{TITULO_DO_PROTOCOLO} (ferramentas MCP `{NOME_DO_SERVIDOR_MCP}`):",
        *(f"{numero}. {passo}" for numero, passo in enumerate(passos, start=1)),
    )


def _passo_de_leitura(id_sessao: str) -> str:
    """O primeiro passo cita a sessão quando o hook a conhece; o MCP não a conhece."""
    alvo = f"na sessao {id_sessao}" if id_sessao else "na sessao"
    return (
        f"Comece por `ler_vista` {alvo} ou na Task assumida e leia 'Aprendizados Aplicaveis' "
        "antes de decidir de novo o que ja foi decidido."
    )


def _passo_de_governanca(politica: PoliticaGovernanca) -> str:
    """O passo do banco e dos gestos de governança, derivado da política efetiva do projeto.

    Em governança máxima fica o texto que sempre disse que promover aprendizado e
    encerrar a sessão são do humano. Fora dela, lista numa linha o que a política
    entrega ao papel árbitro e o que segue humano, e diz que nenhum agente roda
    com esse papel desde a fase 1: o que a política lhe entrega fica, na prática,
    com a sessão humana, e o texto não promete um árbitro que decida.
    """
    if esta_toda_com_o_humano(politica):
        return f"{PASSO_DO_BANCO} {GESTOS_HUMANOS_NA_GOVERNANCA_MAXIMA}; {FECHO_DO_PASSO_DE_GOVERNANCA}"
    com_arbitro = ", ".join(gesto.value for gesto in gestos_com_o_arbitro(politica)) or "nenhum gesto"
    humanos = ", ".join((SEMPRE_HUMANOS, *(gesto.value for gesto in gestos_com_o_humano(politica))))
    return (
        f"{PASSO_DO_BANCO} Governanca {nome_do_preset(politica)}: a politica entrega ao papel arbitro {com_arbitro} "
        f"({SEM_ARBITRO_EM_EXECUCAO}). Seguem humanos: {humanos}; {FECHO_DO_PASSO_DE_GOVERNANCA}"
    )
