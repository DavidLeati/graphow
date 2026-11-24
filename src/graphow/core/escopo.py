"""Convenções do escopo governado que ainda têm leitor: o tipo do Constraint.

Propriedades de nó não passam pelo SchemaGate: estes nomes são convenção, e
ficam aqui para o contexto e o orquestrador lerem os mesmos.
"""

# Constraint.tipo: o critério de aceite que abre a porta da Task emergente e a
# fronteira que delimita o que o Goal não toca.
CAMPO_TIPO_CONSTRAINT: str = "tipo"
CONSTRAINT_CRITERIO_ACEITE: str = "criterio_aceite"
CONSTRAINT_FRONTEIRA: str = "fronteira"
