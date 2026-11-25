"""A vista de retomada traz o que foi promovido, com a sessão pendurada no Projeto ou sob um Setor (T4o1.4, leitor da promoção)."""

from graphow.harness.retomada import PedidoDeRetomada, montar_vista_de_retomada
from graphow.kernel.write_kernel import WriteKernel
from tests.kernel.lotes_sob_o_projeto import aresta, kernel_com, no, submeter


def _kernel() -> WriteKernel:
    """Projeto com dois Setores, o aprendizado promovido a um deles e outro promovido ao Projeto."""
    return kernel_com(
        (
            no("proj", "Projeto"),
            no("setor-1", "Setor"),
            aresta("proj", "setor-1", "contem"),
            no("setor-2", "Setor"),
            aresta("proj", "setor-2", "contem"),
            no("sess-antes", "Sessao", status="concluida"),
            aresta("setor-1", "sess-antes", "contem"),
            no("dec-1", "Decision"),
            aresta("sess-antes", "dec-1", "produz"),
            no("apr-do-setor", "Aprendizado", como_aplicar="aplique no setor"),
            aresta("sess-antes", "apr-do-setor", "produz"),
            aresta("apr-do-setor", "dec-1", "deriva_de"),
            aresta("apr-do-setor", "setor-1", "vale_para"),
            no("apr-do-projeto", "Aprendizado", como_aplicar="aplique no projeto"),
            aresta("sess-antes", "apr-do-projeto", "produz"),
            aresta("apr-do-projeto", "dec-1", "deriva_de"),
            aresta("apr-do-projeto", "proj", "vale_para"),
        )
    )


def _vista(kernel: WriteKernel, id_sessao: str, id_setor: str) -> str:
    """A vista de retomada da sessão, dita a partir do contêiner dela."""
    pedido = PedidoDeRetomada(view=kernel.obter_view(), id_sessao=id_sessao, id_setor=id_setor)
    return "\n".join(montar_vista_de_retomada(pedido))


def test_sessao_pendurada_no_projeto_recebe_o_promovido_ao_setor_e_ao_projeto_nominal() -> None:
    """A sessão da forma C pende do Projeto: o hook passa o Projeto como contêiner, e o promovido ao Setor chega por herança."""
    kernel = _kernel()
    assert submeter(kernel, (no("sess-nova", "Sessao"), aresta("proj", "sess-nova", "contem"))).sucesso

    texto = _vista(kernel, "sess-nova", "proj")

    assert "[apr-do-projeto]" in texto
    assert "[apr-do-setor]" in texto


def test_sessao_sob_outro_setor_do_projeto_recebe_o_promovido_ao_setor_vizinho_nominal() -> None:
    """A promoção para o Setor vale para o Projeto que o contém: um Setor irmão a herda."""
    kernel = _kernel()
    assert submeter(kernel, (no("sess-nova", "Sessao"), aresta("setor-2", "sess-nova", "contem"))).sucesso

    texto = _vista(kernel, "sess-nova", "setor-2")

    assert "[apr-do-setor]" in texto
