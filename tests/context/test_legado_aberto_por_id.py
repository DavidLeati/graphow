"""T4k1.6: o nó legado aberto pelo id (`ler_vista`, `expandir_no`) segue legível, com a marca de legado."""

from graphow.context.materializer import MaterializadorContexto, RequisicaoVista
from graphow.core.types import PapelAutor
from graphow.kernel.write_kernel import WriteKernel
from tests.apoio_do_livro import (
    aresta,
    gravar_legado,
    kernel_com,
    legado_produzido_pela_sessao,
    lote_da_sessao,
    lote_do_projeto,
    no,
)


def _kernel() -> WriteKernel:
    """Projeto, Setor antigo com uma Sessao, e um Run e uma Constraint que ela produz."""
    kernel = kernel_com(lote_do_projeto())
    gravar_legado(kernel, (
        no("setor-1", "Setor", responsabilidade="bancada"), aresta("proj", "setor-1", "contem"),
        no("sess-1", "Sessao"), aresta("setor-1", "sess-1", "contem"),
        *legado_produzido_pela_sessao("sess-1", "run-1", "Run", modelo="opus"),
        *legado_produzido_pela_sessao("sess-1", "restr-1", "Constraint", tipo="fronteira"),
    ))
    return kernel


def _vista(kernel: WriteKernel, id_alvo: str) -> str:
    """O texto da vista do humano sobre o alvo."""
    requisicao = RequisicaoVista(id_alvo=id_alvo, papel=PapelAutor.HUMANO, orcamento_tokens=4000)
    return MaterializadorContexto().materializar(requisicao, kernel.obter_view()).conteudo_formatado


def test_vista_do_no_legado_abre_com_a_marca_e_as_propriedades_nominal() -> None:
    """T4k1.6: o Run e o Setor abrem pelo id, com o tipo, a marca de legado e o que o nó guarda."""
    kernel = _kernel()

    for id_no, tipo, propriedade in (("run-1", "Run", '"modelo": "opus"'), ("setor-1", "Setor", '"responsabilidade": "bancada"')):
        cabecalho = _vista(kernel, id_no).splitlines()[:3]
        assert f"- Tipo: {tipo} [legado]" in cabecalho[1], cabecalho
        assert propriedade in cabecalho[2]


def test_vista_do_no_da_escrita_nao_leva_a_marca_nominal() -> None:
    """T4k1.6: a Sessao e o Projeto não são legado e não levam a marca."""
    kernel = _kernel()

    assert all("[legado]" not in _vista(kernel, id_no).splitlines()[1] for id_no in ("proj", "sess-1"))


def test_expandir_no_diz_se_o_no_e_legado_nominal() -> None:
    """T4k1.6: a ficha de `expandir_no` do nó legado traz `legado: True`, e a do nó da escrita, `False`."""
    kernel = _kernel()
    materializador = MaterializadorContexto()

    fichas = {id_no: materializador.expandir_no(id_no, kernel.obter_view()) for id_no in ("run-1", "restr-1", "sess-1")}

    assert [fichas[id_no]["legado"] for id_no in ("run-1", "restr-1", "sess-1")] == [True, True, False]
    assert fichas["run-1"]["propriedades"] == {"modelo": "opus"}


def test_sessao_sob_o_setor_antigo_conta_o_legado_em_vez_de_listar_nominal() -> None:
    """T4k1.6: a vista da Sessao do Setor antigo não lista o Run nem a Constraint que ela produziu: conta."""
    conteudo = _vista(_kernel(), "sess-1")

    assert "[run-1]" not in conteudo and "[restr-1]" not in conteudo
    assert "- 1 Run, 1 Constraint " in conteudo
