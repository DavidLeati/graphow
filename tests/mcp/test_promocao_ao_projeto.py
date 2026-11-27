"""A promoção do aprendizado vai ao Projeto, com a sessão sob um Setor ou pendurada direto nele (T4o1.4)."""

from graphow.core.types import TipoAresta
from graphow.kernel.write_kernel import WriteKernel
from graphow.mcp.identidade_sessao import IdentidadeSessaoMCP
from graphow.mcp.server import GraphowMCPServer
from tests.kernel.lotes_sob_o_projeto import aresta, kernel_com, no


def _kernel(*, sessao_sob_o_setor: bool) -> WriteKernel:
    """Projeto com Setor, e uma Sessao sob o Setor (forma antiga) ou direto sob o Projeto (forma C)."""
    pai_da_sessao = "setor" if sessao_sob_o_setor else "proj"
    return kernel_com(
        (
            no("proj", "Projeto"),
            no("setor", "Setor"),
            aresta("proj", "setor", "contem"),
            no("sess", "Sessao"),
            aresta(pai_da_sessao, "sess", "contem"),
            no("dec-1", "Decision"),
            aresta("sess", "dec-1", "produz"),
        )
    )


def _registrar(kernel: WriteKernel) -> tuple[GraphowMCPServer, str]:
    """O servidor humano e o id de um aprendizado que a sessão registrou."""
    servidor = GraphowMCPServer(kernel, IdentidadeSessaoMCP.criar("david", "humano"))
    registro = servidor.executar_ferramenta(
        "registrar_aprendizado", {"afirmacao": "Licao", "como_aplicar": "aplique", "id_sessao": "sess", "repositorio": ".", "origens": ["dec-1"]}
    )
    assert registro["sucesso"] is True, registro
    return servidor, str(registro["id_aprendizado"])


def _destinos(kernel: WriteKernel, id_aprendizado: str) -> list[str]:
    """Os destinos de `vale_para` gravados para o aprendizado."""
    return [a.destino_id for a in kernel.obter_view().obter_arestas_saida(id_aprendizado, TipoAresta.VALE_PARA)]


def test_promover_sem_alvo_vai_ao_projeto_da_sessao_sob_um_setor_nominal() -> None:
    """T4o1.4: a sessão antiga mora no Setor; a promoção sobe `produz` e `contem` até o Projeto."""
    kernel = _kernel(sessao_sob_o_setor=True)
    servidor, id_aprendizado = _registrar(kernel)

    resposta = servidor.executar_ferramenta("promover_aprendizado", {"id_aprendizado": id_aprendizado})

    assert resposta["sucesso"] is True, resposta
    assert resposta["alcance"] == "proj"
    assert _destinos(kernel, id_aprendizado) == ["proj"]


def test_promover_sem_alvo_vai_ao_projeto_da_sessao_pendurada_nele_nominal() -> None:
    """T4o1.4: a sessão da forma C pende do Projeto, sem Setor no caminho, e a promoção chega ao mesmo Projeto."""
    kernel = _kernel(sessao_sob_o_setor=False)
    servidor, id_aprendizado = _registrar(kernel)

    resposta = servidor.executar_ferramenta("promover_aprendizado", {"id_aprendizado": id_aprendizado})

    assert resposta["sucesso"] is True, resposta
    assert resposta["alcance"] == "proj"
    assert _destinos(kernel, id_aprendizado) == ["proj"]


def test_promover_com_um_setor_como_alvo_e_recusado_com_o_id_do_projeto_edge_case() -> None:
    """T4o1.4: o Setor é legado; a mensagem diz qual Projeto usar e nada é gravado."""
    kernel = _kernel(sessao_sob_o_setor=True)
    servidor, id_aprendizado = _registrar(kernel)

    resposta = servidor.executar_ferramenta("promover_aprendizado", {"id_aprendizado": id_aprendizado, "id_alvo": "setor"})

    assert resposta["sucesso"] is False
    assert "'proj'" in resposta["erro"] and "Setor" in resposta["erro"]
    assert _destinos(kernel, id_aprendizado) == []


def test_promover_com_um_projeto_como_alvo_segue_aceito_edge_case() -> None:
    """Caso de borda: o alvo explícito que já era válido, o Projeto, continua gravando."""
    kernel = _kernel(sessao_sob_o_setor=False)
    servidor, id_aprendizado = _registrar(kernel)

    resposta = servidor.executar_ferramenta("promover_aprendizado", {"id_aprendizado": id_aprendizado, "id_alvo": "proj"})

    assert resposta["sucesso"] is True, resposta
    assert _destinos(kernel, id_aprendizado) == ["proj"]
