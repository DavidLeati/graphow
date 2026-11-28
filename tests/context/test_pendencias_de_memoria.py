"""O pedido de memória é projeção: as sessões por condensar, os alcances por consolidar e o que espera promoção (T4f6.1, T4f6.2, T4o3)."""

from graphow.context.fechamento import ACAO_DE_CONDENSACAO
from graphow.context.pendencias_de_memoria import (
    LIMITE_DE_VIGENTES_POR_ALCANCE,
    alcances_lotados_do_ramo,
    alcances_por_consolidar,
    aprendizados_por_promover,
    sessoes_por_condensar,
    tem_trabalho_a_condensar,
)
from graphow.core.orquestracao import ACAO_DE_CONDENSAR, ACAO_DE_CONSOLIDAR
from graphow.kernel.patch_models import ItemPatch
from graphow.kernel.write_kernel import WriteKernel
from tests.apoio_do_livro import gravar_legado
from tests.kernel.lotes_sob_o_projeto import aresta, kernel_com, no, submeter


def _sessao(id_sessao: str, *, status: str = "concluida", com_trabalho: bool = True) -> tuple[ItemPatch, ...]:
    """Sessao pendurada direto no Projeto, com uma Decision produzida quando há trabalho."""
    operacoes = (no(id_sessao, "Sessao", status=status), aresta("proj", id_sessao, "contem"))
    if not com_trabalho:
        return operacoes
    id_decisao = f"dec-{id_sessao}"
    return (*operacoes, no(id_decisao, "Decision"), aresta(id_sessao, id_decisao, "produz"))


def _kernel(*sessoes: tuple[ItemPatch, ...]) -> WriteKernel:
    """Projeto com as sessões dadas."""
    return kernel_com((no("proj", "Projeto"), *(operacao for sessao in sessoes for operacao in sessao)))


def _ids(kernel: WriteKernel) -> list[str]:
    """Ids das sessões do Projeto por condensar, na ordem devolvida."""
    return [sessao.id for sessao in sessoes_por_condensar("proj", kernel.obter_view())]


def test_sessao_encerrada_com_trabalho_e_sem_condensacao_e_pendencia_nominal() -> None:
    """T4f6.1: a sessão `concluida` com trabalho aparece, e a ativa ou sem trabalho não."""
    kernel = _kernel(_sessao("s-feita"), _sessao("s-ativa", status="ativa"), _sessao("s-vazia", com_trabalho=False))

    assert _ids(kernel) == ["s-feita"]


def test_sessao_com_a_note_de_condensacao_nao_e_pendencia_nominal() -> None:
    """T4f6.1: a Note de condensação produzida pela sessão tira a pendência."""
    nota = (
        no("nota", "Note", acao=ACAO_DE_CONDENSACAO, id_alvo="s-1", corpo="vigora dec-s-1"),
        aresta("s-1", "nota", "produz"),
        aresta("nota", "dec-s-1", "deriva_de"),
    )
    kernel = _kernel(_sessao("s-1"), _sessao("s-2"))
    gravar_legado(kernel, nota)

    assert _ids(kernel) == ["s-2"]


def test_as_mais_recentes_vem_primeiro_nominal() -> None:
    """A ordem é a de criação, da mais nova para a mais antiga."""
    kernel = _kernel(_sessao("s-a"), _sessao("s-b"), _sessao("s-c"))

    assert _ids(kernel) == ["s-c", "s-b", "s-a"]


def test_a_sessao_sob_um_setor_do_projeto_tambem_conta_nominal() -> None:
    """O banco do dono guarda as sessões sob o Setor; o Projeto que o contém as pede."""
    kernel = kernel_com((no("proj", "Projeto"),))
    gravar_legado(
        kernel,
        (
            no("setor", "Setor"),
            aresta("proj", "setor", "contem"),
            no("s-velha", "Sessao", status="concluida"),
            aresta("setor", "s-velha", "contem"),
            no("dec-velha", "Decision"),
            aresta("s-velha", "dec-velha", "produz"),
        ),
    )

    assert _ids(kernel) == ["s-velha"]


def test_sessao_de_outro_projeto_nao_aparece_edge_case() -> None:
    """Caso de borda: a pendência é do Projeto que a contém."""
    kernel = _kernel(_sessao("s-1"))
    outro = (no("outro", "Projeto"), no("s-2", "Sessao", status="concluida"), aresta("outro", "s-2", "contem"))
    assert submeter(kernel, (*outro, no("dec-2", "Decision"), aresta("s-2", "dec-2", "produz"))).sucesso

    assert _ids(kernel) == ["s-1"]


def _task_antiga(id_task: str, id_sessao: str, acao: str, status: str) -> tuple[ItemPatch, ...]:
    """Uma Task que o motor reativo abria, já no log: pendurada na sessão por `produz`."""
    return (
        no(id_task, "Task", status=status, acao=acao, id_alvo=id_sessao),
        aresta(id_sessao, id_task, "produz"),
    )


def test_task_antiga_de_condensar_nao_e_lida_nem_conta_como_trabalho_edge_case() -> None:
    """T4f6.1: a Task pendente antiga não é pendência, e sozinha não é trabalho a condensar."""
    kernel = _kernel(_sessao("s-so-task", com_trabalho=False), _sessao("s-com-task"))
    gravar_legado(kernel, _task_antiga("task-condensar-1", "s-so-task", ACAO_DE_CONDENSAR, "pendente"))
    gravar_legado(kernel, _task_antiga("task-condensar-2", "s-com-task", ACAO_DE_CONDENSAR, "concluido"))

    view = kernel.obter_view()
    assert tem_trabalho_a_condensar("s-so-task", view) is False
    assert _ids(kernel) == ["s-com-task"]


def _vigentes(quantidade: int, *, projeto: str = "proj") -> tuple[ItemPatch, ...]:
    """A sessão antiga, a Evidence e `quantidade` aprendizados promovidos ao Projeto (ou ao global)."""
    operacoes = [no("s-velha", "Sessao", status="concluida"), aresta("proj", "s-velha", "contem")]
    operacoes += [no("ev", "Evidence", fonte="chamado 1", trecho="o campo aceita lixo"), aresta("s-velha", "ev", "produz")]
    for numero in range(quantidade):
        id_no = f"apr-{numero:02d}"
        propriedades = {"como_aplicar": "aplique"} | ({"alcance": "global"} if projeto == "global" else {})
        operacoes += [no(id_no, "Aprendizado", **propriedades), aresta("s-velha", id_no, "produz")]
        operacoes.append(aresta(id_no, "ev", "deriva_de"))
        if projeto != "global":
            operacoes.append(aresta(id_no, projeto, "vale_para"))
    return tuple(operacoes)


def _consolidar(kernel: WriteKernel, id_projeto: str = "proj") -> list[tuple[str, int]]:
    """Os alcances por consolidar do Projeto, como (id, quantidade de vigentes)."""
    return [(alcance.id, len(alcance.vigentes)) for alcance in alcances_por_consolidar(id_projeto, kernel.obter_view())]


def test_treze_vigentes_no_projeto_pedem_consolidacao_nominal() -> None:
    """T4f6.2: um a mais que o limite pede, e o pedido diz quantos são."""
    kernel = kernel_com((no("proj", "Projeto"), *_vigentes(LIMITE_DE_VIGENTES_POR_ALCANCE + 1)))

    assert _consolidar(kernel) == [("proj", 13)]


def test_doze_vigentes_nao_pedem_consolidacao_edge_case() -> None:
    """T4f6.2: o limite é o teto que ainda cabe."""
    kernel = kernel_com((no("proj", "Projeto"), *_vigentes(LIMITE_DE_VIGENTES_POR_ALCANCE)))

    assert _consolidar(kernel) == []


def test_substituto_a_espera_de_promocao_tira_o_pedido_edge_case() -> None:
    """T4f6.2: o consolidado já escrito e não promovido é trabalho feito; pedir de novo seria pedir duas vezes."""
    kernel = kernel_com((no("proj", "Projeto"), *_vigentes(LIMITE_DE_VIGENTES_POR_ALCANCE + 1)))
    consolidado = (
        no("apr-novo", "Aprendizado", como_aplicar="aplique tudo"),
        aresta("s-velha", "apr-novo", "produz"),
        aresta("apr-novo", "ev", "deriva_de"),
        aresta("apr-novo", "apr-00", "substitui"),
    )
    assert submeter(kernel, consolidado).sucesso

    assert _consolidar(kernel) == []


def test_substituto_promovido_reduz_a_conta_ao_limite_edge_case() -> None:
    """Promovido o consolidado, os dois absorvidos saem dos vigentes e o alcance volta a 12."""
    kernel = kernel_com((no("proj", "Projeto"), *_vigentes(LIMITE_DE_VIGENTES_POR_ALCANCE + 1)))
    consolidado = (
        no("apr-novo", "Aprendizado", como_aplicar="aplique tudo"),
        aresta("s-velha", "apr-novo", "produz"),
        aresta("apr-novo", "ev", "deriva_de"),
        aresta("apr-novo", "apr-00", "substitui"),
        aresta("apr-novo", "apr-01", "substitui"),
        aresta("apr-novo", "proj", "vale_para"),
    )
    assert submeter(kernel, consolidado).sucesso

    assert _consolidar(kernel) == []


def test_o_global_tambem_e_um_alcance_por_consolidar_nominal() -> None:
    """O alcance global conta os promovidos com a marca global."""
    kernel = kernel_com((no("proj", "Projeto"), *_vigentes(LIMITE_DE_VIGENTES_POR_ALCANCE + 1, projeto="global")))

    assert _consolidar(kernel) == [("global", 13)]


def test_os_lotados_do_ramo_sao_os_de_cada_projeto_sem_repetir_nominal() -> None:
    """T4o4: a passada única da tela sem Projeto dá o que a função por Projeto dá, e o global uma vez só."""
    cheio = (no("proj", "Projeto"), *_vigentes(LIMITE_DE_VIGENTES_POR_ALCANCE + 1))
    kernel = kernel_com((*cheio, no("outro", "Projeto"), no("s-b", "Sessao"), aresta("outro", "s-b", "contem")))
    view = kernel.obter_view()

    do_ramo = [(alcance.id, alcance.rotulo, alcance.vigentes) for alcance in alcances_lotados_do_ramo(view)]

    por_projeto = [alcance for projeto in ("proj", "outro") for alcance in alcances_por_consolidar(projeto, view)]
    assert do_ramo == [(alcance.id, alcance.rotulo, alcance.vigentes) for alcance in por_projeto]
    assert [id_alcance for id_alcance, _, _ in do_ramo] == ["proj"]


def test_o_global_lotado_aparece_uma_vez_nos_lotados_do_ramo_edge_case() -> None:
    """Caso de borda: com vários Projetos, o global lotado não se repete por Projeto."""
    cheio = (no("proj", "Projeto"), no("outro", "Projeto"), *_vigentes(LIMITE_DE_VIGENTES_POR_ALCANCE + 1, projeto="global"))
    view = kernel_com(cheio).obter_view()

    assert [(alcance.id, len(alcance.vigentes)) for alcance in alcances_lotados_do_ramo(view)] == [("global", 13)]


def test_task_antiga_de_consolidar_nao_conta_como_pedido_pendente_edge_case() -> None:
    """T4f6.1: a Task antiga pendente não esconde o alcance lotado."""
    kernel = kernel_com((no("proj", "Projeto"), *_vigentes(LIMITE_DE_VIGENTES_POR_ALCANCE + 1)))
    gravar_legado(kernel, _task_antiga("task-consolidar-1", "s-velha", ACAO_DE_CONSOLIDAR, "pendente"))

    assert _consolidar(kernel) == [("proj", 13)]


def _aprendizado(id_aprendizado: str, sessao: str = "s-1", *, alcance: str = "", **propriedades: str) -> tuple[ItemPatch, ...]:
    """Aprendizado produzido pela sessão, derivado da Decision dela e, se pedido, com alcance."""
    operacoes = (
        no(id_aprendizado, "Aprendizado", como_aplicar="aplique", **propriedades),
        aresta(sessao, id_aprendizado, "produz"),
        aresta(id_aprendizado, f"dec-{sessao}", "deriva_de"),
    )
    return (*operacoes, aresta(id_aprendizado, alcance, "vale_para")) if alcance else operacoes


def _por_promover(kernel: WriteKernel, id_projeto: str = "proj") -> list[str]:
    """Ids dos aprendizados do Projeto que esperam promoção, na ordem devolvida."""
    return [no_.id for no_ in aprendizados_por_promover(id_projeto, kernel.obter_view())]


def test_aprendizado_registrado_e_nao_promovido_espera_promocao_nominal() -> None:
    """O registrado sem alcance espera; o promovido ao Projeto ou a um Setor dele não, e o mais novo vem primeiro."""
    kernel = _kernel(_sessao("s-1"))
    assert submeter(kernel, _aprendizado("apr-velho")).sucesso
    assert submeter(kernel, _aprendizado("apr-novo")).sucesso
    assert submeter(kernel, _aprendizado("apr-no-projeto", alcance="proj")).sucesso
    gravar_legado(kernel, (no("setor", "Setor"), aresta("proj", "setor", "contem"), *_aprendizado("apr-no-setor", alcance="setor")))

    assert _por_promover(kernel) == ["apr-novo", "apr-velho"]


def test_so_os_aprendizados_do_projeto_esperam_aqui_edge_case() -> None:
    """Caso de borda: o aprendizado de outro Projeto não entra na lista deste."""
    kernel = kernel_com(
        (
            no("proj", "Projeto"),
            no("outro", "Projeto"),
            *_sessao("s-1"),
            no("s-o", "Sessao", status="concluida"),
            aresta("outro", "s-o", "contem"),
            no("dec-s-o", "Decision"),
            aresta("s-o", "dec-s-o", "produz"),
        )
    )
    assert submeter(kernel, _aprendizado("apr-daqui")).sucesso
    assert submeter(kernel, _aprendizado("apr-de-la", sessao="s-o")).sucesso

    assert _por_promover(kernel, "proj") == ["apr-daqui"]
    assert _por_promover(kernel, "outro") == ["apr-de-la"]


def test_o_substituido_por_um_promovido_e_o_vencido_nao_esperam_edge_case() -> None:
    """Caso de borda: vigente é o que nenhum promovido substituiu e que não passou da validade."""
    kernel = _kernel(_sessao("s-1"))
    assert submeter(kernel, _aprendizado("apr-velho")).sucesso
    assert submeter(kernel, _aprendizado("apr-vencido", valido_ate="2000-01-01T00:00:00+00:00")).sucesso
    assert submeter(kernel, _aprendizado("apr-novo", alcance="proj")).sucesso
    assert submeter(kernel, (aresta("apr-novo", "apr-velho", "substitui"),)).sucesso

    assert _por_promover(kernel) == []


def test_o_substituto_ainda_nao_promovido_nao_tira_o_antigo_da_espera_edge_case() -> None:
    """Caso de borda: substituir é propor; os dois esperam a promoção."""
    kernel = _kernel(_sessao("s-1"))
    assert submeter(kernel, _aprendizado("apr-velho")).sucesso
    assert submeter(kernel, _aprendizado("apr-novo")).sucesso
    assert submeter(kernel, (aresta("apr-novo", "apr-velho", "substitui"),)).sucesso

    assert _por_promover(kernel) == ["apr-novo", "apr-velho"]


def test_o_retirado_na_verificacao_nao_espera_promocao_edge_case() -> None:
    """T5o1.3: a proposta que a conferencia retirou nao espera promocao; a outra do mesmo Projeto segue esperando."""
    kernel = _kernel(_sessao("s-1"))
    assert submeter(kernel, _aprendizado("apr-falso", retirado_na_verificacao="2")).sucesso
    assert submeter(kernel, _aprendizado("apr-vale")).sucesso

    assert _por_promover(kernel) == ["apr-vale"]
