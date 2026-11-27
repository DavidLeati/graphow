"""Os tipos legados na vista: contados numa linha, nunca listados um a um.

Setor, Run, Note, Constraint e Governanca seguem no log e no replay (nenhum enum
perde membro), mas a escrita não os cria mais (ontologia 2.0.0). No banco do dono
os Runs sozinhos são 2.225 dos 5.981 nós: listá-los na vista agregada dos
contêineres escondia o trabalho debaixo da telemetria. A vista os resume em uma
linha por tipo, e `buscar` com `tipos_no` ou `print --legado` os traz.
"""

from collections import Counter
from collections.abc import Mapping, Sequence

from graphow.context.secoes import PrioridadeRetencao, SecaoContexto
from graphow.core.models import NoGrafo
from graphow.core.ontologia import TIPOS_LEGADOS
from graphow.core.types import TipoNo

MARCA_DE_LEGADO: str = "[legado]"
TITULO_DO_LEGADO: str = "Legado no log (fora desta vista)"
ORDEM_DE_EXIBICAO_DO_LEGADO: int = 11
# A ordem em que a linha conta os tipos: a estrutura antiga primeiro, a telemetria depois.
ORDEM_DOS_TIPOS_LEGADOS: tuple[TipoNo, ...] = (
    TipoNo.SETOR, TipoNo.RUN, TipoNo.NOTE, TipoNo.CONSTRAINT, TipoNo.GOVERNANCA,
)


def e_legado(no: NoGrafo) -> bool:
    """O tipo do nó saiu da escrita na ontologia 2.0.0 e segue só lido."""
    return no.tipo in TIPOS_LEGADOS


def contar_legado(nos: Sequence[NoGrafo]) -> Mapping[TipoNo, int]:
    """Quantos nós de cada tipo legado há no conjunto; o tipo que não aparece fica fora."""
    contagem = Counter(no.tipo for no in nos if e_legado(no))
    return {tipo: contagem[tipo] for tipo in ORDEM_DOS_TIPOS_LEGADOS if contagem[tipo]}


def descrever_legado(contagem: Mapping[TipoNo, int]) -> str:
    """A linha da contagem: `45 Setor, 2271 Run`."""
    return ", ".join(f"{total} {tipo.value}" for tipo, total in contagem.items())


def montar_secao_do_legado(descendentes: Sequence[NoGrafo]) -> SecaoContexto:
    """Uma linha com os legados que pendem do alvo; vazia quando nenhum pende."""
    contagem = contar_legado(descendentes)
    if not contagem:
        return SecaoContexto(
            titulo=TITULO_DO_LEGADO, linhas=(), ordem_exibicao=ORDEM_DE_EXIBICAO_DO_LEGADO,
            prioridade_retencao=PrioridadeRetencao.NAVEGACAO,
        )
    linha = f"- {descrever_legado(contagem)} (use buscar com tipos_no para ler; o print mostra tudo com --legado)"
    return SecaoContexto(
        titulo=TITULO_DO_LEGADO,
        linhas=(linha,),
        ordem_exibicao=ORDEM_DE_EXIBICAO_DO_LEGADO,
        prioridade_retencao=PrioridadeRetencao.NAVEGACAO,
    )
