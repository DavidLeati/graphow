"""O pedido das propostas de aprendizado no briefing da verificação final.

A caçada e a conferência do marco final pedem ao verificador o que vale para o
próximo Goal deste repositório. O pedido mora aqui, e não no prompt do papel,
que está perto dos 5 KB. Dá os ids das origens possíveis e, na conferência,
lista as propostas pendentes do Goal, para o verificador não as repetir e
poder retirar a que as correções tornaram falsa. Os vigentes que alcançam o
Goal já entram em toda sessão (orquestrador/aprendizados_do_goal.py). O marco
intermediário não recebe nada disto. Na caçada, quando o Projeto passa do limite
de vigentes ou o arquivo de conhecimento passaria de 8 KB, o pedido também
lista os vigentes do Projeto para o verificador consolidar (T5g).
"""

from graphow.orquestrador.consolidacao_do_projeto import ConsolidacaoPedida, VigenteDoProjeto
from graphow.orquestrador.leitura_das_propostas import ContextoDasPropostas, NoCitavel
from graphow.orquestrador.propostas_de_aprendizado import (
    CAMPO_APRENDIZADOS,
    CAMPO_RETIRADOS,
    CAMPO_SUBSTITUI,
    LIMITE_DE_PROPOSTAS,
    MINIMO_DE_ABSORVIDOS,
)

# Quantos commits e achados o pedido lista, os mais recentes: o resto continua valendo como origem.
LIMITE_DA_LISTA: int = 40
LIMITE_DO_TEXTO: int = 160
LIMITE_DO_VIGENTE: int = 400
TITULO_DA_CONSOLIDACAO: str = "## Consolidacao dos aprendizados vigentes do Projeto"


def bloco_das_propostas(contexto: ContextoDasPropostas, *, conferencia: bool) -> str:
    """O pedido das propostas, com as origens possíveis; na conferência, também as pendentes e o pedido de retirada."""
    partes = [_pedido(contexto)]
    if conferencia:
        partes.append(_pendentes(contexto))
    elif contexto.consolidacao.pedida:
        partes.append(_consolidacao(contexto.consolidacao))
    partes.append(_origens(contexto))
    return "\n\n".join(parte for parte in partes if parte)


def _pedido(contexto: ContextoDasPropostas) -> str:
    """O que vale propor, o que não vale e o formato."""
    return (
        "## Aprendizados para o proximo Goal deste repositorio (opcional)\n"
        f"Se esta verificacao mostrou algo que vale para o proximo Goal deste repositorio, proponha em `{CAMPO_APRENDIZADOS}`, "
        f"no maximo {LIMITE_DE_PROPOSTAS}: cada um com `afirmacao`, `como_aplicar` e `origem`. Vale um comando que "
        "funciona aqui, uma armadilha do ambiente, uma convencao que os testes exigem. Nao vale um resumo do Goal "
        "nem um defeito que a correcao vai tirar. Nao repita um aprendizado vigente nem uma proposta pendente. "
        f"Sem nada que valha, deixe `{CAMPO_APRENDIZADOS}` vazio. Em `origem`, cite o id de uma das origens abaixo; "
        f"a propria verificacao e `{contexto.propria}`."
    )


def _consolidacao(consolidacao: ConsolidacaoPedida) -> str:
    """O pedido de consolidar: por que, como propor e os vigentes que a proposta pode absorver."""
    pedido = (
        f"{TITULO_DA_CONSOLIDACAO}\n{consolidacao.motivo[:1].upper()}{consolidacao.motivo[1:]}. "
        f"Se alguns destes dizem a mesma coisa ou se completam, proponha em `{CAMPO_APRENDIZADOS}` uma proposta que os "
        f"consolide: `{CAMPO_SUBSTITUI}` com os ids de pelo menos {MINIMO_DE_ABSORVIDOS} deles, e `afirmacao` e `como_aplicar` que "
        "digam tudo o que eles diziam, sem perder nada que ainda valha. A consolidacao conta nas propostas do maximo e "
        "tem `origem` como as outras (a propria verificacao serve); o orquestrador acrescenta as origens dos absorvidos. "
        "Sem consolidacao valida, nada sai: o Projeto segue com os vigentes de hoje."
    )
    return "\n".join([pedido, *(_vigente(vigente) for vigente in consolidacao.vigentes)])


def _vigente(vigente: VigenteDoProjeto) -> str:
    """`- id: afirmacao | como aplicar: ... | origens: ...`, com os textos cortados."""
    afirmacao, como_aplicar = (" ".join(texto.split())[:LIMITE_DO_VIGENTE] for texto in (vigente.afirmacao, vigente.como_aplicar))
    return f"- {vigente.id}: {afirmacao} | como aplicar: {como_aplicar} | origens: {', '.join(vigente.origens) or '(nenhuma)'}"


def _pendentes(contexto: ContextoDasPropostas) -> str:
    """As propostas pendentes do Goal, e o pedido de retirar a que as correções tornaram falsa."""
    linhas = [_linha(no) for no in contexto.pendentes] or ["(nenhuma)"]
    pedido = (f"## Propostas pendentes deste Goal\nSe uma correcao tornou falsa alguma destas, cite o id em `{CAMPO_RETIRADOS}`; "
              "a retirada nao e promovida. Nao proponha de novo o que elas ja dizem.")
    return "\n".join([pedido, *linhas])


def _origens(contexto: ContextoDasPropostas) -> str:
    """Os commits e os achados do Goal que `origem` aceita."""
    commits = [_linha(no) for no in contexto.commits[-LIMITE_DA_LISTA:]]
    achados = [_linha(no) for no in contexto.achados[-LIMITE_DA_LISTA:]]
    return "\n".join(["## Origens possiveis de uma proposta (os ids)", f"- {contexto.propria}: esta verificacao",
                      *commits, *achados])


def _linha(no: NoCitavel) -> str:
    """`- id: texto`, com o texto cortado."""
    return f"- {no.id}: {' '.join(no.texto.split())[:LIMITE_DO_TEXTO]}"
