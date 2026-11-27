"""Vocabulário da ontologia publicado para a interface, lido das tabelas do kernel.

A tela oferece tipos de aresta ao ligar dois nós e status ao editar um. Uma cópia
dessas listas no JavaScript divergiria do portão na primeira mudança de schema, e
a interface passaria a sugerir justamente o que o kernel recusa. Por isso ela
pergunta aqui, e aqui a resposta sai da mesma tabela que o `SchemaGate` aplica.
"""

from typing import Any

from graphow.core.ontologia import TIPOS_DA_ESCRITA, TIPOS_LEGADOS
from graphow.core.types import (
    NivelAutonomiaProjeto,
    StatusQuestion,
    StatusSessao,
    StatusTask,
    TipoAresta,
    TipoNo,
)
from graphow.kernel.schema_gate import SchemaGate

# O Goal não tem enum próprio: usa o ciclo da Task, sem a revisão e o bloqueio,
# que são de quem executa. Escrever `concluido` nele o fecha (gesto `fechar_goal`).
STATUS_DO_GOAL: tuple[StatusTask, ...] = (StatusTask.PENDENTE, StatusTask.EM_ANDAMENTO, StatusTask.CONCLUIDO)


def montar_ontologia_publica() -> dict[str, Any]:
    """Tipos de nó da escrita e, à parte, os legados; pares de cada aresta e os vocabulários de status.

    `tipos_no` é o que a tela oferece para criar. Os legados (ontologia 2.0.0) o
    SchemaGate recusa criar, e o banco os guarda: a tela os lê, e não os oferece.
    """
    return {
        "tipos_no": [tipo.value for tipo in TipoNo if tipo in TIPOS_DA_ESCRITA],
        "tipos_legados": [tipo.value for tipo in TipoNo if tipo in TIPOS_LEGADOS],
        "arestas": {tipo.value: _pares_permitidos(tipo) for tipo in TipoAresta},
        "status": {
            TipoNo.TASK.value: [status.value for status in StatusTask],
            TipoNo.GOAL.value: [status.value for status in STATUS_DO_GOAL],
            TipoNo.QUESTION.value: [status.value for status in StatusQuestion],
            TipoNo.SESSAO.value: [status.value for status in StatusSessao],
        },
        "niveis_autonomia": [nivel.value for nivel in NivelAutonomiaProjeto],
    }


def _pares_permitidos(tipo: TipoAresta) -> list[list[str]]:
    """Pares origem-destino que o portão aceita para o tipo, em ordem estável."""
    pares = SchemaGate.PARES_ARESTAS_PERMITIDOS.get(tipo, frozenset())
    return sorted([origem.value, destino.value] for origem, destino in pares)
