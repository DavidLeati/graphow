"""Os alcances efetivos: o `vale_para` de um Setor conta como o Projeto que o contém (T4o1, item 1)."""

from dataclasses import replace

from graphow.context.alcance_do_aprendizado import (
    alcances_efetivos,
    motivo_de_recusa_do_alvo,
    projeto_de_origem,
    projetos_de_alcance,
)
from graphow.context.memoria import ALCANCE_GLOBAL, alcances_de
from graphow.core.models import ArestaGrafo, MetadadosTemporais, NoGrafo
from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.kernel.write_kernel import WriteKernel
from graphow.projection.graph_view import GrafoView
from tests.context.cenario_de_alcance import APRENDIZADO, PROJETO_A, SETOR, kernel_do_aprendizado_promovido_ao_setor
from tests.kernel.lotes_sob_o_projeto import aresta, no, submeter


def _aprendizado(view: GrafoView) -> NoGrafo:
    """O aprendizado do cenário, promovido ao Setor."""
    achado = view.obter_no(APRENDIZADO)
    assert achado is not None
    return achado


def test_alcances_de_segue_devolvendo_o_que_esta_gravado_nominal() -> None:
    """`alcances_de` é a leitura do gravado: o Setor continua sendo o Setor."""
    view = kernel_do_aprendizado_promovido_ao_setor().obter_view()

    assert alcances_de(_aprendizado(view), view) == (SETOR,)


def test_alcance_efetivo_do_setor_e_o_projeto_que_o_contem_nominal() -> None:
    """O Setor gravado vale como o Projeto dele, e `projetos_de_alcance` só lista Projetos."""
    view = kernel_do_aprendizado_promovido_ao_setor().obter_view()

    assert alcances_efetivos(_aprendizado(view), view) == (PROJETO_A,)
    assert projetos_de_alcance(_aprendizado(view), view) == (PROJETO_A,)


def test_alcance_efetivo_junta_global_projeto_e_setor_do_mesmo_projeto_sem_repetir_edge_case() -> None:
    """Caso de borda: global fica, o Projeto gravado fica, e o Setor do mesmo Projeto não repete o Projeto."""
    kernel: WriteKernel = kernel_do_aprendizado_promovido_ao_setor()
    assert submeter(kernel, (aresta(APRENDIZADO, PROJETO_A, "vale_para"),)).sucesso
    marca = ItemPatch(op=OperacaoPatch.REPLACE, path=f"/nos/{APRENDIZADO}/propriedades/alcance", value=ALCANCE_GLOBAL)
    dados = DadosPropostaPatch(autor="david", papel=PapelAutor.HUMANO, operacoes=(marca,), justificativa="global")
    assert kernel.submeter_patch(PropostaPatch.criar(dados)).sucesso
    view = kernel.obter_view()

    assert alcances_efetivos(_aprendizado(view), view) == (ALCANCE_GLOBAL, PROJETO_A)
    assert projetos_de_alcance(_aprendizado(view), view) == (PROJETO_A,)


def test_setor_sem_projeto_segue_como_esta_gravado_edge_case() -> None:
    """Caso de borda: o kernel não deixa um Setor solto nascer, mas um banco antigo pode tê-lo; o Setor fica e não conta como Projeto."""
    estado = kernel_do_aprendizado_promovido_ao_setor().obter_view().estado
    solto = NoGrafo(id="setor-solto", tipo=TipoNo.SETOR, rotulo="solto", metadados=MetadadosTemporais.agora())
    vale = ArestaGrafo(
        id="vale-solto", origem_id=APRENDIZADO, destino_id="setor-solto", tipo=TipoAresta.VALE_PARA, metadados=MetadadosTemporais.agora()
    )
    view = GrafoView(replace(estado, nos={**estado.nos, "setor-solto": solto}, arestas={**estado.arestas, "vale-solto": vale}))

    assert alcances_efetivos(_aprendizado(view), view) == (PROJETO_A, "setor-solto")
    assert projetos_de_alcance(_aprendizado(view), view) == (PROJETO_A,)
    assert "nenhum Projeto o contem" in motivo_de_recusa_do_alvo("setor-solto", view)
    assert motivo_de_recusa_do_alvo(PROJETO_A, view) == ""


def test_projeto_de_origem_sobe_produz_e_contem_com_ou_sem_setor_no_caminho_nominal() -> None:
    """A sessão sob o Setor e a sessão pendurada no Projeto chegam ao mesmo Projeto."""
    kernel = kernel_do_aprendizado_promovido_ao_setor()
    lote = (
        no("sess-c", "Sessao"),
        aresta(PROJETO_A, "sess-c", "contem"),
        no("apr-c", "Aprendizado"),
        aresta("sess-c", "apr-c", "produz"),
        aresta("apr-c", "ev-a", "deriva_de"),
    )
    assert submeter(kernel, lote).sucesso
    view = kernel.obter_view()

    assert projeto_de_origem(APRENDIZADO, view) == PROJETO_A
    assert projeto_de_origem("apr-c", view) == PROJETO_A
    assert projeto_de_origem("apr-fantasma", view) == ""
