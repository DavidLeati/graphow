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

PASSO_DO_BANCO: str = "Nao edite o banco por fora: toda escrita passa pelas ferramentas."


def montar_protocolo(*, id_sessao: str = "") -> tuple[str, ...]:
    """As linhas do protocolo, numeradas, com a sessão quando o hook a conhece."""
    passos = (_passo_de_leitura(id_sessao), *PASSOS_DO_PROTOCOLO, PASSO_DO_BANCO)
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
