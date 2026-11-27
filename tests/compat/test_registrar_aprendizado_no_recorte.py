"""T4o2.7: sobre o recorte da T4b, `registrar_aprendizado` com o id de uma sessao antiga e a origem numa Evidence antiga e aceito."""

from pathlib import Path

from graphow.core.types import TipoAresta, TipoNo
from graphow.kernel.composicao import abrir_kernel_sqlite
from graphow.kernel.write_kernel import WriteKernel
from graphow.mcp.identidade_sessao import IdentidadeSessaoMCP
from graphow.mcp.server import GraphowMCPServer

from tests.compat.test_alcance_do_recorte import _carregar
from tests.compat.test_banco_real import _contar_eventos_sql


def _evidencia_de_uma_sessao_antiga(kernel: WriteKernel) -> tuple[str, str]:
    """O id de uma Sessao do recorte e o de uma Evidence que ela produziu."""
    view = kernel.obter_view()
    for evidencia in view.listar_nos_por_tipo(TipoNo.EVIDENCE):
        for producao in view.obter_arestas_entrada(evidencia.id, TipoAresta.PRODUZ):
            origem = view.obter_no(producao.origem_id)
            if origem is not None and origem.tipo == TipoNo.SESSAO:
                return origem.id, evidencia.id
    raise AssertionError("o recorte nao tem Evidence produzida por uma Sessao")


def test_aprendizado_na_sessao_antiga_com_origem_na_evidencia_antiga_e_aceito_nominal(tmp_path: Path) -> None:
    """T4o2.7: a forma antiga segue aceita: nenhuma Sessao nem Projeto nasce, e o `deriva_de` aponta a Evidence do recorte."""
    banco, total = _carregar(tmp_path)
    store, kernel = abrir_kernel_sqlite(banco)
    try:
        id_sessao, id_evidencia = _evidencia_de_uma_sessao_antiga(kernel)
        sessoes, projetos = (len(kernel.obter_view().listar_nos_por_tipo(tipo)) for tipo in (TipoNo.SESSAO, TipoNo.PROJETO))
        servidor = GraphowMCPServer(kernel, IdentidadeSessaoMCP.criar("compat", "humano"))

        resposta = servidor.executar_ferramenta(
            "registrar_aprendizado",
            {
                "id_sessao": id_sessao,
                "repositorio": str(tmp_path),
                "afirmacao": "A forma antiga segue aceita",
                "como_aplicar": "Registre na sessao que ja existe",
                "origens": [id_evidencia],
            },
        )

        assert resposta["sucesso"] is True, resposta
        view = kernel.obter_view()
        assert [a.destino_id for a in view.obter_arestas_saida(resposta["id_aprendizado"], TipoAresta.DERIVA_DE)] == [id_evidencia]
        assert {a.origem_id for a in view.obter_arestas_entrada(resposta["id_aprendizado"], TipoAresta.PRODUZ)} == {id_sessao}
        assert (len(view.listar_nos_por_tipo(TipoNo.SESSAO)), len(view.listar_nos_por_tipo(TipoNo.PROJETO))) == (sessoes, projetos)
    finally:
        store.fechar()
    assert _contar_eventos_sql(banco) > total
