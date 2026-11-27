"""T4k1.1 e T4k1.2: a vista do Projeto e a do Goal antigo, lidas do recorte, mostram o livro-razão e resumem o legado."""

from collections import Counter
from collections.abc import Iterator
from pathlib import Path

import pytest

from graphow.context.memoria import aprendizados_vigentes
from graphow.core.types import TipoAresta, TipoNo
from graphow.kernel.composicao import abrir_kernel_sqlite
from graphow.kernel.write_kernel import WriteKernel
from graphow.mcp.ferramentas_leitura import FerramentasLeitura
from graphow.mcp.identidade_sessao import IdentidadeSessaoMCP
from graphow.mcp.submissao import ContextoFerramentaMCP
from graphow.projection.graph_view import GrafoView
from graphow.storage.sqlite_store import SQLiteEventStore
from tests.compat.test_alcance_do_recorte import _projeto_dos_vigentes
from tests.compat.test_banco_real import _contar_eventos_sql, _evento_de, _ler_manifesto, _ler_registros

ORCAMENTO_SEM_CORTE: int = 50000
LEGADOS_DO_PROJETO: tuple[str, ...] = ("Setor", "Run", "Note", "Constraint")
CONTENCAO: frozenset[TipoAresta] = frozenset({TipoAresta.CONTEM, TipoAresta.PRODUZ, TipoAresta.DECOMPOE})
TIPOS_DA_MEMORIA: frozenset[TipoNo] = frozenset({TipoNo.APRENDIZADO, TipoNo.DECISION, TipoNo.EVIDENCE})


@pytest.fixture(scope="module")
def recorte(tmp_path_factory: pytest.TempPathFactory) -> Iterator[tuple[WriteKernel, Path, int]]:
    """O recorte inteiro num banco descartável, aberto uma vez por módulo, e o total de eventos que ele tem."""
    banco = tmp_path_factory.mktemp("vista_no_recorte") / "graphow.db"
    eventos = [_evento_de(registro) for registro in _ler_registros()]
    with SQLiteEventStore(banco) as store:
        store.append_eventos(eventos)
    store, kernel = abrir_kernel_sqlite(banco)
    try:
        yield kernel, banco, len(eventos)
    finally:
        store.fechar()


def _ler_vista(kernel: WriteKernel, id_alvo: str) -> str:
    """O conteúdo de `ler_vista` na sessão do humano, sem corte de orçamento."""
    contexto = ContextoFerramentaMCP(kernel=kernel, identidade=IdentidadeSessaoMCP.criar("compat", "humano"))
    resposta = FerramentasLeitura(contexto).ler_vista({"id_alvo": id_alvo, "orcamento_tokens": ORCAMENTO_SEM_CORTE})
    assert resposta["sucesso"] is True
    return str(resposta["conteudo"])


def _pendem_de(view: GrafoView, id_raiz: str) -> dict[str, TipoNo]:
    """Tudo o que pende da raiz por contenção, contado aqui de forma independente do código da vista."""
    filhos: dict[str, list[str]] = {}
    for aresta in view.estado.arestas.values():
        if aresta.tipo in CONTENCAO:
            filhos.setdefault(aresta.origem_id, []).append(aresta.destino_id)
    vistos, pilha = {id_raiz}, [id_raiz]
    while pilha:
        for filho in filhos.get(pilha.pop(), ()):
            if filho not in vistos:
                vistos.add(filho)
                pilha.append(filho)
    vistos.discard(id_raiz)
    return {id_no: view.estado.nos[id_no].tipo for id_no in vistos}


def _projeto_com_mais_nos(view: GrafoView) -> str:
    """O Projeto cuja subárvore tem mais nós."""
    projetos = view.listar_nos_por_tipo(TipoNo.PROJETO)
    return max(projetos, key=lambda projeto: (len(_pendem_de(view, projeto.id)), projeto.id)).id


def _linha_do_legado(conteudo: str) -> str:
    """A linha de contagem que a vista do Projeto traz sob o título do legado."""
    linhas = conteudo.splitlines()
    return linhas[linhas.index("## Legado no log (fora desta vista)") + 1]


def test_vista_do_projeto_lista_goals_e_sessoes_com_memoria_sem_run_nem_setor_nominal(recorte: tuple[WriteKernel, Path, int]) -> None:
    """T4k1.1: o Projeto com mais nós lista os Goals e as sessões com memória, e não traz Run nem Setor."""
    kernel, banco, total = recorte
    view = kernel.obter_view()
    projeto = _projeto_com_mais_nos(view)
    pendentes = _pendem_de(view, projeto)

    conteudo = _ler_vista(kernel, projeto)

    goals = [id_no for id_no, tipo in pendentes.items() if tipo == TipoNo.GOAL]
    assert goals and all(f"- [{id_goal}]" in conteudo for id_goal in goals)
    com_memoria = [id_no for id_no, tipo in pendentes.items() if tipo == TipoNo.SESSAO and _memoria(view, id_no)]
    assert com_memoria and all(f"- [{id_sessao}]" in conteudo for id_sessao in com_memoria)
    legados = [no for no in view.listar_todos_os_nos() if no.tipo in (TipoNo.RUN, TipoNo.SETOR)]
    assert not [no.id for no in legados if f"[{no.id}]" in conteudo]
    assert _contar_eventos_sql(banco) == total


def _memoria(view: GrafoView, id_sessao: str) -> bool:
    """A sessão produziu ao menos um Aprendizado, uma Decision ou uma Evidence."""
    return any(
        view.estado.nos[aresta.destino_id].tipo in TIPOS_DA_MEMORIA
        for aresta in view.estado.arestas.values()
        if aresta.origem_id == id_sessao and aresta.tipo == TipoAresta.PRODUZ
    )


def _linha_esperada(view: GrafoView, id_projeto: str) -> str:
    """A contagem do legado que pende do Projeto, no formato da linha, contada sem o código da vista."""
    pendentes = Counter(tipo.value for tipo in _pendem_de(view, id_projeto).values())
    return ", ".join(f"{pendentes[tipo]} {tipo}" for tipo in LEGADOS_DO_PROJETO if pendentes[tipo])


def test_vista_do_projeto_traz_a_linha_do_legado_com_a_contagem_do_que_pende_dele_nominal(recorte: tuple[WriteKernel, Path, int]) -> None:
    """T4k1.1: a vista do Projeto com mais nós resume o legado numa linha, sem listar nenhum."""
    kernel, _, _ = recorte
    view = kernel.obter_view()
    projeto = _projeto_com_mais_nos(view)

    linha = _linha_do_legado(_ler_vista(kernel, projeto))

    assert _linha_esperada(view, projeto) and linha.startswith(f"- {_linha_esperada(view, projeto)} ")


def test_linhas_do_legado_dos_projetos_somam_as_contagens_do_manifesto_nominal(recorte: tuple[WriteKernel, Path, int]) -> None:
    """T4k1.1: somadas, as linhas do legado dos 44 Projetos dão os Setor, Run, Note e Constraint do manifesto."""
    from graphow.context.contencao import descendentes
    from graphow.context.legado import contar_legado, descrever_legado

    kernel, _, _ = recorte
    view = kernel.obter_view()
    manifesto = _ler_manifesto()["nos_por_tipo"]
    somas: Counter[str] = Counter()
    for projeto in view.listar_nos_por_tipo(TipoNo.PROJETO):
        contagem = contar_legado(descendentes(view, projeto.id))
        assert descrever_legado(contagem) == _linha_esperada(view, projeto.id)
        somas.update({tipo.value: total for tipo, total in contagem.items()})

    assert {tipo: somas[tipo] for tipo in LEGADOS_DO_PROJETO} == {tipo: manifesto[tipo] for tipo in LEGADOS_DO_PROJETO}


def test_vista_do_goal_antigo_le_o_criterio_e_a_restricao_das_constraints_marcadas_como_legado_nominal(recorte: tuple[WriteKernel, Path, int]) -> None:
    """T4k1.2: no Goal antigo do recorte, a Constraint `criterio_aceite` é critério e as outras, restrição, ambos com a marca."""
    kernel, banco, total = recorte
    view = kernel.obter_view()
    vistos = 0
    for goal in view.listar_nos_por_tipo(TipoNo.GOAL):
        escopam = [view.estado.nos[a.origem_id] for a in view.obter_arestas_entrada(goal.id, TipoAresta.ESCOPA)]
        constraints = [no for no in escopam if no.tipo == TipoNo.CONSTRAINT]
        criterios = {no.id for no in constraints if no.obter_propriedade("tipo") == "criterio_aceite"}
        restricoes = {no.id for no in constraints} - criterios
        conteudo = _ler_vista(kernel, goal.id)
        bloco_dos_criterios, _, resto = conteudo.partition("## Criterios de Aceite do Goal")
        secao_dos_criterios = resto.split("\n## ")[0]
        assert all(f"- [{id_no}] [legado]" in secao_dos_criterios for id_no in criterios)
        assert all(f"[{id_no}]" not in bloco_dos_criterios for id_no in criterios), "o criterio nao e restricao"
        assert all(f"- [{id_no}] [legado]" in bloco_dos_criterios for id_no in restricoes)
        vistos += len(constraints)
    assert vistos > 0
    assert _contar_eventos_sql(banco) == total


def test_vista_do_projeto_dos_promovidos_segue_com_a_secao_de_aprendizados_nominal(recorte: tuple[WriteKernel, Path, int]) -> None:
    """T4k1.1: a seção de aprendizados não mudou: o Projeto que contém o Setor dos promovidos a traz, ao lado dos Goals."""
    kernel, banco, total = recorte
    view = kernel.obter_view()
    vigentes = aprendizados_vigentes(view, "")
    projeto = _projeto_dos_vigentes(view, vigentes)

    conteudo = _ler_vista(kernel, projeto)

    assert "## Aprendizados Aplicaveis" in conteudo and f"herdados de {projeto}" in conteudo
    assert "## Goals do Projeto" in conteudo
    assert _contar_eventos_sql(banco) == total
