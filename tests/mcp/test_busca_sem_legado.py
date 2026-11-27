"""T4k1.3: `buscar` não devolve nó de tipo legado por omissão; com o tipo pedido em `tipos_no`, devolve."""

from graphow.mcp.server import GraphowMCPServer
from tests.apoio_do_livro import aresta, gravar_legado, kernel_com, legado_produzido_pela_sessao, lote_da_memoria, lote_da_sessao, lote_do_projeto, no
from tests.mcp.apoio_goal_do_gerente import servidor_do_humano

LEGADOS: tuple[tuple[str, str], ...] = (
    ("Run", "run-cache"), ("Setor", "setor-cache"), ("Note", "nota-cache"), ("Constraint", "restr-cache"), ("Governanca", "gov-cache"),
)


def _servidor() -> GraphowMCPServer:
    """O servidor do humano sobre um grafo com um Aprendizado e um nó de cada tipo legado, todos casando `cache`."""
    kernel = kernel_com((
        *lote_do_projeto(), *lote_da_sessao(),
        *lote_da_memoria("ev-1", "Evidence", fonte="chamado", trecho="x"),
        *lote_da_memoria("apr-cache", "Aprendizado", afirmacao="cache expira", como_aplicar="confira o ttl"),
        aresta("apr-cache", "ev-1", "deriva_de"),
    ))
    gravar_legado(kernel, (
        *(op for tipo, id_no in LEGADOS for op in legado_produzido_pela_sessao("sess", id_no, tipo, texto="cache")),
    ))
    return servidor_do_humano(kernel)


def test_busca_sem_tipos_nao_devolve_legado_e_devolve_o_aprendizado_nominal() -> None:
    """T4k1.3: sem `tipos_no`, nenhum Run, Setor, Note, Constraint nem Governanca; o Aprendizado vem."""
    resposta = _servidor().executar_ferramenta("buscar", {"termo": "cache", "limite": 50})

    tipos = {resultado["tipo"] for resultado in resposta["resultados"]}
    assert tipos == {"Aprendizado"}


def test_busca_com_o_tipo_legado_pedido_devolve_o_no_nominal() -> None:
    """T4k1.3: com `tipos_no: ["Setor"]`, o Setor volta; o mesmo para cada tipo legado."""
    servidor = _servidor()
    for tipo, id_no in LEGADOS:
        resposta = servidor.executar_ferramenta("buscar", {"termo": "cache", "tipos_no": [tipo]})

        assert [resultado["id"] for resultado in resposta["resultados"]] == [id_no], tipo
