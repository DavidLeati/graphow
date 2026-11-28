"""T5g.3: o Aprendizado do Goal absorve vigentes do Projeto por `substitui`, e o kernel recusa o resto, mesmo num lote forjado."""

import pytest

from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.kernel.patch_models import ItemPatch
from graphow.kernel.write_kernel import WriteKernel
from tests.apoio_do_livro import gravar_legado
from tests.kernel.apoio_da_memoria_do_goal import (
    aprendizado,
    aresta,
    contrato,
    kernel_da_memoria_do_goal,
    no,
    propriedade,
    recusado,
    submeter,
)

RECUSA: str = "'substitui' consolida memoria"
DERIVA_DE_DEC: ItemPatch = aresta("apr", "dec-s", TipoAresta.DERIVA_DE)


def _com_vigentes() -> WriteKernel:
    """O cenario da memoria com varios vigentes de origens diferentes: do Projeto, de um Setor legado, global e de outro Projeto."""
    kernel = kernel_da_memoria_do_goal()
    humano = [
        *(no(f"{id_}", TipoNo.APRENDIZADO, {"afirmacao": id_, "como_aplicar": "x"}) for id_ in ("apr-g", "apr-o", "apr-p2")),
        *(aresta("sess", id_, TipoAresta.PRODUZ) for id_ in ("apr-g", "apr-o", "apr-p2")),
        *(aresta(id_, "dec-s", TipoAresta.DERIVA_DE) for id_ in ("apr-g", "apr-o", "apr-p2")),
        aresta("apr-h", "proj", TipoAresta.VALE_PARA), aresta("apr-o", "outro", TipoAresta.VALE_PARA),
        aresta("apr-p2", "proj", TipoAresta.VALE_PARA), propriedade("apr-g", "alcance", "global"),
    ]
    recibo = submeter(kernel, humano, PapelAutor.HUMANO)
    assert recibo.sucesso, recibo.mensagem
    return kernel


def _consolidacao(*absorvidos: str, origens: tuple[str, ...] = ("dec-s",)) -> list[ItemPatch]:
    """O Aprendizado `apr` do Goal, que substitui os absorvidos e deriva das origens dadas."""
    return [*aprendizado("apr"), *(aresta("apr", absorvido, TipoAresta.SUBSTITUI) for absorvido in absorvidos),
            *(aresta("apr", origem, TipoAresta.DERIVA_DE) for origem in origens)]


def test_o_aprendizado_do_goal_absorve_dois_vigentes_do_projeto_e_deriva_das_origens_deles_nominal() -> None:
    """T5g.3: o `substitui` do Aprendizado do Goal para vigentes do Projeto, com o `deriva_de` para a origem de fora do Goal, entra."""
    kernel = _com_vigentes()

    recibo = submeter(kernel, _consolidacao("apr-h", "apr-p2"))

    assert recibo.sucesso, recibo.mensagem
    view = kernel.obter_view()
    assert {a.destino_id for a in view.obter_arestas_saida("apr", TipoAresta.SUBSTITUI)} == {"apr-h", "apr-p2"}
    assert "dec-s" in {a.destino_id for a in view.obter_arestas_saida("apr", TipoAresta.DERIVA_DE)}


def test_o_vigente_promovido_a_um_setor_legado_conta_como_do_projeto_que_o_contem_nominal() -> None:
    """T5g.1 do kernel: o `vale_para` a um Setor legado do Projeto e do Projeto, como em `alcances_efetivos`."""
    kernel = kernel_da_memoria_do_goal()
    gravar_legado(kernel, (no("setor", TipoNo.SETOR), aresta("proj", "setor", TipoAresta.CONTEM),
                           no("apr-s", TipoNo.APRENDIZADO, {"afirmacao": "s", "como_aplicar": "x"}), aresta("sess", "apr-s", TipoAresta.PRODUZ),
                           aresta("apr-s", "dec-s", TipoAresta.DERIVA_DE), aresta("apr-s", "setor", TipoAresta.VALE_PARA)))

    recibo = submeter(kernel, _consolidacao("apr-s"))

    assert recibo.sucesso, recibo.mensagem


@pytest.mark.parametrize(
    ("absorvido", "trecho"),
    [
        pytest.param("apr-g", "o global e o de outro Projeto nao se consolidam", id="global"),
        pytest.param("apr-o", "o global e o de outro Projeto nao se consolidam", id="de-outro-projeto"),
        pytest.param("apr-novo", "nao e um Aprendizado ja gravado", id="inexistente"),
        pytest.param("dec-h", "nao e um Aprendizado ja gravado", id="nao-e-aprendizado"),
    ],
)
def test_o_kernel_recusa_o_substitui_fora_do_projeto_do_goal_edge_case(absorvido: str, trecho: str) -> None:
    """T5g.3: o global, o de outro Projeto e o que nao e aprendizado gravado ficam fora, num lote forjado."""
    kernel = _com_vigentes()

    resultado = contrato(kernel, _consolidacao(absorvido))

    recusado(resultado, RECUSA)
    assert trecho in (resultado.mensagem_erro or "")


def test_o_kernel_recusa_o_que_ja_tem_substituto_e_o_aprendizado_sem_promocao_edge_case() -> None:
    """T5g.3: o ja substituido (por outro aprendizado, promovido ou nao) e o que nunca foi promovido ao Projeto ficam fora."""
    kernel = _com_vigentes()
    assert submeter(kernel, _consolidacao("apr-h", "apr-p2")).sucesso
    assert submeter(kernel, aprendizado("apr-b", "goal-b-art", goal="goal-b"), goal="goal-b").sucesso

    ja_substituido = contrato(kernel, [*aprendizado("apr-c"), aresta("apr-c", "apr-h", TipoAresta.SUBSTITUI), aresta("apr-c", "dec-s", TipoAresta.DERIVA_DE)])
    sem_promocao = contrato(kernel, [aresta("apr", "apr-b", TipoAresta.SUBSTITUI), aresta("apr", "dec-s", TipoAresta.DERIVA_DE)])

    recusado(ja_substituido, "'apr-h' ja tem um substituto")
    recusado(sem_promocao, "nao e um aprendizado do Projeto do Goal")


def test_o_kernel_recusa_a_consolidacao_sem_as_origens_do_absorvido_edge_case() -> None:
    """T5g.3: o `substitui` sem o `deriva_de` para a origem do absorvido (o `dec-s`) e recusado e diz o que falta."""
    kernel = _com_vigentes()

    resultado = contrato(kernel, _consolidacao("apr-h", "apr-p2", origens=()))

    recusado(resultado, RECUSA)
    assert "faltam dec-s" in (resultado.mensagem_erro or "")


def test_so_o_aprendizado_do_goal_substitui_e_so_a_origem_do_absorvido_entra_pelo_deriva_de_edge_case() -> None:
    """T5g.3: o aprendizado do humano, o de outro Goal e um no qualquer nao abrem a porta; a origem sem `substitui` no lote tambem nao."""
    kernel = _com_vigentes()
    assert submeter(kernel, aprendizado("apr-b", "goal-b-art", goal="goal-b"), goal="goal-b").sucesso

    do_humano = contrato(kernel, [aresta("apr-h", "apr-p2", TipoAresta.SUBSTITUI), aresta("apr-h", "dec-s", TipoAresta.DERIVA_DE)])
    de_outro_goal = contrato(kernel, [aresta("apr-b", "apr-p2", TipoAresta.SUBSTITUI), aresta("apr-b", "dec-s", TipoAresta.DERIVA_DE)])
    origem_solta = contrato(kernel, [*aprendizado("apr"), DERIVA_DE_DEC])

    recusado(do_humano, RECUSA)
    recusado(de_outro_goal, RECUSA)
    recusado(origem_solta, "esta fora do Goal que o lote conduz")


def test_o_kernel_recusa_o_global_que_tambem_vale_ao_projeto_edge_case() -> None:
    """T5o1.1: o aprendizado que o dono promoveu ao global e mantem o `vale_para` ao Projeto continua global: o laco nao o consolida."""
    kernel = _com_vigentes()
    assert submeter(kernel, [propriedade("apr-h", "alcance", "global")], PapelAutor.HUMANO).sucesso

    resultado = contrato(kernel, _consolidacao("apr-h", "apr-p2"))

    recusado(resultado, RECUSA)
    assert "o global e o de outro Projeto nao se consolidam" in (resultado.mensagem_erro or "")


def test_a_consolidacao_retirada_nao_trava_a_seguinte_edge_case() -> None:
    """T5o1.2: com a C1 retirada pela conferencia, uma C2 dos mesmos vigentes passa o kernel (a C1 nao e substituto em pe)."""
    kernel = _com_vigentes()
    assert submeter(kernel, _consolidacao("apr-h", "apr-p2")).sucesso
    assert submeter(kernel, [propriedade("apr", "retirado_na_verificacao", 2)]).sucesso
    segunda = [*aprendizado("apr2"), aresta("apr2", "apr-h", TipoAresta.SUBSTITUI), aresta("apr2", "apr-p2", TipoAresta.SUBSTITUI),
               aresta("apr2", "dec-s", TipoAresta.DERIVA_DE)]

    resultado = contrato(kernel, segunda)

    assert resultado.aprovado, resultado.mensagem_erro
