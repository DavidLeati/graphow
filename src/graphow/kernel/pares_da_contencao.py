"""Pares de `contem` da forma nova da contenção, apartados para o SchemaGate caber no limite do arquivo.

O Goal pende do Projeto, e o livro-razão pende do Goal: o Criterio, a Decision,
a Task, o Artifact, a Evidence, o Achado, a Question e o Aprendizado que o laço
destila do Goal (T5b). A Sessao do humano, que
guarda a memória, também pende direto do Projeto. É a única forma da escrita
desde a ontologia 2.0.0: o `contem` por Setor e o `produz` para o que a Sessao
não grava deixaram a tabela, e o que já está gravado segue lido.
"""

from collections.abc import Mapping, Set

from graphow.core.types import TipoAresta, TipoNo

TIPOS_QUE_PENDEM_DO_GOAL: frozenset[TipoNo] = frozenset({
    TipoNo.CRITERIO,
    TipoNo.DECISION,
    TipoNo.TASK,
    TipoNo.ARTIFACT,
    TipoNo.EVIDENCE,
    TipoNo.ACHADO,
    TipoNo.QUESTION,
    TipoNo.APRENDIZADO,
})

PARES_DA_CONTENCAO: Mapping[TipoAresta, Set[tuple[TipoNo, TipoNo]]] = {
    TipoAresta.CONTEM: frozenset({
        (TipoNo.PROJETO, TipoNo.GOAL),
        (TipoNo.PROJETO, TipoNo.SESSAO),
        *((TipoNo.GOAL, tipo) for tipo in TIPOS_QUE_PENDEM_DO_GOAL),
    }),
}
