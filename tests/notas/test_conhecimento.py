"""O arquivo de conhecimento: os vigentes promovidos ao Projeto, em um arquivo so, com limite de tamanho (T5h)."""

from graphow.notas.conhecimento import (
    LIMITE_DO_ARQUIVO_EM_BYTES,
    conhecimento_passa_do_limite,
    texto_do_conhecimento,
    vigentes_do_projeto,
)
from tests.kernel.lotes_sob_o_projeto import submeter
from tests.notas.cenario_de_conhecimento import (
    OUTRO_PROJETO,
    PROJETO,
    aprendizado,
    kernel_com_vigentes_longos,
    kernel_do_cenario,
    promovido_a,
    substitui,
)

INSTANTE: str = "2026-11-28T00:00:00+00:00"


def _ids_citados(texto: str, ids: tuple[str, ...]) -> list[str]:
    """Os ids na ordem em que o texto traz as entradas (o titulo da entrada e o rotulo do no, que e o id)."""
    achados = [(texto.find(f"## {id_no}\n"), id_no) for id_no in ids]
    return [id_no for posicao, id_no in sorted(achados) if posicao >= 0]


def test_so_os_vigentes_do_projeto_entram_do_mais_novo_ao_mais_antigo() -> None:
    """T5h.1: 3 vigentes entram; o substituido, o vencido, o de outro Projeto e o global ficam fora."""
    view = kernel_do_cenario().obter_view()
    todos = ("apr-velho", "apr-vencido", "apr-1", "apr-fora", "apr-global", "apr-2", "apr-3", "apr-novo")

    texto = texto_do_conhecimento(view, PROJETO, instante=INSTANTE)

    assert _ids_citados(texto, todos) == ["apr-3", "apr-2", "apr-1"]


def test_cada_entrada_leva_a_afirmacao_o_como_aplicar_a_origem_e_a_data() -> None:
    """T5h.1: o que a entrada diz vem do no e das arestas."""
    view = kernel_do_cenario().obter_view()

    texto = texto_do_conhecimento(view, PROJETO, instante=INSTANTE)

    assert "- Como aplicar: aplique apr-1" in texto
    assert "- Origem: `dec-1`" in texto
    assert "- Data: 20" in texto
    assert "não edite: regenere com `graphow conhecimento-gerar`" in texto


def test_o_projeto_sem_vigentes_gera_so_o_cabecalho() -> None:
    """Um Projeto sem aprendizado promovido tem arquivo, e ele nao inventa entrada."""
    view = kernel_do_cenario().obter_view()

    texto = texto_do_conhecimento(view, "proj-que-nao-existe", instante=INSTANTE)

    assert "## " not in texto
    assert "Nenhum aprendizado" in texto


def test_com_40_vigentes_longos_o_arquivo_cabe_em_8_kb_e_diz_quantos_ficaram() -> None:
    """T5h.2: os primeiros inteiros, depois so as afirmacoes, depois 'e mais N'."""
    view = kernel_com_vigentes_longos(40).obter_view()

    texto = texto_do_conhecimento(view, PROJETO, instante=INSTANTE)

    assert LIMITE_DO_ARQUIVO_EM_BYTES == 8192
    assert len(texto.encode("utf-8")) <= LIMITE_DO_ARQUIVO_EM_BYTES
    assert conhecimento_passa_do_limite(view, PROJETO, instante=INSTANTE)
    inteiras = texto.count("- Como aplicar:")
    afirmacoes = texto.count("\n- apr-")
    assert 0 < inteiras < 40
    assert afirmacoes > 0
    ficaram = int(texto.rstrip().rsplit("e mais ", 1)[1].split()[0])
    assert inteiras + afirmacoes + ficaram == 40
    assert "## apr-39\n" in texto
    assert "## apr-00\n" not in texto


def test_o_arquivo_que_cabe_nao_passa_do_limite_e_nao_traz_o_e_mais() -> None:
    """T5h.2: a funcao de tamanho diz que nao passou, e nada e cortado."""
    view = kernel_do_cenario().obter_view()

    assert not conhecimento_passa_do_limite(view, PROJETO, instante=INSTANTE)
    assert "e mais" not in texto_do_conhecimento(view, PROJETO, instante=INSTANTE)


def test_o_mesmo_grafo_da_os_mesmos_bytes_em_duas_geracoes() -> None:
    """T5h.4: duas geracoes do mesmo grafo, sem gravar nada entre elas, dao os mesmos bytes."""
    view = kernel_do_cenario().obter_view()

    primeira = texto_do_conhecimento(view, PROJETO, instante=INSTANTE)
    segunda = texto_do_conhecimento(view, PROJETO, instante=INSTANTE)

    assert primeira.encode("utf-8") == segunda.encode("utf-8")


def test_os_aprendizados_a_mais_entram_e_tiram_os_que_absorvem() -> None:
    """Para a T5i: o que o fechamento vai promover entra como se ja valesse, e o absorvido sai."""
    kernel = kernel_do_cenario()
    recibo = submeter(kernel, (*aprendizado("apr-proposto"), *substitui("apr-proposto", "apr-1")))
    assert recibo.sucesso, recibo.mensagem
    view = kernel.obter_view()

    sem = texto_do_conhecimento(view, PROJETO, instante=INSTANTE)
    com = texto_do_conhecimento(view, PROJETO, instante=INSTANTE, a_mais=("apr-proposto",))

    assert "## apr-proposto\n" not in sem
    assert _ids_citados(com, ("apr-proposto", "apr-3", "apr-2", "apr-1")) == ["apr-proposto", "apr-3", "apr-2"]


def test_o_projeto_de_outro_nao_recebe_o_aprendizado() -> None:
    """Um Projeto nunca recebe o aprendizado de outro sem promocao global."""
    view = kernel_do_cenario().obter_view()

    texto = texto_do_conhecimento(view, OUTRO_PROJETO, instante=INSTANTE)

    assert _ids_citados(texto, ("apr-fora", "apr-1", "apr-global")) == ["apr-fora"]



def test_o_global_que_mantem_o_vale_para_ao_projeto_fica_fora_do_arquivo_e_da_contagem_edge_case() -> None:
    """T5o1.1: o dono promoveu ao global e a tela manteve o `vale_para`: nao e do laco, nem entre os vigentes do Projeto."""
    kernel = kernel_do_cenario()
    operacoes = (*aprendizado("apr-promovido-global", alcance="global"), *promovido_a("apr-promovido-global"))
    assert submeter(kernel, operacoes).sucesso
    view = kernel.obter_view()

    texto = texto_do_conhecimento(view, PROJETO, instante=INSTANTE)
    vigentes = vigentes_do_projeto(view, PROJETO, instante=INSTANTE)

    assert "apr-promovido-global" not in texto
    assert [no.id for no in vigentes] == ["apr-3", "apr-2", "apr-1"]
