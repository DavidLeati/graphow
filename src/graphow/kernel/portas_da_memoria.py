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

Todo outro `vale_para` do orquestrador segue recusado. A propriedade `alcance`,
que é a promoção global, nunca é aberta: a reserva do contrato a recusa. As
propriedades de proveniência (`promovido_por`, `promovido_por_papel` e
`promovido_no_goal`) não são reservadas e valem no Aprendizado do Goal.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from graphow.core import aceite as a
from graphow.core.models import GrafoEstado
from graphow.core.modo_do_projeto import MODO_AUTONOMO
from graphow.core.types import TipoAresta, TipoNo
from graphow.kernel.alcance_do_goal import AlcanceDoGoal
from graphow.kernel.patch_models import ItemPatch, OperacaoPatch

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


@dataclass(frozen=True)
class PortaDaMemoria:
    """O que a porta do `vale_para` precisa saber do lote: o Goal, o alcance dele, o modo e se o lote o fecha."""

    goal: str
    alcance: AlcanceDoGoal
    estado: GrafoEstado
    modo: str
    fecha: bool
    tipos_novos: Mapping[str, TipoNo] = field(default_factory=dict)

    @classmethod
    def montar(
        cls, goal: str, estado: GrafoEstado, alcance: AlcanceDoGoal, *, operacoes: Sequence[ItemPatch], tipos: Mapping[str, TipoNo]
    ) -> "PortaDaMemoria":
        """A porta do lote: o modo vem do Goal gravado, e o fechamento, das operações do lote."""
        return cls(goal, alcance, estado, modo_do_goal(estado, goal), fecha_o_goal(operacoes, goal), tipos)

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
