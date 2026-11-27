"""T4g2: o servidor MCP fecha em doze ferramentas, e a memoria escreve so por elas."""

from pathlib import Path

from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from tests.mcp.apoio_as_doze import AS_DOZE
from tests.mcp.apoio_memoria_da_sessao import EVIDENCIA_DE_ARQUIVO, banco_vazio, nos_do_tipo


def test_listar_ferramentas_devolve_exatamente_as_doze_nominal() -> None:
    """T4g2.1: nem uma a mais, nem uma a menos."""
    servidor, _ = banco_vazio()

    nomes = [ferramenta["name"] for ferramenta in servidor.listar_ferramentas()]

    assert sorted(nomes) == sorted(AS_DOZE)
    assert len(nomes) == len(set(nomes)) == 12


def test_a_memoria_escreve_so_pelas_doze_nominal(tmp_path: Path) -> None:
    """T4g2.6: registra evidencia e aprendizado, condensa a sessao e promove o aprendizado, sem nenhuma das removidas."""
    servidor, kernel = banco_vazio()
    base = {"id_sessao": "sess-a", "repositorio": str(tmp_path)}

    evidencia = servidor.executar_ferramenta("registrar_evidencia", {**base, **EVIDENCIA_DE_ARQUIVO})
    assert evidencia["sucesso"] is True, evidencia
    aprendizado = servidor.executar_ferramenta(
        "registrar_aprendizado",
        {**base, "afirmacao": "A soma mora em soma.py", "como_aplicar": "Procure la", "origens": [evidencia["id_evidencia"]]},
    )
    assert aprendizado["sucesso"] is True, aprendizado
    condensacao = servidor.executar_ferramenta(
        "condensar_sessao", {"id_sessao": "sess-a", "corpo": "Achamos onde a soma mora.", "origens": [evidencia["id_evidencia"]]}
    )
    assert condensacao["sucesso"] is True, condensacao
    (projeto,) = nos_do_tipo(kernel, TipoNo.PROJETO)
    operacao = ItemPatch(op=OperacaoPatch.ADD, path=f"/nos/{projeto.id}/propriedades/modo", value="autonomo")
    dados = DadosPropostaPatch(autor="david", papel=PapelAutor.HUMANO, operacoes=[operacao], justificativa="modo autonomo")
    assert kernel.submeter_patch(PropostaPatch.criar(dados)).sucesso

    promocao = servidor.executar_ferramenta(
        "promover_aprendizado", {"id_aprendizado": aprendizado["id_aprendizado"], "id_sessao": "sess-b", "alvo": "projeto"}
    )

    assert promocao["sucesso"] is True, promocao
    assert promocao["alcance"] == projeto.id
    view = kernel.obter_view()
    destinos = [a.destino_id for a in view.obter_arestas_saida(aprendizado["id_aprendizado"], TipoAresta.VALE_PARA)]
    assert destinos == [projeto.id]
    assert view.obter_no("sess-a").obter_propriedade("condensacao") == "Achamos onde a soma mora."
