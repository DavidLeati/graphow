"""O estado que cada tipo do livro-razão mostra no cartão do nó.

O cartão não adivinha o estado de dentro de `propriedades`: o servidor diz,
campo a campo, o que cada tipo carrega. O Critério traz o `estado` que as
verificações lhe dão; a Task, o `status` e o commit da fatia; o Artifact, o
commit; a Evidence, o veredito e a marca da conferência na leitura; o Achado, a
gravidade e o `estado`; a Question, o `status`; o Goal e a Sessao, o `status`.
Campo que o nó não tem fica de fora, e o tipo que não tem estado devolve vazio.
"""

from collections.abc import Mapping
from typing import Any

from graphow.core import aceite as a
from graphow.core.models import NoGrafo
from graphow.core.types import TipoNo

CAMPOS_DE_ESTADO: Mapping[TipoNo, tuple[str, ...]] = {
    TipoNo.GOAL: (a.CAMPO_STATUS,),
    TipoNo.CRITERIO: (a.CAMPO_ESTADO,),
    TipoNo.TASK: (a.CAMPO_STATUS, a.CAMPO_COMMIT),
    TipoNo.ARTIFACT: (a.CAMPO_COMMIT,),
    TipoNo.EVIDENCE: (a.CAMPO_VEREDITO,),
    TipoNo.ACHADO: (a.CAMPO_GRAVIDADE, a.CAMPO_ESTADO),
    TipoNo.QUESTION: (a.CAMPO_STATUS,),
    TipoNo.SESSAO: (a.CAMPO_STATUS,),
}
CHAVE_DA_CONFERENCIA: str = "conferencia"


def estado_do_no(no: NoGrafo, conferencia: Mapping[str, Any] | None) -> dict[str, str]:
    """Os campos de estado que o tipo do nó mostra, com o valor que o nó tem; a Evidence leva a marca da conferência."""
    estado = {
        campo: str(no.obter_propriedade(campo))
        for campo in CAMPOS_DE_ESTADO.get(no.tipo, ())
        if no.obter_propriedade(campo) not in (None, "")
    }
    if no.tipo == TipoNo.CRITERIO:
        estado.setdefault(a.CAMPO_ESTADO, a.ESTADO_PENDENTE)
    if no.tipo == TipoNo.EVIDENCE and conferencia:
        estado[CHAVE_DA_CONFERENCIA] = str(conferencia.get("marca", ""))
    return estado
