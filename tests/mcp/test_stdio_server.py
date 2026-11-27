"""O ponto de entrada `python -m graphow.mcp.stdio_server` como a sessão do humano o usa.

O kernel é o do SQLite, com o estado no arquivo: dois processos abertos sobre o
mesmo banco enxergam o que o outro gravou.
"""

import io
import json
from pathlib import Path

import pytest

from graphow.core.types import PapelAutor, StatusTask, TipoAresta, TipoNo
from graphow.kernel.composicao import montar_kernel_sqlite
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.mcp import stdio_server
from graphow.storage.sqlite_store import SQLiteEventStore


def _no(id_no: str, tipo: TipoNo, propriedades: dict[str, object] | None = None) -> ItemPatch:
    """Criação de nó com rótulo igual ao id."""
    valor = {"id": id_no, "tipo": tipo.value, "rotulo": id_no, "propriedades": propriedades or {}}
    return ItemPatch(op=OperacaoPatch.ADD, path=f"/nos/{id_no}", value=valor)


def _aresta(origem: str, destino: str, tipo: TipoAresta) -> ItemPatch:
    """Criação de aresta com id derivado das pontas."""
    id_aresta = f"{tipo.value}-{origem}-{destino}"
    valor = {"id": id_aresta, "origem_id": origem, "destino_id": destino, "tipo": tipo.value}
    return ItemPatch(op=OperacaoPatch.ADD, path=f"/arestas/{id_aresta}", value=valor)


def _preparar_banco(caminho: Path) -> None:
    """Projeto, Sessao, Goal e uma Task pendente sob ele, escritos pelo humano no arquivo."""
    operacoes = (
        _no("proj", TipoNo.PROJETO),
        _no("sess", TipoNo.SESSAO),
        _aresta("proj", "sess", TipoAresta.CONTEM),
        _no("goal", TipoNo.GOAL),
        _aresta("proj", "goal", TipoAresta.CONTEM),
        _no("t1", TipoNo.TASK, {"status": StatusTask.PENDENTE.value}),
        _aresta("goal", "t1", TipoAresta.CONTEM),
    )
    with SQLiteEventStore(str(caminho)) as store:
        kernel = montar_kernel_sqlite(store)
        dados = DadosPropostaPatch(autor="david", papel=PapelAutor.HUMANO, operacoes=operacoes, justificativa="base")
        assert kernel.submeter_patch(PropostaPatch.criar(dados)).sucesso


def _rodar_servidor(monkeypatch: pytest.MonkeyPatch, argumentos: list[str], chamadas: list[dict[str, object]]) -> list[dict]:
    """Roda o ponto de entrada com a entrada padrão dada e devolve as respostas JSON-RPC."""
    linhas = [json.dumps({"jsonrpc": "2.0", "id": 0, "method": "initialize"})]
    for numero, (nome, argumentos_da_chamada) in enumerate(chamadas, start=1):
        params = {"name": nome, "arguments": argumentos_da_chamada}
        linhas.append(json.dumps({"jsonrpc": "2.0", "id": numero, "method": "tools/call", "params": params}))
    saida = io.StringIO()
    monkeypatch.setattr("sys.stdin", io.StringIO("\n".join(linhas) + "\n"))
    monkeypatch.setattr("sys.stdout", saida)
    assert stdio_server.main(argumentos) == stdio_server.CODIGO_SUCESSO
    return [json.loads(linha) for linha in saida.getvalue().splitlines() if linha.strip()]


def _resultado(resposta: dict) -> dict:
    """O dicionário que a ferramenta devolveu, desembrulhado do conteúdo textual."""
    return json.loads(resposta["result"]["content"][0]["text"])


def test_dois_processos_do_ponto_de_entrada_dividem_o_mesmo_banco_nominal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """O que um processo grava pelas ferramentas, o seguinte lê: o estado mora no arquivo."""
    banco = tmp_path / "graphow.db"
    _preparar_banco(banco)
    base = ["--papel", "humano", "--db", str(banco)]
    evidencia = {
        "id_sessao": "sess", "repositorio": str(tmp_path), "afirmacao": "somar devolve a soma", "arquivo": "soma.py",
        "linhas": "1", "trecho": "return a + b", "commit": "c0ffee0000000000000000000000000000000000",
    }

    primeiro = _rodar_servidor(monkeypatch, [*base, "--autor", "agente-a"], [("registrar_evidencia", evidencia)])
    segundo = _rodar_servidor(monkeypatch, [*base, "--autor", "agente-b"], [("buscar", {"termo": "somar devolve"})])

    assert _resultado(primeiro[1])["sucesso"] is True
    achados = _resultado(segundo[1])
    assert achados["total"] == 1
    assert achados["resultados"][0]["tipo"] == "Evidence"
