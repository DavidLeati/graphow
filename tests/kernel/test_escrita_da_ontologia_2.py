"""T4i2.1 e T4i2.3: a ontologia 2.0.0 entra em vigor e a escrita recusa o legado."""

import pytest

from graphow.core.falhas import ModoFalhaMAST
from graphow.core.ontologia import TIPOS_DA_ESCRITA, TIPOS_LEGADOS, VERSAO_ONTOLOGIA
from graphow.core.types import TipoNo
from tests.apoio_do_livro import (
    gravar_legado,
    kernel_com,
    kernel_com_goal_conduzido,
    kernel_com_sessao,
    lote_da_memoria,
    lote_do_projeto,
    no,
    aresta,
    propriedade,
    submeter,
    submeter_como_orquestrador,
)

LEGADOS = ("Constraint", "Note", "Setor", "Run", "Governanca")
PAR_INVALIDO = ModoFalhaMAST.PAR_DE_ARESTA_INVALIDO.value


def test_a_versao_da_ontologia_e_a_2_0_0_nominal() -> None:
    """T4i2.4: a versao declarada sobe, e as duas tabelas dividem os tipos sem sobra."""
    assert VERSAO_ONTOLOGIA == "2.0.0"
    assert TIPOS_DA_ESCRITA | TIPOS_LEGADOS == frozenset(TipoNo)
    assert not TIPOS_DA_ESCRITA & TIPOS_LEGADOS
    assert {tipo.value for tipo in TIPOS_LEGADOS} == set(LEGADOS)
    assert len(TIPOS_DA_ESCRITA) == 11


@pytest.mark.parametrize("tipo", LEGADOS)
def test_o_humano_nao_cria_no_de_tipo_legado_edge_case(tipo: str) -> None:
    """T4i2.1: criar o tipo legado como humano e recusado, e a mensagem nomeia o tipo e o que usar."""
    kernel = kernel_com(lote_do_projeto())

    recibo = submeter(kernel, (no("legado", tipo), aresta("proj", "legado", "contem")))

    assert not recibo.sucesso
    assert f"tipo legado '{tipo}'" in recibo.mensagem
    assert "use " in recibo.mensagem
    assert "legado" not in kernel.obter_estado().nos


@pytest.mark.parametrize("tipo", LEGADOS)
def test_o_orquestrador_nao_cria_no_de_tipo_legado_edge_case(tipo: str) -> None:
    """T4i2.1: idem como orquestrador, dentro do Goal que ele conduz."""
    kernel = kernel_com_goal_conduzido()

    recibo = submeter_como_orquestrador(kernel, (no("legado", tipo), aresta("goal", "legado", "contem")))

    assert not recibo.sucesso
    assert f"tipo legado '{tipo}'" in recibo.mensagem
    assert "legado" not in kernel.obter_estado().nos


def test_sessao_sob_o_projeto_e_aprendizado_produzido_por_ela_sao_aceitos_nominal() -> None:
    """T4i2.1: a Sessao pendurada no Projeto e o Aprendizado com origem produzido por ela passam."""
    kernel = kernel_com_sessao()
    memoria = (
        *lote_da_memoria("ev", "Evidence", fonte="chamado 1", trecho="x"),
        *lote_da_memoria("apr", "Aprendizado", afirmacao="a", como_aplicar="b"),
        aresta("apr", "ev", "deriva_de"),
        aresta("apr", "proj", "vale_para"),
    )

    recibo = submeter(kernel, memoria)

    assert recibo.sucesso, recibo.mensagem


def test_sessao_nao_produz_task_nem_goal_nem_question_edge_case() -> None:
    """T4i2.3: `produz` de uma Sessao so chega a Aprendizado, Evidence e Decision."""
    kernel = kernel_com_sessao()

    for tipo, extra in (("Task", {}), ("Goal", {}), ("Question", {"status": "aberta"}), ("Artifact", {})):
        recibo = submeter(kernel, (no("novo", tipo, **extra), aresta("sess", "novo", "produz")))
        assert recibo.modo_de_falha == PAR_INVALIDO, (tipo, recibo.mensagem)


def test_motivada_por_e_as_arestas_do_escopo_sao_recusadas_edge_case() -> None:
    """T4i2.3: as quatro arestas do escopo governado nao tem par."""
    kernel = kernel_com_goal_conduzido()
    base = (
        *(no(i, "Task", status="pendente") for i in ("t1", "t2")),
        aresta("goal", "t1", "contem"), aresta("goal", "t2", "contem"),
        no("dec", "Decision", motivo="m"), aresta("goal", "dec", "contem"),
    )
    assert submeter(kernel, base).sucesso
    for tipo in ("motivada_por", "acompanha", "integra", "desfaz"):
        recibo = submeter(kernel, (aresta("t1", "t2", tipo),))
        assert recibo.modo_de_falha == PAR_INVALIDO, (tipo, recibo.mensagem)
    recibo = submeter(kernel, (aresta("t1", "dec", "motivada_por"),))
    assert recibo.modo_de_falha == PAR_INVALIDO


def test_contem_por_setor_e_vale_para_setor_sao_recusados_edge_case() -> None:
    """T4i2.3: com um Setor legado no grafo, `contem` de ou para ele e `vale_para` a ele sao recusados."""
    kernel = kernel_com_sessao()
    gravar_legado(kernel, (no("setor", "Setor"),))
    aprendizado = (
        *lote_da_memoria("ev", "Evidence", fonte="chamado 1", trecho="x"),
        *lote_da_memoria("apr", "Aprendizado", afirmacao="a", como_aplicar="b"),
        aresta("apr", "ev", "deriva_de"),
    )
    assert submeter(kernel, aprendizado).sucesso

    assert submeter(kernel, (aresta("proj", "setor", "contem"),)).modo_de_falha == PAR_INVALIDO
    assert submeter(kernel, (aresta("setor", "sess", "contem"),)).modo_de_falha == PAR_INVALIDO
    assert submeter(kernel, (aresta("apr", "setor", "vale_para"),)).modo_de_falha == PAR_INVALIDO
    assert submeter(kernel, (aresta("apr", "proj", "vale_para"),)).sucesso


def test_ocorreu_em_e_recusado_edge_case() -> None:
    """T4i2.3: `ocorreu_em` (Run para Sessao) nao tem par; o Run nem nasce."""
    kernel = kernel_com_sessao()
    gravar_legado(kernel, (no("run", "Run"),))

    assert submeter(kernel, (aresta("run", "sess", "ocorreu_em"),)).modo_de_falha == PAR_INVALIDO


def test_editar_e_remover_no_legado_seguem_aceitos_ao_humano_nominal() -> None:
    """T4i2.2 em miniatura: o humano move o no legado e apaga o Projeto antigo com o que pende dele."""
    kernel = kernel_com(lote_do_projeto("proj"))
    gravar_legado(kernel, (no("setor", "Setor"), aresta("proj", "setor", "contem"), no("sess-a", "Sessao"),
                           aresta("setor", "sess-a", "contem")))

    assert submeter(kernel, (propriedade("sess-a", "pos_x", 10),)).sucesso
    assert submeter(kernel, (propriedade("setor", "pos_x", 5),)).sucesso
    remocao = submeter(kernel, (
        *(_remover(i) for i in ("sess-a", "setor", "proj")),
    ))
    assert remocao.sucesso, remocao.mensagem
    assert not {"proj", "setor", "sess-a"} & set(kernel.obter_estado().nos)


def _remover(id_no: str):  # type: ignore[no-untyped-def]
    """A remocao de um no inteiro."""
    from graphow.kernel.patch_models import ItemPatch, OperacaoPatch

    return ItemPatch(op=OperacaoPatch.REMOVE, path=f"/nos/{id_no}")


def test_o_papel_do_orquestrador_nao_cria_setor_sessao_constraint_nem_note_edge_case() -> None:
    """O contrato do orquestrador fica so com a forma nova: sem Setor, Sessao, Constraint nem Note."""
    from graphow.kernel.papel_do_orquestrador import TIPOS_CRIADOS_PELO_ORQUESTRADOR

    assert not TIPOS_CRIADOS_PELO_ORQUESTRADOR & {TipoNo.SETOR, TipoNo.SESSAO, TipoNo.CONSTRAINT, TipoNo.NOTE}
    assert TIPOS_CRIADOS_PELO_ORQUESTRADOR <= TIPOS_DA_ESCRITA
