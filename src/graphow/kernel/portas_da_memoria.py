"""As portas estreitas da memória no contrato do orquestrador (T5b), apartadas para o contrato caber no limite do arquivo.

Promover memória é do humano: a aresta `vale_para` e a propriedade `alcance`
ficam fora do laço. A decisão da fase 5 abre uma porta só, a que o
autônomo precisa para o Goal deixar o que aprendeu no Projeto dele. O
`vale_para` do orquestrador vale quando as quatro condições batem:

- o Aprendizado é do Goal: o orquestrador o criou nele (ou o lote o cria);
- o destino é o Projeto acima do Goal, nunca outro Projeto nem o Goal;
- o lote fecha o Goal: escreve `status: concluido` e `integrado_em`;
- o Goal está no modo autônomo (`orquestracao.modo`); no supervisionado a
  promoção é do dono, na tela (decisão D2, leitura a).

A consolidação (T5g) abre outras duas, estreitas, para o Aprendizado que o
Goal cria absorver os vigentes do Projeto dele:

- `substitui` do Aprendizado do Goal para um vigente do Projeto do Goal (o
  `vale_para` a um Setor legado conta como do Projeto que o contém), que
  ninguém substituiu ainda, no mesmo lote em que o novo deriva de todas as
  origens do absorvido;
- `deriva_de` do Aprendizado do Goal para a origem de um aprendizado que ele
  substitui no mesmo lote, mesmo quando a origem está fora do Goal.

O global (inclusive o que o dono promoveu e que ainda vale ao Projeto), o de
outro Projeto, o sem promoção e o já substituído seguem fora. O substituto que a
conferência retirou (`retirado_na_verificacao`) não conta: o vigente volta a ser
livre, como em `substitutos_de`.

Todo outro `vale_para` do orquestrador segue recusado. A propriedade `alcance`,
que é a promoção global, nunca é aberta: a reserva do contrato a recusa. As
propriedades de proveniência (`promovido_por`, `promovido_por_papel` e
`promovido_no_goal`) não são reservadas e valem no Aprendizado do Goal.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from graphow.core import aceite as a
from graphow.core.models import GrafoEstado, NoGrafo
from graphow.core.modo_do_projeto import MODO_AUTONOMO
from graphow.core.orquestracao import ALCANCE_GLOBAL, CAMPO_ALCANCE, CAMPO_RETIRADO_NA_VERIFICACAO
from graphow.core.types import TipoAresta, TipoNo
from graphow.kernel.alcance_do_goal import AlcanceDoGoal
from graphow.kernel.patch_models import ItemPatch, OperacaoPatch
from graphow.kernel.rastreio_projeto import RastreadorProjetoAncestral

Aresta = tuple[str, str, str]

CAMPO_STATUS: str = "status"
STATUS_CONCLUIDO: str = "concluido"
SEGMENTOS_DA_PROPRIEDADE: int = 4
PROPRIEDADES_DA_PROMOCAO: frozenset[str] = frozenset({"promovido_por", "promovido_por_papel", "promovido_no_goal"})
RECUSA_BASE: str = "a aresta 'vale_para' promove memoria, e promover e do humano"


def e_gesto_da_promocao(item: ItemPatch) -> bool:
    """A operação é a aresta `vale_para` ou a proveniência da promoção: o lote que fecha o Goal pode levá-las, e o contrato diz quando."""
    segmentos = [segmento for segmento in item.path.split("/") if segmento]
    if item.op == OperacaoPatch.REMOVE:
        return False
    if len(segmentos) == SEGMENTOS_DA_PROPRIEDADE:
        return segmentos[0] == "nos" and segmentos[2] == "propriedades" and segmentos[3] in PROPRIEDADES_DA_PROMOCAO
    valor = item.value if isinstance(item.value, Mapping) else {}
    return item.op == OperacaoPatch.ADD and segmentos[:1] == ["arestas"] and valor.get("tipo") == TipoAresta.VALE_PARA.value


def fecha_o_goal(operacoes: Sequence[ItemPatch], goal: str) -> bool:
    """O lote conclui o Goal com o commit integrado: escreve `status: concluido` e `integrado_em`."""
    escritas = {item.path: item.value for item in operacoes if item.op != OperacaoPatch.REMOVE}
    concluido = escritas.get(f"/nos/{goal}/propriedades/{CAMPO_STATUS}") == STATUS_CONCLUIDO
    return concluido and bool(escritas.get(f"/nos/{goal}/propriedades/{a.CAMPO_INTEGRADO_EM}"))


def modo_do_goal(estado: GrafoEstado, goal: str) -> str:
    """O `modo` da configuração do laço no Goal; vazio quando ele não a tem."""
    no = estado.nos.get(goal)
    conducao = no.propriedades.get(a.CAMPO_CONDUCAO) if no is not None else None
    return str(conducao.get("modo", "")) if isinstance(conducao, Mapping) else ""


def arestas_do_lote(operacoes: Sequence[ItemPatch]) -> tuple[Aresta, ...]:
    """As arestas que o lote cria, como (tipo, origem, destino)."""
    valores = (item.value for item in operacoes if item.op == OperacaoPatch.ADD and item.path.startswith("/arestas/"))
    return tuple((str(v.get("tipo", "")), str(v.get("origem_id", "")), str(v.get("destino_id", ""))) for v in valores if isinstance(v, Mapping))


@dataclass(frozen=True)
class PortaDaMemoria:
    """O que a porta do `vale_para` precisa saber do lote: o Goal, o alcance dele, o modo e se o lote o fecha."""

    goal: str
    alcance: AlcanceDoGoal
    estado: GrafoEstado
    modo: str
    fecha: bool
    tipos_novos: Mapping[str, TipoNo] = field(default_factory=dict)
    novas: tuple[Aresta, ...] = ()

    @classmethod
    def montar(
        cls, goal: str, estado: GrafoEstado, alcance: AlcanceDoGoal, *, operacoes: Sequence[ItemPatch], tipos: Mapping[str, TipoNo]
    ) -> "PortaDaMemoria":
        """A porta do lote: o modo vem do Goal gravado, e o fechamento, das operações do lote."""
        return cls(goal, alcance, estado, modo_do_goal(estado, goal), fecha_o_goal(operacoes, goal), tipos, arestas_do_lote(operacoes))

    def motivo_do_vale_para(self, origem: str, destino: str) -> str:
        """Por que o `vale_para` fica fora da porta; vazio quando o lote fecha o Goal autônomo e promove o aprendizado dele ao Projeto."""
        motivo = self._motivo(origem, destino)
        return f"{RECUSA_BASE} ({motivo})" if motivo else ""

    def _motivo(self, origem: str, destino: str) -> str:
        """A primeira condição da porta que não vale."""
        if not self.fecha:
            return f"o laco so promove no lote que fecha o Goal {self.goal} (status concluido com integrado_em)"
        if self.modo != MODO_AUTONOMO:
            return f"o Goal {self.goal} esta no modo '{self.modo}': so no autonomo o laco promove, e no supervisionado a promocao e do dono"
        if origem not in self.alcance.proprios or self._tipo(origem) != TipoNo.APRENDIZADO:
            return f"'{origem}' nao e um Aprendizado que o orquestrador criou no Goal {self.goal}"
        if destino not in self.alcance.acima or self._tipo(destino) != TipoNo.PROJETO:
            return f"'{destino}' nao e o Projeto acima do Goal {self.goal}"
        return ""

    def _tipo(self, id_no: str) -> TipoNo | None:
        """O tipo do nó, entre os que o lote cria e os já gravados."""
        no = self.estado.nos.get(id_no)
        return self.tipos_novos.get(id_no) or (no.tipo if no is not None else None)

    def motivo_do_substitui(self, origem: str, destino: str) -> str:
        """Por que o `substitui` fica fora da porta; vazio quando o Aprendizado do Goal absorve um vigente do Projeto e deriva das origens dele."""
        motivo = self._motivo_da_consolidacao(origem, destino)
        return f"a aresta 'substitui' consolida memoria, e so a porta da consolidacao a abre ({motivo})" if motivo else ""

    def deriva_da_origem_absorvida(self, origem: str, destino: str) -> bool:
        """O `deriva_de` vai do Aprendizado do Goal à origem de um aprendizado que o mesmo lote substitui."""
        if origem not in self.alcance.proprios or self._tipo(origem) != TipoNo.APRENDIZADO:
            return False
        absorvidos = [alvo for tipo, de, alvo in self.novas if tipo == TipoAresta.SUBSTITUI.value and de == origem]
        return any(destino in self._origens_de(alvo) for alvo in absorvidos)

    def _motivo_da_consolidacao(self, origem: str, destino: str) -> str:
        """A primeira condição da consolidação que não vale."""
        alvo = self.estado.nos.get(destino)
        if origem not in self.alcance.proprios or self._tipo(origem) != TipoNo.APRENDIZADO:
            return f"'{origem}' nao e um Aprendizado que o orquestrador criou no Goal {self.goal}"
        if alvo is None or alvo.tipo != TipoNo.APRENDIZADO:
            return f"'{destino}' nao e um Aprendizado ja gravado"
        if self._e_global(alvo) or not self._e_do_projeto(destino):
            return f"'{destino}' nao e um aprendizado do Projeto do Goal {self.goal}: o global e o de outro Projeto nao se consolidam"
        if self._tem_substituto_em_pe(destino):
            return f"'{destino}' ja tem um substituto"
        faltam = sorted(self._origens_de(destino) - {alvo_ for tipo, de, alvo_ in self.novas if tipo == TipoAresta.DERIVA_DE.value and de == origem})
        return f"o consolidado '{origem}' deriva de todas as origens de '{destino}': faltam {', '.join(faltam)}" if faltam else ""

    def _tem_substituto_em_pe(self, id_no: str) -> bool:
        """Algum `substitui` chega no aprendizado de um substituto que nenhuma conferência retirou, a regra de `substitutos_de`."""
        substitutos = (a.origem_id for a in self.estado.arestas.values() if a.tipo == TipoAresta.SUBSTITUI and a.destino_id == id_no)
        return any(self._em_pe(origem) for origem in substitutos)

    def _em_pe(self, id_no: str) -> bool:
        """O Aprendizado gravado que nenhuma conferência retirou."""
        no = self.estado.nos.get(id_no)
        return no is not None and no.tipo == TipoNo.APRENDIZADO and no.propriedades.get(CAMPO_RETIRADO_NA_VERIFICACAO) is None

    @staticmethod
    def _e_global(alvo: NoGrafo) -> bool:
        """O aprendizado leva a marca global: a promoção é do dono, e o laço não o consolida mesmo que ele ainda valha ao Projeto."""
        return alvo.propriedades.get(CAMPO_ALCANCE) == ALCANCE_GLOBAL

    def _origens_de(self, id_no: str) -> frozenset[str]:
        """Os nós de que o aprendizado já gravado deriva."""
        return frozenset(a.destino_id for a in self.estado.arestas.values() if a.tipo == TipoAresta.DERIVA_DE and a.origem_id == id_no)

    def _e_do_projeto(self, id_no: str) -> bool:
        """O aprendizado vale ao Projeto do Goal: `vale_para` a ele, ou a um Setor legado que ele contém."""
        projetos = {id_ for id_ in self.alcance.acima if self._tipo(id_) == TipoNo.PROJETO}
        destinos = [a.destino_id for a in self.estado.arestas.values() if a.tipo == TipoAresta.VALE_PARA and a.origem_id == id_no]
        return any(id_ in projetos or projetos.intersection(self._projetos_do_setor(id_)) for id_ in destinos)

    def _projetos_do_setor(self, id_no: str) -> tuple[str, ...]:
        """O Projeto que contém o Setor legado; vazio para o que não é Setor."""
        no = self.estado.nos.get(id_no)
        return RastreadorProjetoAncestral().rastrear_todos(id_no, self.estado) if no is not None and no.tipo == TipoNo.SETOR else ()
