"""A promoção pela tela vale para o Projeto ou para tudo, e o painel diz o Projeto do aprendizado antigo (T4o1.3 da web e T4o1.5)."""

from graphow.core.types import TipoAresta
from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.kernel.write_kernel import WriteKernel
from graphow.web.dto import RequisicaoPromocaoDeAprendizado
from graphow.web.rest_memoria_controller import MemoriaWebController
from tests.apoio_do_livro import aresta
from tests.web.legado_da_web import gravar, no_rotulado

SETOR: str = "setor-a"
PROJETO_A: str = "proj-a"
APRENDIZADO: str = "apr-a"


def _kernel_da_sessao_antiga() -> WriteKernel:
    """Projeto, Setor e Sessao antiga com um Aprendizado ainda não promovido (o banco antigo, gravado como legado)."""
    kernel = montar_kernel_em_memoria()
    gravar(
        kernel,
        no_rotulado("proj", "Projeto"),
        no_rotulado("setor", "Setor"),
        aresta("proj", "setor", "contem"),
        no_rotulado("sess", "Sessao"),
        aresta("setor", "sess", "contem"),
        no_rotulado("dec-1", "Decision"),
        aresta("sess", "dec-1", "produz"),
        no_rotulado("apr-1", "Aprendizado", como_aplicar="faca assim"),
        aresta("sess", "apr-1", "produz"),
        aresta("apr-1", "dec-1", "deriva_de"),
    )
    return kernel


def _kernel_do_aprendizado_promovido_ao_setor() -> WriteKernel:
    """O Aprendizado da forma antiga, promovido ao Setor por `vale_para`, como o banco do dono o guarda."""
    kernel = montar_kernel_em_memoria()
    gravar(
        kernel,
        no_rotulado(PROJETO_A, "Projeto"),
        no_rotulado(SETOR, "Setor"),
        aresta(PROJETO_A, SETOR, "contem"),
        no_rotulado("sess-a", "Sessao", status="concluida"),
        aresta(SETOR, "sess-a", "contem"),
        no_rotulado("ev-a", "Evidence", fonte="chamado 1", trecho="o campo aceita lixo"),
        aresta("sess-a", "ev-a", "produz"),
        no_rotulado(APRENDIZADO, "Aprendizado", como_aplicar="valide antes de gravar"),
        aresta("sess-a", APRENDIZADO, "produz"),
        aresta(APRENDIZADO, "ev-a", "deriva_de"),
        aresta(APRENDIZADO, SETOR, "vale_para"),
    )
    return kernel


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
    memoria = MemoriaWebController(_kernel_do_aprendizado_promovido_ao_setor())

    aprendizado = {item.id: item for item in memoria.obter_memoria().aprendizados}[APRENDIZADO]

    assert aprendizado.alcances == (SETOR,)
    assert aprendizado.projetos == (PROJETO_A,)
