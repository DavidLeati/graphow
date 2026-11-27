"""O protocolo da memória dito ao agente: o mesmo texto no hook de início e no aperto de mão do MCP.

Dezessete sessões do harness nasceram e morreram com um Run cada. Os hooks
abriam e fechavam a Sessao, as ferramentas estavam no servidor, e ninguém dizia
ao agente o que fazer com elas: a skill só carrega quando ele a julga
pertinente, e o CLAUDE.md de cada projeto não fala de memória. Este é o texto
que chega sem depender de ninguém lembrar. O hook de início o imprime, e o
ambiente injeta a saída no contexto do agente; o servidor MCP o declara em
`instructions`, que o cliente mostra ao agente junto das ferramentas. Uma
fonte só, para as duas superfícies dizerem a mesma coisa, linha a linha: o id
da sessão não entra aqui, a vista do hook já o diz acima do protocolo. São no
máximo seis passos e menos de 1.200 bytes, e só as doze ferramentas do servidor
são citadas. O texto é ASCII porque atravessa canos cuja codificação ninguém
controla.
"""

TITULO_DO_PROTOCOLO: str = "Protocolo de memoria do graphow"
NOME_DO_SERVIDOR_MCP: str = "graphow"

PASSOS_DO_PROTOCOLO: tuple[str, ...] = (
    "Comece por `ler_vista` na sua Sessao ou no Projeto e leia 'Aprendizados Aplicaveis' "
    "antes de decidir de novo o que ja foi decidido.",
    "Ao trabalhar, registre assim que acontece: `registrar_evidencia` para fato observado "
    "(com o ponteiro de onde viu) e `registrar_decisao` para escolha com motivo.",
    "As duvidas do orquestrador estao em `questoes`; quem as responde e a pessoa, por `responder_questao`.",
    "Antes de terminar, destile o que vale alem desta sessao com `registrar_aprendizado` "
    "(afirmacao, como_aplicar, origens); para consolidar aprendizados, registre um por tema com "
    "substitui = os ids absorvidos.",
    "Se a vista apontar sessao por condensar, chame `condensar_sessao` "
    "(id_sessao, corpo, origens = ids que a sessao produziu).",
    "`promover_aprendizado`: no Projeto autonomo, outra sessao promove; no supervisionado e no global, "
    "o dono, na tela de Memoria. Nao edite o banco por fora.",
)


def montar_protocolo() -> tuple[str, ...]:
    """As linhas do protocolo, numeradas: as mesmas no hook de início e no aperto de mão do MCP."""
    return (
        f"{TITULO_DO_PROTOCOLO} (ferramentas MCP `{NOME_DO_SERVIDOR_MCP}`):",
        *(f"{numero}. {passo}" for numero, passo in enumerate(PASSOS_DO_PROTOCOLO, start=1)),
    )
