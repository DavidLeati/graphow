"""A promoção pela tela vale para o Projeto ou para tudo, e o painel diz o Projeto do aprendizado antigo (T4o1.3 da web e T4o1.5)."""

from graphow.core.types import TipoAresta
from graphow.kernel.write_kernel import WriteKernel
from graphow.web.dto import RequisicaoPromocaoDeAprendizado
from graphow.web.rest_memoria_controller import MemoriaWebController
from tests.context.cenario_de_alcance import APRENDIZADO, PROJETO_A, SETOR, kernel_do_aprendizado_promovido_ao_setor
from tests.kernel.lotes_sob_o_projeto import aresta, kernel_com, no


def _kernel_da_sessao_antiga() -> WriteKernel:
    """Projeto, Setor e Sessao antiga com um Aprendizado ainda não promovido."""
    return kernel_com(
        (
            no("proj", "Projeto"),
            no("setor", "Setor"),
            aresta("proj", "setor", "contem"),
            no("sess", "Sessao"),
            aresta("setor", "sess", "contem"),
            no("dec-1", "Decision"),
            aresta("sess", "dec-1", "produz"),
            no("apr-1", "Aprendizado", como_aplicar="faca assim"),
            aresta("sess", "apr-1", "produz"),
            aresta("apr-1", "dec-1", "deriva_de"),
        )
    )


def test_promover_a_um_setor_pela_tela_e_recusado_com_o_id_do_projeto_edge_case() -> None:
    """T4o1.4 na web: o Setor é legado, a mensagem diz o Projeto e nenhum `vale_para` nasce."""
    kernel = _kernel_da_sessao_antiga()
    memoria = MemoriaWebController(kernel)

    recibo = memoria.promover_aprendizado(RequisicaoPromocaoDeAprendizado(id_aprendizado="apr-1", id_alvo="setor"))

    assert recibo.sucesso is False
    assert "'proj'" in recibo.mensagem
    assert kernel.obter_view().obter_arestas_saida("apr-1", TipoAresta.VALE_PARA) == []


def test_promover_ao_projeto_pela_tela_segue_aceito_nominal() -> None:
    """A tela promove ao Projeto e ao global, e só a eles."""
    kernel = _kernel_da_sessao_antiga()
    memoria = MemoriaWebController(kernel)

    no_projeto = memoria.promover_aprendizado(RequisicaoPromocaoDeAprendizado(id_aprendizado="apr-1", id_alvo="proj"))
    global_ = memoria.promover_aprendizado(RequisicaoPromocaoDeAprendizado(id_aprendizado="apr-1", eh_global=True))

    assert no_projeto.sucesso is True and global_.sucesso is True
    assert [a.destino_id for a in kernel.obter_view().obter_arestas_saida("apr-1", TipoAresta.VALE_PARA)] == ["proj"]


def test_painel_diz_o_setor_gravado_e_o_projeto_para_o_qual_o_aprendizado_vale_nominal() -> None:
    """T4o1.5: `/api/memoria` mostra o alcance como está gravado e o Projeto que o contém."""
    memoria = MemoriaWebController(kernel_do_aprendizado_promovido_ao_setor())

    aprendizado = {item.id: item for item in memoria.obter_memoria().aprendizados}[APRENDIZADO]

    assert aprendizado.alcances == (SETOR,)
    assert aprendizado.projetos == (PROJETO_A,)
