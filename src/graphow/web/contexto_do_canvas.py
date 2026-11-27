"""O escopo que a tela abriu e o contexto de filtragem que o canvas consulta nó a nó."""

from collections.abc import Mapping
from dataclasses import dataclass, field

from graphow.orquestrador.conferencia_na_leitura import LeituraPorGoal
from graphow.web.colapso_visual import SelecaoVisual
from graphow.web.legado_do_canvas import LegadoDoGrafo


@dataclass(frozen=True)
class EscopoDoCanvas:
    """Contêiner de navegação que a tela abriu: nenhum, um Projeto, um Goal, um Setor ou uma Sessão.

    `legado` pede também os tipos que a escrita já não cria e o que pende de um Setor.
    """

    sessao_id: str | None = None
    projeto_id: str | None = None
    setor_id: str | None = None
    goal_id: str | None = None
    legado: bool = False

    @property
    def pede_o_legado(self) -> bool:
        """Abrir um Setor já é pedir o legado: o Setor e o que ele contém são dele."""
        return self.legado or self.setor_id is not None


@dataclass(frozen=True)
class ContextoFiltroVisual:
    """DTO imutável para parâmetros de filtragem e mapeamento visual."""

    mapa_sessoes: Mapping[str, str]
    mapa_projetos: Mapping[str, str]
    nos_bloqueados: frozenset[str]
    sessao_id: str | None = None
    projeto_id: str | None = None
    selecao: SelecaoVisual | None = None
    setor_id: str | None = None
    mapa_setores: Mapping[str, str] = field(default_factory=dict)
    goal_id: str | None = None
    mapa_goals: Mapping[str, str] = field(default_factory=dict)
    conferencia: LeituraPorGoal | None = None
    legado: LegadoDoGrafo = field(default_factory=LegadoDoGrafo)
    com_legado: bool = False

    def foi_recortado(self, id_no: str) -> bool:
        """Indica que o recorte visual deixou este nó de fora da tela."""
        return self.selecao is not None and id_no not in self.selecao.ids

    def fora_do_setor(self, id_no: str) -> bool:
        """Indica que a tela abriu um Setor e este nó não pende dele."""
        return self.setor_id is not None and self.mapa_setores.get(id_no) != self.setor_id

    def fora_do_goal(self, id_no: str) -> bool:
        """Indica que a tela abriu um Goal e este nó não pende dele."""
        return self.goal_id is not None and self.mapa_goals.get(id_no) != self.goal_id

    def fora_do_legado(self, id_no: str) -> bool:
        """Indica que o legado não foi pedido e este nó é dele."""
        return not self.com_legado and self.legado.contem(id_no)
