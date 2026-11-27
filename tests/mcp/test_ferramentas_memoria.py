"""Testes das ferramentas MCP de memória: encerrar, registrar o aprendizado (a Sessao nasce na primeira escrita) e promover."""

from pathlib import Path
from typing import Any

import pytest

from graphow.context.pendencias_de_memoria import sessoes_por_condensar

from graphow.core.types import PapelAutor, StatusSessao, TipoAresta, TipoNo
from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.kernel.write_kernel import WriteKernel
from graphow.mcp.identidade_sessao import IdentidadeSessaoMCP
from graphow.mcp.server import GraphowMCPServer

from tests.mcp.apoio_memoria_da_sessao import EVIDENCIA_DE_ARQUIVO, banco_vazio, nos_do_tipo, total_de_nos

# A sessao dos cenarios antigos ja existe (sob um Setor): o repositorio so vale quando a Sessao nasce.
SESSAO_ANTIGA: dict[str, str] = {"id_sessao": "sess", "repositorio": ".", "como_aplicar": "aplique"}


def _no(id_no: str, tipo: TipoNo, rotulo: str) -> ItemPatch:
    """Operação de criação de nó; o Artifact leva o commit, que é a âncora dele."""
    propriedades = {"commit": "c0ffee0000000000000000000000000000000000"} if tipo == TipoNo.ARTIFACT else {}
    return ItemPatch(op=OperacaoPatch.ADD, path=f"/nos/{id_no}", value={"id": id_no, "tipo": tipo.value, "rotulo": rotulo, "propriedades": propriedades})


def _aresta(origem: str, destino: str, tipo: TipoAresta) -> ItemPatch:
    """Operação de criação de aresta com id derivado das pontas."""
    id_aresta = f"{tipo.value}-{origem}-{destino}"
    return ItemPatch(
        op=OperacaoPatch.ADD,
        path=f"/arestas/{id_aresta}",
        value={"id": id_aresta, "origem_id": origem, "destino_id": destino, "tipo": tipo.value},
    )


def _montar_kernel() -> WriteKernel:
    """Hierarquia com uma sessão que já produziu uma decisão e um artefato."""
    kernel = montar_kernel_em_memoria()
    recibo = kernel.submeter_patch(
        PropostaPatch.criar(
            DadosPropostaPatch(
                autor="david",
                papel=PapelAutor.HUMANO,
                operacoes=[
                    _no("proj", TipoNo.PROJETO, "Projeto"),
                    _no("setor", TipoNo.SETOR, "Setor"),
                    _aresta("proj", "setor", TipoAresta.CONTEM),
                    _no("sess", TipoNo.SESSAO, "Sessao"),
                    _aresta("setor", "sess", TipoAresta.CONTEM),
                    _no("dec-1", TipoNo.DECISION, "Decisao"),
                    _aresta("sess", "dec-1", TipoAresta.PRODUZ),
                    _no("art-1", TipoNo.ARTIFACT, "Artefato"),
                    _aresta("sess", "art-1", TipoAresta.PRODUZ),
                ],
                justificativa="cenario",
            )
        )
    )
    assert recibo.sucesso, recibo.mensagem
    return kernel


def _servidor(papel: str) -> tuple[GraphowMCPServer, WriteKernel]:
    """Servidor MCP sobre o cenário, sob o papel informado."""
    kernel = _montar_kernel()
    return GraphowMCPServer(kernel, IdentidadeSessaoMCP.criar("autor", papel)), kernel


def test_humano_encerra_a_sessao_e_recebe_o_fechamento_nominal() -> None:
    """Encerrar grava o status, o resumo, e devolve o esqueleto do que ficou em vigor."""
    servidor, kernel = _servidor("humano")

    resposta = servidor.executar_ferramenta("encerrar_sessao", {"id_sessao": "sess", "resumo": "fatia pronta"})

    assert resposta["sucesso"] is True
    sessao = kernel.obter_view().obter_no("sess")
    assert sessao.obter_propriedade("status") == StatusSessao.CONCLUIDA.value
    assert sessao.obter_propriedade("resumo") == "fatia pronta"
    assert resposta["fechamento"]["decisoes_vigentes"] == ["dec-1"]
    assert resposta["fechamento"]["ultimo_artefato"] == "art-1"


def test_encerrar_sem_resumo_nao_grava_resumo_vazio_edge_case() -> None:
    """Caso de borda: um resumo em branco não vira propriedade em branco."""
    servidor, kernel = _servidor("humano")

    servidor.executar_ferramenta("encerrar_sessao", {"id_sessao": "sess"})

    assert kernel.obter_view().obter_no("sess").obter_propriedade("resumo") is None


def test_agente_nao_encerra_sessao_edge_case() -> None:
    """Caso de borda: encerrar é gesto do humano ou do harness, não do agente."""
    servidor, kernel = _servidor("planejador")

    resposta = servidor.executar_ferramenta("encerrar_sessao", {"id_sessao": "sess"})

    assert resposta["sucesso"] is False
    assert "gesto 'encerrar_sessao'" in resposta["erro"]
    assert kernel.obter_view().obter_no("sess").obter_propriedade("status") is None


def test_encerrar_sessao_inexistente_e_recusa_explicada_edge_case() -> None:
    """Caso de borda: um id que não é Sessão devolve erro nomeado, não patch recusado."""
    servidor, _ = _servidor("humano")

    resposta = servidor.executar_ferramenta("encerrar_sessao", {"id_sessao": "dec-1"})

    assert resposta["sucesso"] is False
    assert "nao existe" in resposta["erro"]


def test_agente_registra_aprendizado_com_origens_nominal() -> None:
    """Registrar é de todo papel: o nó nasce pendurado na sessão e derivado de cada origem."""
    servidor, kernel = _servidor("executor")

    resposta = servidor.executar_ferramenta(
        "registrar_aprendizado",
        {
            "afirmacao": "Lote sem contencao e recusado inteiro",
            **{**SESSAO_ANTIGA, "como_aplicar": "Traga o produz no mesmo lote"},
            "origens": ["dec-1", "art-1"],
        },
    )

    assert resposta["sucesso"] is True, resposta
    view = kernel.obter_view()
    aprendizado = view.obter_no(resposta["id_aprendizado"])
    assert aprendizado.tipo == TipoNo.APRENDIZADO
    assert aprendizado.obter_propriedade("como_aplicar") == "Traga o produz no mesmo lote"
    destinos = {aresta.destino_id for aresta in view.obter_arestas_saida(aprendizado.id, TipoAresta.DERIVA_DE)}
    assert destinos == {"dec-1", "art-1"}


def test_registrar_sem_origem_e_recusa_explicada_edge_case() -> None:
    """Caso de borda: a ferramenta explica o que falta antes de o portão recusar."""
    servidor, _ = _servidor("executor")

    resposta = servidor.executar_ferramenta(
        "registrar_aprendizado", {"afirmacao": "Sem origem", **SESSAO_ANTIGA, "origens": []}
    )

    assert resposta["sucesso"] is False
    assert "origens" in resposta["erro"]


def test_agente_nao_promove_aprendizado_edge_case() -> None:
    """Caso de borda: dar alcance é decisão humana, por qualquer superfície."""
    servidor, _ = _servidor("executor")
    registro = servidor.executar_ferramenta(
        "registrar_aprendizado", {"afirmacao": "Licao", **SESSAO_ANTIGA, "origens": ["dec-1"]}
    )

    resposta = servidor.executar_ferramenta(
        "promover_aprendizado", {"id_aprendizado": registro["id_aprendizado"], "id_alvo": "proj"}
    )

    assert resposta["sucesso"] is False
    assert "gesto 'promover_aprendizado'" in resposta["erro"]


def test_humano_promove_por_conteiner_e_por_marca_global_nominal() -> None:
    """A promoção tem duas formas: o alcance por contêiner e a marca global."""
    servidor, kernel = _servidor("humano")
    registro = servidor.executar_ferramenta(
        "registrar_aprendizado", {"afirmacao": "Licao", **SESSAO_ANTIGA, "origens": ["dec-1"]}
    )
    id_aprendizado = registro["id_aprendizado"]

    por_conteiner = servidor.executar_ferramenta(
        "promover_aprendizado", {"id_aprendizado": id_aprendizado, "id_alvo": "proj"}
    )
    global_ = servidor.executar_ferramenta("promover_aprendizado", {"id_aprendizado": id_aprendizado, "global": True})

    assert por_conteiner["sucesso"] is True, por_conteiner
    assert global_["sucesso"] is True, global_
    view = kernel.obter_view()
    assert view.obter_arestas_saida(id_aprendizado, TipoAresta.VALE_PARA)[0].destino_id == "proj"
    assert view.obter_no(id_aprendizado).obter_propriedade("alcance") == "global"


def test_promover_de_novo_para_o_mesmo_alvo_nao_e_recusado_edge_case() -> None:
    """Caso de borda: a segunda promoção recriava `vale-<id>-<alvo>`, e `add` passou a só criar.

    O aprendizado já vale para o alvo; a ferramenta tira a aresta do lote em
    vez de pedir ao kernel uma criação que ele recusa.
    """
    servidor, kernel = _servidor("humano")
    registro = servidor.executar_ferramenta(
        "registrar_aprendizado", {"afirmacao": "Licao", **SESSAO_ANTIGA, "origens": ["dec-1"]}
    )
    pedido = {"id_aprendizado": registro["id_aprendizado"], "id_alvo": "proj"}
    primeira = servidor.executar_ferramenta("promover_aprendizado", pedido)

    segunda = servidor.executar_ferramenta("promover_aprendizado", pedido)

    assert primeira["sucesso"] is True, primeira
    assert segunda["sucesso"] is True, segunda
    assert segunda["alcance"] == "proj"
    assert len(kernel.obter_view().obter_arestas_saida(registro["id_aprendizado"], TipoAresta.VALE_PARA)) == 1


def test_promover_sem_alvo_vai_ao_projeto_da_sessao_de_origem_nominal() -> None:
    """O alcance padrão é o Projeto onde a lição foi aprendida; o global é escolha explícita."""
    servidor, kernel = _servidor("humano")
    registro = servidor.executar_ferramenta(
        "registrar_aprendizado", {"afirmacao": "Licao", **SESSAO_ANTIGA, "origens": ["dec-1"]}
    )

    resposta = servidor.executar_ferramenta("promover_aprendizado", {"id_aprendizado": registro["id_aprendizado"]})

    assert resposta["sucesso"] is True, resposta
    assert resposta["alcance"] == "proj"
    arestas = kernel.obter_view().obter_arestas_saida(registro["id_aprendizado"], TipoAresta.VALE_PARA)
    assert [aresta.destino_id for aresta in arestas] == ["proj"]


def test_promover_sem_alvo_um_aprendizado_sem_sessao_e_recusa_explicada_edge_case() -> None:
    """Caso de borda: sem sessão de origem não há Setor padrão; promover para lugar nenhum não é promover."""
    servidor, _ = _servidor("humano")

    resposta = servidor.executar_ferramenta("promover_aprendizado", {"id_aprendizado": "apr-x"})

    assert resposta["sucesso"] is False
    assert "id_alvo" in resposta["erro"]


def test_agente_consolida_registrando_com_substitui_nominal() -> None:
    """Consolidar é registrar com `substitui`: cada absorvido ganha a aresta no mesmo lote."""
    servidor, kernel = _servidor("revisor")
    primeiro = servidor.executar_ferramenta(
        "registrar_aprendizado", {"afirmacao": "Regra 1", **SESSAO_ANTIGA, "origens": ["dec-1"]}
    )
    segundo = servidor.executar_ferramenta(
        "registrar_aprendizado", {"afirmacao": "Regra 2", **SESSAO_ANTIGA, "origens": ["art-1"]}
    )

    resposta = servidor.executar_ferramenta(
        "registrar_aprendizado",
        {
            "afirmacao": "Regra geral",
            **SESSAO_ANTIGA,
            "origens": ["dec-1", "art-1"],
            "substitui": [primeiro["id_aprendizado"], segundo["id_aprendizado"]],
        },
    )

    assert resposta["sucesso"] is True, resposta
    view = kernel.obter_view()
    absorvidos = {a.destino_id for a in view.obter_arestas_saida(resposta["id_aprendizado"], TipoAresta.SUBSTITUI)}
    assert absorvidos == {primeiro["id_aprendizado"], segundo["id_aprendizado"]}


def _aprendizado_com_evidencia(repositorio: Path, id_sessao: str = "sess-nova") -> dict[str, object]:
    """Os argumentos de um aprendizado de sessao que ainda nao existe, com uma evidencia no pedido."""
    return {
        "afirmacao": "A soma mora em soma.py",
        "como_aplicar": "Procure la antes de reescrever",
        "id_sessao": id_sessao,
        "repositorio": str(repositorio),
        "evidencias": [EVIDENCIA_DE_ARQUIVO],
    }


def test_aprendizado_num_banco_vazio_cria_projeto_sessao_evidencia_e_aprendizado_num_lote_nominal(tmp_path: Path) -> None:
    """T4o2.1: o Projeto do repositorio, a Sessao pendurada nele, a Evidence e o Aprendizado com `deriva_de`, e nenhum Setor."""
    servidor, kernel = banco_vazio()

    resposta = servidor.executar_ferramenta("registrar_aprendizado", _aprendizado_com_evidencia(tmp_path))

    assert resposta["sucesso"] is True, resposta
    view = kernel.obter_view()
    (projeto,) = nos_do_tipo(kernel, TipoNo.PROJETO)
    (sessao,) = nos_do_tipo(kernel, TipoNo.SESSAO)
    (evidencia,) = nos_do_tipo(kernel, TipoNo.EVIDENCE)
    assert [a.destino_id for a in view.obter_arestas_saida(projeto.id, TipoAresta.CONTEM)] == [sessao.id]
    assert sessao.id == "sess-nova" and sessao.obter_propriedade("status") == StatusSessao.ATIVA.value
    assert {a.destino_id for a in view.obter_arestas_saida(sessao.id, TipoAresta.PRODUZ)} == {evidencia.id, resposta["id_aprendizado"]}
    assert [a.destino_id for a in view.obter_arestas_saida(resposta["id_aprendizado"], TipoAresta.DERIVA_DE)] == [evidencia.id]
    assert evidencia.obter_propriedade("arquivo") == "src/soma.py" and evidencia.rotulo == "somar devolve a soma"
    assert nos_do_tipo(kernel, TipoNo.SETOR) == []
    assert resposta["ids_evidencias"] == [evidencia.id]


def test_a_segunda_escrita_da_mesma_sessao_nao_cria_outra_sessao_nominal(tmp_path: Path) -> None:
    """T4o2.2: a Sessao nasce na primeira escrita; a segunda a encontra e so pendura o que registra."""
    servidor, kernel = banco_vazio()
    primeira = servidor.executar_ferramenta("registrar_aprendizado", _aprendizado_com_evidencia(tmp_path))

    segunda = servidor.executar_ferramenta(
        "registrar_aprendizado",
        {**_aprendizado_com_evidencia(tmp_path), "afirmacao": "Outra licao", "origens": [primeira["ids_evidencias"][0]], "evidencias": []},
    )

    assert segunda["sucesso"] is True, segunda
    assert len(nos_do_tipo(kernel, TipoNo.SESSAO)) == 1 and len(nos_do_tipo(kernel, TipoNo.PROJETO)) == 1
    assert len(nos_do_tipo(kernel, TipoNo.APRENDIZADO)) == 2


def test_a_sessao_que_so_le_nao_deixa_no_nominal() -> None:
    """T4o2.2: ler_vista, expandir_no, buscar e questoes nao criam Sessao nem Projeto."""
    servidor, kernel = banco_vazio()

    servidor.executar_ferramenta("buscar", {"termo": "soma"})
    servidor.executar_ferramenta("expandir_no", {"id_no": "sess-nova"})
    servidor.executar_ferramenta("ler_vista", {"id_alvo": "sess-nova"})
    servidor.executar_ferramenta("questoes", {"repositorio": "."})

    assert total_de_nos(kernel) == 0


def test_aprendizado_recusado_nao_deixa_a_sessao_nem_o_projeto_edge_case(tmp_path: Path) -> None:
    """Caso de borda: a Sessao entra no lote do registro, e o lote recusado nao grava nada, nem a Sessao."""
    servidor, kernel = banco_vazio()
    pedido = _aprendizado_com_evidencia(tmp_path)
    pedido["evidencias"] = [{**EVIDENCIA_DE_ARQUIVO, "commit": "nao-e-hash"}]

    resposta = servidor.executar_ferramenta("registrar_aprendizado", pedido)

    assert resposta["sucesso"] is False
    assert total_de_nos(kernel) == 0


def test_o_repositorio_e_obrigatorio_quando_a_sessao_nasce_e_precisa_ser_uma_pasta_edge_case(tmp_path: Path) -> None:
    """Caso de borda: sem pasta nao ha Projeto a achar, e a recusa nomeia o campo."""
    servidor, kernel = banco_vazio()

    resposta = servidor.executar_ferramenta("registrar_aprendizado", _aprendizado_com_evidencia(tmp_path / "nao-existe"))

    assert resposta["sucesso"] is False and "repositorio" in resposta["erro"]
    assert total_de_nos(kernel) == 0


def test_id_de_sessao_que_e_de_outro_tipo_e_recusado_com_o_campo_edge_case(tmp_path: Path) -> None:
    """Caso de borda: o id ja e de uma Decision, e nao ha Sessao a achar."""
    servidor, _ = _servidor("humano")

    resposta = servidor.executar_ferramenta("registrar_aprendizado", {**_aprendizado_com_evidencia(tmp_path), "id_sessao": "dec-1"})

    assert resposta["sucesso"] is False and "id_sessao" in resposta["erro"] and "dec-1" in resposta["erro"]


@pytest.mark.parametrize("origens", [[], None], ids=["lista vazia", "sem o campo"])
def test_aprendizado_sem_nenhuma_origem_e_recusado_antes_do_kernel_edge_case(tmp_path: Path, origens: list[str] | None) -> None:
    """T4o2.4: as duas listas de origem vazias voltam recusadas, nomeando `origens` e `evidencias`, sem gravar nada."""
    servidor, kernel = banco_vazio()
    pedido = {**_aprendizado_com_evidencia(tmp_path), "evidencias": []}
    if origens is not None:
        pedido["origens"] = origens

    resposta = servidor.executar_ferramenta("registrar_aprendizado", pedido)

    assert resposta["sucesso"] is False
    assert "origens" in resposta["erro"] and "evidencias" in resposta["erro"] and "modo_de_falha" not in resposta
    assert total_de_nos(kernel) == 0


def test_origem_que_nao_existe_e_recusada_com_o_id_edge_case(tmp_path: Path) -> None:
    """T4o2.4: o id desconhecido em `origens` volta no erro, e nada e gravado."""
    servidor, kernel = banco_vazio()

    resposta = servidor.executar_ferramenta(
        "registrar_aprendizado", {**_aprendizado_com_evidencia(tmp_path), "evidencias": [], "origens": ["ev-fantasma"]}
    )

    assert resposta["sucesso"] is False and "ev-fantasma" in resposta["erro"]
    assert total_de_nos(kernel) == 0


def test_aprendizado_com_evidencia_de_ponteiro_incompleto_e_recusado_nomeando_o_campo_edge_case(tmp_path: Path) -> None:
    """T4o2.3 no pedido do aprendizado: a evidencia embutida passa pela mesma conferencia da ferramenta."""
    servidor, kernel = banco_vazio()
    pedido = _aprendizado_com_evidencia(tmp_path)
    pedido["evidencias"] = [{"afirmacao": "x", "arquivo": "a.py", "trecho": "t", "commit": EVIDENCIA_DE_ARQUIVO["commit"]}]

    resposta = servidor.executar_ferramenta("registrar_aprendizado", pedido)

    assert resposta["sucesso"] is False and "linhas" in resposta["erro"] and "evidencias[0]" in resposta["erro"]
    assert total_de_nos(kernel) == 0


def _condensar(servidor: GraphowMCPServer, **mudancas: object) -> dict[str, Any]:
    """Chama `condensar_sessao` na sessao `sess` do cenario, com o corpo e a origem de sempre."""
    pedido = {"id_sessao": "sess", "corpo": "Decidimos o recorte.\nO artefato sustenta.", "origens": ["dec-1", "art-1"], **mudancas}
    return servidor.executar_ferramenta("condensar_sessao", pedido)


def _vista_de(servidor: GraphowMCPServer, id_alvo: str) -> str:
    """O texto que `ler_vista` devolve para o alvo."""
    return str(servidor.executar_ferramenta("ler_vista", {"id_alvo": id_alvo})["conteudo"])


def test_condensar_sessao_encerrada_tira_a_pendencia_e_a_vista_abre_com_o_corpo_nominal() -> None:
    """T4o3.1: a sessão encerrada com trabalho era pendência da T4f6; condensada, sai dela e a vista abre com o corpo."""
    servidor, kernel = _servidor("humano")
    servidor.executar_ferramenta("encerrar_sessao", {"id_sessao": "sess"})
    assert [no.id for no in sessoes_por_condensar("proj", kernel.obter_view())] == ["sess"]

    resposta = _condensar(servidor)

    assert resposta["sucesso"] is True, resposta
    assert sessoes_por_condensar("proj", kernel.obter_view()) == ()
    vista = _vista_de(servidor, "sess")
    assert "condensacao [sess]" in vista and "> Decidimos o recorte." in vista and "> O artefato sustenta." in vista
    assert not nos_do_tipo(kernel, TipoNo.NOTE)


def test_condensar_guarda_as_origens_e_quem_condensou_nominal() -> None:
    """A Sessao guarda o corpo, as origens e a assinatura de quem condensou."""
    servidor, kernel = _servidor("humano")

    _condensar(servidor)

    sessao = kernel.obter_view().obter_no("sess")
    assert sessao.obter_propriedade("condensacao_origens") == ["dec-1", "art-1"]
    assert (sessao.obter_propriedade("condensada_por"), sessao.obter_propriedade("condensada_por_papel")) == ("autor", "humano")


def test_condensar_de_novo_mostra_so_a_nova_e_deixa_a_anterior_no_log_edge_case() -> None:
    """T4o3 item 2: a condensação nova é a que a vista mostra, e a anterior segue nos eventos."""
    servidor, kernel = _servidor("humano")
    servidor.executar_ferramenta("encerrar_sessao", {"id_sessao": "sess"})
    _condensar(servidor, corpo="Primeira leitura")

    segunda = _condensar(servidor, corpo="Segunda leitura", origens=["dec-1"])

    assert segunda["sucesso"] is True, segunda
    vista = _vista_de(servidor, "sess")
    assert "Segunda leitura" in vista and "Primeira leitura" not in vista
    textos = " ".join(str(evento.payload) for evento in kernel.repositorio.ler_eventos())
    assert "Primeira leitura" in textos and "Segunda leitura" in textos


def test_origem_que_a_sessao_nao_produziu_e_recusada_com_o_id_edge_case() -> None:
    """T4o3.2: um nó que existe mas é de outra sessão, e um que nem existe, voltam recusados com o id; nada é gravado."""
    servidor, kernel = _servidor("humano")
    servidor.executar_ferramenta(
        "registrar_aprendizado", {"afirmacao": "De outra", "como_aplicar": "x", "id_sessao": "sess-b", "repositorio": ".", "origens": ["dec-1"]}
    )
    (alheio,) = [no.id for no in nos_do_tipo(kernel, TipoNo.APRENDIZADO)]

    do_outro = _condensar(servidor, origens=["dec-1", alheio])
    fantasma = _condensar(servidor, origens=["dec-fantasma"])

    assert do_outro["sucesso"] is False and alheio in do_outro["erro"] and "origens" in do_outro["erro"]
    assert fantasma["sucesso"] is False and "dec-fantasma" in fantasma["erro"]
    assert kernel.obter_view().obter_no("sess").obter_propriedade("condensacao") is None


def test_condensar_sem_origem_ou_de_um_id_que_nao_e_sessao_e_recusado_edge_case() -> None:
    """Caso de borda: sem origem não há o que condensar, e o id que não é Sessao nomeia o campo."""
    servidor, _ = _servidor("humano")

    sem_origem = _condensar(servidor, origens=[])
    nao_e_sessao = _condensar(servidor, id_sessao="dec-1")
    inexistente = _condensar(servidor, id_sessao="sess-fantasma")

    assert sem_origem["sucesso"] is False and "origens" in sem_origem["erro"]
    assert nao_e_sessao["sucesso"] is False and "id_sessao" in nao_e_sessao["erro"] and "dec-1" in nao_e_sessao["erro"]
    assert inexistente["sucesso"] is False and "sess-fantasma" in inexistente["erro"]
