"""O Projeto que o hook criou: o papel que o grava.

O hook de início criava, por repositório, um Projeto com o nome da pasta e um Setor
`Memoria`, e pendurava nele uma Sessao a cada sessão do agente. Desde a T4f2 esse
Projeto é o Projeto do repositório, e a web não o separa mais dos outros: o que
ele tem de legado (o Setor e as Sessoes sob ele) fica na raiz "Legado" da árvore.
O que o log diz continua valendo para quem precisa saber quem o criou: o
ambiente do hook nasce do papel `sistema`, que só o harness assume.
"""

from graphow.core.models import NoGrafo
from graphow.core.types import PapelAutor, TipoNo


def nasceu_do_hook(no: NoGrafo) -> bool:
    """O papel `sistema` só é assumido pelo harness: o que ele criou nasceu do hook."""
    return no.proveniencia.papel == PapelAutor.SISTEMA.value


def eh_ambiente_do_hook(no: NoGrafo) -> bool:
    """Um Projeto que o hook criou guarda as sessões de um repositório, e não é projeto de trabalho."""
    return no.tipo == TipoNo.PROJETO and nasceu_do_hook(no)
