"""Memória diz de onde veio: o Aprendizado nos três portões.

Um Aprendizado sem `deriva_de` no mesmo lote é recusado como o nó sem aresta de
contenção. O alcance dele é a promoção, e promoção é do humano: nem a
propriedade `alcance` nem a aresta `vale_para` saem da mão de um agente.
"""

import pytest

from graphow.core.falhas import ModoFalhaMAST
from graphow.core.types import NivelAutonomiaProjeto, PapelAutor, TipoAresta, TipoNo
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.kernel.write_kernel import ResultadoSubmissao, WriteKernel
from tests.apoio_do_livro import kernel_com, lote_da_memoria, lote_da_sessao, lote_do_projeto

PAPEIS_DE_AGENTE: tuple[PapelAutor, ...] = (PapelAutor.PLANEJADOR, PapelAutor.EXECUTOR, PapelAutor.REVISOR)
# Registra quem detém `deriva_de`: a origem obrigatória é aresta de proveniência.
PAPEIS_QUE_REGISTRAM: tuple[PapelAutor, ...] = (PapelAutor.EXECUTOR, PapelAutor.REVISOR)  # só o teste da regra do agente (T4i1)


def _no(id_no: str, tipo: TipoNo, **propriedades: str) -> ItemPatch:
    """Operação de criação de nó com rótulo igual ao id."""
    return ItemPatch(
        op=OperacaoPatch.ADD,
        path=f"/nos/{id_no}",
        value={"id": id_no, "tipo": tipo.value, "rotulo": id_no, "propriedades": dict(propriedades)},
    )


def _aresta(origem: str, destino: str, tipo: TipoAresta) -> ItemPatch:
    """Operação de criação de aresta com id derivado das pontas."""
    id_aresta = f"{tipo.value}-{origem}-{destino}"
    return ItemPatch(
        op=OperacaoPatch.ADD,
        path=f"/arestas/{id_aresta}",
        value={"id": id_aresta, "origem_id": origem, "destino_id": destino, "tipo": tipo.value},
    )


def _submeter(kernel: WriteKernel, operacoes: list[ItemPatch], papel: PapelAutor = PapelAutor.HUMANO) -> ResultadoSubmissao:
    """Submete o lote sob o papel informado."""
    dados = DadosPropostaPatch(autor="autor-teste", papel=papel, operacoes=operacoes, justificativa="teste")
    return kernel.submeter_patch(PropostaPatch.criar(dados))


def _kernel_com_sessao(autonomia: str = NivelAutonomiaProjeto.ESTRITO.value) -> WriteKernel:
    """Projeto e sessão sob ele, com uma decisão e uma evidência já produzidas pela sessão."""
    return kernel_com((
        *lote_do_projeto(nivel_autonomia=autonomia),
        *lote_da_sessao(),
        *lote_da_memoria("dec-1", "Decision"),
        *lote_da_memoria("ev-1", "Evidence"),
    ))


def _registrar(kernel: WriteKernel, papel: PapelAutor = PapelAutor.HUMANO, **propriedades: str) -> ResultadoSubmissao:
    """Cria o aprendizado 'apr' pendurado na sessão e derivado da decisão."""
    return _submeter(
        kernel,
        [
            _no("apr", TipoNo.APRENDIZADO, como_aplicar="siga a decisao", **propriedades),
            _aresta("sess", "apr", TipoAresta.PRODUZ),
            _aresta("apr", "dec-1", TipoAresta.DERIVA_DE),
        ],
        papel,
    )


def test_aprendizado_sem_origem_e_recusado_ao_humano_edge_case() -> None:
    """Caso de borda: nem o humano registra memória sem dizer de onde veio."""
    kernel = _kernel_com_sessao()
    versao = kernel.obter_estado().versao_log

    recibo = _submeter(kernel, [_no("apr", TipoNo.APRENDIZADO), _aresta("sess", "apr", TipoAresta.PRODUZ)])

    assert recibo.sucesso is False
    assert recibo.modo_de_falha == ModoFalhaMAST.APRENDIZADO_SEM_ORIGEM.value
    assert "deriva_de" in recibo.mensagem
    assert kernel.obter_estado().versao_log == versao


def test_humano_registra_aprendizado_com_origem_nominal() -> None:
    """O humano registra; o portão só exige a origem."""
    kernel = _kernel_com_sessao()

    recibo = _registrar(kernel)

    assert recibo.sucesso, recibo.mensagem
    assert kernel.obter_view().obter_no("apr").tipo == TipoNo.APRENDIZADO


def test_planejador_nao_registra_aprendizado_edge_case() -> None:
    """Caso de borda: quem só planeja não detém a camada de proveniência do trabalho."""
    kernel = _kernel_com_sessao()

    recibo = _registrar(kernel, PapelAutor.PLANEJADOR)

    assert recibo.sucesso is False
    assert recibo.modo_de_falha == ModoFalhaMAST.VIOLACAO_PERMISSAO_PAPEL.value


def test_deriva_de_de_outro_no_no_lote_nao_conta_como_origem_edge_case() -> None:
    """Caso de borda: a origem tem de partir do próprio Aprendizado, e não de outro nó do lote."""
    kernel = _kernel_com_sessao()

    recibo = _submeter(
        kernel,
        [
            _no("apr", TipoNo.APRENDIZADO),
            _aresta("sess", "apr", TipoAresta.PRODUZ),
            _no("apr-2", TipoNo.APRENDIZADO),
            _aresta("sess", "apr-2", TipoAresta.PRODUZ),
            _aresta("apr-2", "dec-1", TipoAresta.DERIVA_DE),
        ],
    )

    assert recibo.modo_de_falha == ModoFalhaMAST.APRENDIZADO_SEM_ORIGEM.value


@pytest.mark.parametrize("papel", PAPEIS_DE_AGENTE)
def test_agente_nao_declara_alcance_ao_registrar_edge_case(papel: PapelAutor) -> None:
    """Caso de borda: escrever `alcance` na criação seria promover o próprio aprendizado."""
    kernel = _kernel_com_sessao()

    recibo = _registrar(kernel, papel, alcance="global")

    assert recibo.sucesso is False
    assert recibo.modo_de_falha == ModoFalhaMAST.VIOLACAO_PERMISSAO_PAPEL.value
    assert "promover_aprendizado" in recibo.mensagem


@pytest.mark.parametrize("papel", PAPEIS_DE_AGENTE)
def test_agente_nao_escreve_alcance_depois_edge_case(papel: PapelAutor) -> None:
    """Caso de borda: a propriedade isolada também é reservada ao humano."""
    kernel = _kernel_com_sessao()
    assert _registrar(kernel).sucesso

    recibo = _submeter(
        kernel,
        [ItemPatch(op=OperacaoPatch.REPLACE, path="/nos/apr/propriedades/alcance", value="global")],
        papel,
    )

    assert recibo.sucesso is False
    assert recibo.modo_de_falha == ModoFalhaMAST.VIOLACAO_PERMISSAO_PAPEL.value


def test_humano_promove_por_propriedade_e_por_aresta_nominal() -> None:
    """A promoção tem duas formas: a marca global e o alcance por Projeto."""
    kernel = _kernel_com_sessao()
    assert _registrar(kernel).sucesso

    global_ = _submeter(kernel, [ItemPatch(op=OperacaoPatch.REPLACE, path="/nos/apr/propriedades/alcance", value="global")])
    por_aresta = _submeter(kernel, [_aresta("apr", "proj", TipoAresta.VALE_PARA)])

    assert global_.sucesso and por_aresta.sucesso
    view = kernel.obter_view()
    assert view.obter_no("apr").obter_propriedade("alcance") == "global"
    assert view.obter_arestas_saida("apr", TipoAresta.VALE_PARA)[0].destino_id == "proj"


@pytest.mark.parametrize("papel", PAPEIS_DE_AGENTE)
def test_agente_nao_cria_vale_para_nem_sob_autonomia_ilimitada_edge_case(papel: PapelAutor) -> None:
    """Caso de borda: a autonomia amplia a estrutura, nunca a promoção de memória."""
    kernel = _kernel_com_sessao(NivelAutonomiaProjeto.ILIMITADO.value)
    assert _registrar(kernel).sucesso

    recibo = _submeter(kernel, [_aresta("apr", "proj", TipoAresta.VALE_PARA)], papel)

    assert recibo.sucesso is False
    assert recibo.modo_de_falha == ModoFalhaMAST.VIOLACAO_PERMISSAO_PAPEL.value


@pytest.mark.parametrize("papel", PAPEIS_DE_AGENTE)
def test_agente_nao_remove_aprendizado_edge_case(papel: PapelAutor) -> None:
    """Caso de borda: memória é substituída ou contradita, nunca apagada por agente."""
    kernel = _kernel_com_sessao()
    assert _registrar(kernel).sucesso

    recibo = _submeter(kernel, [ItemPatch(op=OperacaoPatch.REMOVE, path="/nos/apr")], papel)

    assert recibo.sucesso is False
    assert kernel.obter_view().contem_no("apr") is True


def test_humano_remove_aprendizado_nominal() -> None:
    """A porta segue aberta para quem tem a chave."""
    kernel = _kernel_com_sessao()
    assert _registrar(kernel).sucesso

    assert _submeter(kernel, [ItemPatch(op=OperacaoPatch.REMOVE, path="/nos/apr")]).sucesso is True


def test_substitui_entre_aprendizados_e_contradiz_de_evidencia_passam_no_schema_nominal() -> None:
    """Esquecer é marcar: os dois pares que a vista lê existem na ontologia."""
    kernel = _kernel_com_sessao()
    assert _registrar(kernel).sucesso
    novo = _submeter(
        kernel,
        [
            _no("apr-2", TipoNo.APRENDIZADO),
            _aresta("sess", "apr-2", TipoAresta.PRODUZ),
            _aresta("apr-2", "ev-1", TipoAresta.DERIVA_DE),
            _aresta("apr-2", "apr", TipoAresta.SUBSTITUI),
        ],
    )
    contradicao = _submeter(kernel, [_aresta("ev-1", "apr-2", TipoAresta.CONTRADIZ)])

    assert novo.sucesso, novo.mensagem
    assert contradicao.sucesso, contradicao.mensagem


def test_vale_para_um_no_de_trabalho_e_recusado_pelo_schema_edge_case() -> None:
    """Caso de borda: o alcance é por Projeto; uma Decision não é alcance."""
    kernel = _kernel_com_sessao()
    assert _registrar(kernel).sucesso

    recibo = _submeter(kernel, [_aresta("apr", "dec-1", TipoAresta.VALE_PARA)])

    assert recibo.sucesso is False
    assert recibo.modo_de_falha == ModoFalhaMAST.PAR_DE_ARESTA_INVALIDO.value


def _consolidado(id_novo: str, id_antigo: str) -> list[ItemPatch]:
    """Um Aprendizado produzido pela sessão, derivado da evidência e substituindo o antigo, no mesmo lote."""
    return [
        _no(id_novo, TipoNo.APRENDIZADO),
        _aresta("sess", id_novo, TipoAresta.PRODUZ),
        _aresta(id_novo, "ev-1", TipoAresta.DERIVA_DE),
        _aresta(id_novo, id_antigo, TipoAresta.SUBSTITUI),
    ]


def test_humano_consolida_por_substitui_entre_aprendizados_nominal() -> None:
    """Consolidar é escrever um Aprendizado que substitui outros: quem o registra pode dizê-lo."""
    kernel = _kernel_com_sessao()
    assert _registrar(kernel).sucesso

    recibo = _submeter(kernel, _consolidado("apr-2", "apr"))

    assert recibo.sucesso, recibo.mensagem


def test_a_abertura_de_substitui_vale_so_entre_aprendizados_e_so_para_criar_edge_case() -> None:
    """Caso de borda: Decision -> Decision segue com planejador e humano, e remover a substituição também."""
    kernel = _kernel_com_sessao()
    assert _registrar(kernel).sucesso
    assert _submeter(kernel, _consolidado("apr-2", "apr"), PapelAutor.REVISOR).sucesso

    remocao = _submeter(
        kernel, [ItemPatch(op=OperacaoPatch.REMOVE, path="/arestas/substitui-apr-2-apr")], PapelAutor.REVISOR
    )
    decisao = _submeter(
        kernel,
        [
            _no("dec-2", TipoNo.DECISION),
            _aresta("sess", "dec-2", TipoAresta.PRODUZ),
            _aresta("dec-2", "dec-1", TipoAresta.SUBSTITUI),
        ],
        PapelAutor.EXECUTOR,
    )

    assert remocao.sucesso is False
    assert remocao.modo_de_falha == ModoFalhaMAST.VIOLACAO_PERMISSAO_PAPEL.value
    assert decisao.sucesso is False
    assert decisao.modo_de_falha == ModoFalhaMAST.VIOLACAO_PERMISSAO_PAPEL.value
    assert "pode criar aresta 'substitui'" in str(decisao.mensagem)


def test_origem_criada_e_removida_no_mesmo_lote_nao_conta_edge_case() -> None:
    """Caso de borda: a regra olhava só os `add` do lote, e o Aprendizado nascia sem origem."""
    kernel = _kernel_com_sessao()

    recibo = _submeter(
        kernel,
        [
            _no("apr", TipoNo.APRENDIZADO, como_aplicar="siga a decisao"),
            _aresta("sess", "apr", TipoAresta.PRODUZ),
            _aresta("apr", "dec-1", TipoAresta.DERIVA_DE),
            ItemPatch(op=OperacaoPatch.REMOVE, path="/arestas/deriva_de-apr-dec-1"),
        ],
    )

    assert recibo.sucesso is False
    assert recibo.modo_de_falha == ModoFalhaMAST.APRENDIZADO_SEM_ORIGEM.value


@pytest.mark.parametrize("papel", [PapelAutor.EXECUTOR, PapelAutor.REVISOR])
def test_agente_nao_tira_a_ultima_origem_de_um_aprendizado_edge_case(papel: PapelAutor) -> None:
    """Caso de borda: num lote posterior, o agente removia a `deriva_de` e a memória perdia a origem."""
    kernel = _kernel_com_sessao()
    assert _registrar(kernel).sucesso

    recibo = _submeter(kernel, [ItemPatch(op=OperacaoPatch.REMOVE, path="/arestas/deriva_de-apr-dec-1")], papel)

    assert recibo.sucesso is False
    assert recibo.modo_de_falha == ModoFalhaMAST.APRENDIZADO_SEM_ORIGEM.value
