"""O alcance do aprendizado na forma C: o Projeto e o global, com o Setor gravado lido como o Projeto que o contém.

Na forma antiga o aprendizado era promovido a um Setor, e as 52 promoções do
banco do dono apontam todas para um. Na forma C os alcances são o Projeto e o
global, e o Setor é legado. O que já está gravado não muda e `alcances_de`
(`context/memoria.py`) segue devolvendo o gravado; aqui está a leitura que a
herança, o acervo e o painel usam: o `vale_para` de um Setor conta como o
Projeto que o contém, e o Setor sem Projeto fica como está.

A escrita usa a mesma regra no sentido inverso: sem alvo, a promoção vai ao
Projeto da sessão de origem, com a sessão sob um Setor ou pendurada direto no
Projeto, e um Setor como alvo é recusado com o id do Projeto a usar.
"""

from graphow.context.memoria import ALCANCE_GLOBAL, alcances_de
from graphow.core.models import NoGrafo
from graphow.core.types import TipoNo
from graphow.kernel.rastreio_projeto import RastreadorProjetoAncestral
from graphow.projection.graph_view import GrafoView


def alcances_efetivos(no: NoGrafo, view: GrafoView) -> tuple[str, ...]:
    """Onde o aprendizado vale: a marca global, os Projetos gravados e o Projeto de cada Setor gravado, sem repetir."""
    efetivos: dict[str, None] = {}
    for alcance in alcances_de(no, view):
        efetivos.update(dict.fromkeys(_como_projeto(alcance, view)))
    return tuple(efetivos)


def projetos_de_alcance(no: NoGrafo, view: GrafoView) -> tuple[str, ...]:
    """Só os Projetos para os quais o aprendizado vale, pelo gravado ou pelo Setor gravado."""
    return tuple(alcance for alcance in alcances_efetivos(no, view) if _eh_projeto(alcance, view))


def projeto_de_origem(id_aprendizado: str, view: GrafoView) -> str:
    """O Projeto onde o aprendizado nasceu, subindo `produz` e `contem` com ou sem Setor no caminho; vazio se não há."""
    return RastreadorProjetoAncestral().rastrear(id_aprendizado, view.estado) or ""


def projeto_do_setor(id_setor: str, view: GrafoView) -> str:
    """O Projeto que contém o Setor, o de menor id se for mais de um; vazio se nenhum."""
    projetos = RastreadorProjetoAncestral().rastrear_todos(id_setor, view.estado)
    return projetos[0] if projetos else ""


def motivo_de_recusa_do_alvo(id_alvo: str, view: GrafoView) -> str:
    """Por que o alvo da promoção não serve, dizendo o Projeto a usar; vazio quando o alvo serve."""
    alvo = view.obter_no(id_alvo)
    if alvo is None or alvo.tipo != TipoNo.SETOR:
        return ""
    projeto = projeto_do_setor(id_alvo, view)
    if not projeto:
        return (
            f"'{id_alvo}' e um Setor, que e legado, e nenhum Projeto o contem: "
            "promova a um Projeto, com 'id_alvo', ou a 'global': true"
        )
    return f"'{id_alvo}' e um Setor, que e legado: o alcance do aprendizado e o Projeto. Use id_alvo '{projeto}'"


def _como_projeto(alcance: str, view: GrafoView) -> tuple[str, ...]:
    """O Projeto que contém o Setor; qualquer outro alcance fica como está gravado."""
    alvo = view.obter_no(alcance)
    if alvo is None or alvo.tipo != TipoNo.SETOR:
        return (alcance,)
    projetos = RastreadorProjetoAncestral().rastrear_todos(alcance, view.estado)
    return projetos or (alcance,)


def _eh_projeto(alcance: str, view: GrafoView) -> bool:
    """Diz se o alcance nomeia um Projeto presente na projeção, e não a marca global nem um Setor solto."""
    alvo = view.obter_no(alcance)
    return alcance != ALCANCE_GLOBAL and alvo is not None and alvo.tipo == TipoNo.PROJETO
