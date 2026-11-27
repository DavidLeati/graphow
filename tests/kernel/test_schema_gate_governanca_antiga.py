"""T4j3.3: o SchemaGate já não confere a forma da governança antiga, e segue conferindo o `modo` do Projeto."""

from typing import Any

import pytest

from graphow.core.falhas import ModoFalhaMAST
from graphow.core.models import GrafoEstado, NoGrafo
from graphow.core.types import PapelAutor, TipoNo
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch, ResultadoValidacao
from graphow.kernel.schema_gate import SchemaGate

ID_DO_NO_ANTIGO: str = "governanca-global"
CONFIGURACOES_QUE_A_FORMA_RECUSAVA: tuple[Any, ...] = (
    {"preset": "inexistente"},
    {"personalizada": {"integracao": "arbitro"}},
    "texto",
    [1],
)


def _validar(estado: GrafoEstado, *operacoes: ItemPatch) -> ResultadoValidacao:
    """Passa o lote pelo SchemaGate sob o papel humano."""
    dados = DadosPropostaPatch(autor="david", papel=PapelAutor.HUMANO, operacoes=operacoes)
    return SchemaGate().validar(PropostaPatch.criar(dados), estado)


def _criar(id_no: str, tipo: TipoNo, propriedades: dict[str, Any]) -> ItemPatch:
    """Criação de nó com as propriedades dadas."""
    valor = {"id": id_no, "tipo": tipo.value, "rotulo": id_no, "propriedades": propriedades}
    return ItemPatch(op=OperacaoPatch.ADD, path=f"/nos/{id_no}", value=valor)


def _escrever(id_no: str, chave: str, valor: Any) -> ItemPatch:
    """Troca de uma propriedade de nó."""
    return ItemPatch(op=OperacaoPatch.REPLACE, path=f"/nos/{id_no}/propriedades/{chave}", value=valor)


def _estado() -> GrafoEstado:
    """Estado com o nó Governanca antigo e um Projeto já criados."""
    return GrafoEstado(
        nos={
            ID_DO_NO_ANTIGO: NoGrafo(id=ID_DO_NO_ANTIGO, tipo=TipoNo.GOVERNANCA, rotulo="global"),
            "proj": NoGrafo(id="proj", tipo=TipoNo.PROJETO, rotulo="proj"),
        }
    )


@pytest.mark.parametrize("valor", CONFIGURACOES_QUE_A_FORMA_RECUSAVA)
def test_o_humano_edita_o_no_governanca_antigo_sem_recusa_de_forma_edge_case(valor: Any) -> None:
    """T4j3.3: preset e personalizada fora do domínio, que a forma recusava, passam no nó antigo."""
    estado = _estado()

    assert _validar(estado, _escrever(ID_DO_NO_ANTIGO, "preset", valor)).aprovado
    assert _validar(estado, _escrever(ID_DO_NO_ANTIGO, "personalizada", valor)).aprovado


@pytest.mark.parametrize("valor", CONFIGURACOES_QUE_A_FORMA_RECUSAVA)
def test_a_propriedade_governanca_do_projeto_e_comum_edge_case(valor: Any) -> None:
    """T4j3.3: na criação e na escrita, a `governanca` do Projeto aceita qualquer valor."""
    assert _validar(GrafoEstado(), _criar("p", TipoNo.PROJETO, {"governanca": valor})).aprovado
    assert _validar(_estado(), _escrever("proj", "governanca", valor)).aprovado


def test_criar_um_no_governanca_e_recusado_pelo_tipo_e_nao_pela_forma_edge_case() -> None:
    """T4i2: o tipo é legado; a recusa é a do tipo, com o modo `tipo_legado`, e não a de uma configuração malformada."""
    resultado = _validar(GrafoEstado(), _criar("gov-qualquer", TipoNo.GOVERNANCA, {"preset": "inexistente"}))

    assert not resultado.aprovado
    assert resultado.modo == ModoFalhaMAST.TIPO_LEGADO
    assert "preset" not in str(resultado.mensagem_erro)


@pytest.mark.parametrize("modo", ["autonomo", "supervisionado"])
def test_o_modo_valido_do_projeto_passa_nominal(modo: str) -> None:
    """O `modo` do Projeto segue aceito quando é um dos dois."""
    assert _validar(GrafoEstado(), _criar("p", TipoNo.PROJETO, {"modo": modo})).aprovado
    assert _validar(_estado(), _escrever("proj", "modo", modo)).aprovado


def test_o_modo_invalido_do_projeto_segue_recusado_edge_case() -> None:
    """Caso de borda: o `modo` fora dos dois é recusado na criação e na escrita, com o assunto certo."""
    for resultado in (
        _validar(GrafoEstado(), _criar("p", TipoNo.PROJETO, {"modo": "livre"})),
        _validar(_estado(), _escrever("proj", "modo", "livre")),
    ):
        assert not resultado.aprovado
        assert resultado.modo == ModoFalhaMAST.ESTRUTURA_INCOMPLETA
        assert "Modo do Projeto inválido" in str(resultado.mensagem_erro)
