"""O pedido das propostas de aprendizado no briefing da verificação final.

A caçada e a conferência do marco final pedem ao verificador o que vale para o
próximo Goal deste repositório. O pedido mora aqui, e não no prompt do papel,
que está perto dos 5 KB. Dá os ids das origens possíveis e, na conferência,
lista as propostas pendentes do Goal, para o verificador não as repetir e
poder retirar a que as correções tornaram falsa. Os vigentes que alcançam o
Goal já entram em toda sessão (orquestrador/aprendizados_do_goal.py). O marco
intermediário não recebe nada disto.
"""

from graphow.orquestrador.leitura_das_propostas import ContextoDasPropostas, NoCitavel
from graphow.orquestrador.propostas_de_aprendizado import CAMPO_APRENDIZADOS, CAMPO_RETIRADOS, LIMITE_DE_PROPOSTAS

# Quantos commits e achados o pedido lista, os mais recentes: o resto continua valendo como origem.
LIMITE_DA_LISTA: int = 40
LIMITE_DO_TEXTO: int = 160


def bloco_das_propostas(contexto: ContextoDasPropostas, *, conferencia: bool) -> str:
    """O pedido das propostas, com as origens possíveis; na conferência, também as pendentes e o pedido de retirada."""
    partes = [_pedido(contexto)]
    if conferencia:
        partes.append(_pendentes(contexto))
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
