"""Gera os dados de compatibilidade de tres Goals conduzidos pelas fases 1 a 3.

AVISO: este script so serve num checkout de antes da T4f4 (onde o laco
ainda grava a forma das fases 1 a 3: Sessao `orq-sessao-<goal>`, Setor
`orq-<repo>-goals`, Criterio, Achado e Notes do laco).
"""

from __future__ import annotations

from contextlib import contextmanager
import copy
import gzip
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
from typing import Any, Iterator

from graphow.api.cli_execucao import ExecutorLinhaDeComando
from graphow.api.cli_parser import construir_parser
from graphow.api.console import EscritorConsoleEmMemoria
from graphow.core.events import EventoLog, TipoEvento
from graphow.core.types import OrigemEvento, PapelAutor
from graphow.kernel.composicao import abrir_kernel_sqlite
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.kernel.write_kernel import WriteKernel
from graphow.orquestrador.contexto_do_laco import DependenciasDoLaco, MotivoDaParada, OpcoesDoLaco
from graphow.orquestrador.laco import Orquestrador
from graphow.orquestrador.leitura_do_goal import ler_estado
from graphow.sessoes.sessao_claude import ExecutorDeSessao
from graphow.storage.localizador_banco import AmbienteEmMemoria, LocalizadorBancoEventos
from graphow.storage.sqlite_store import SQLiteEventStore
from graphow.storage.telemetria_de_sessoes import RepositorioTelemetria

from tests.orquestrador.apoio_git import criar_repositorio
from tests.orquestrador.apoio_laco import (
    ACEITE_C1,
    BLOQUEANTE_DO_README,
    CLAUDE_ROTEIRIZADO,
    PLANO,
    README_COM_EXEMPLO,
    SOMA_CERTA,
    SOMA_ERRADA,
    SPEC,
    VERIFICAR,
    VERIFICAR_INICIAL,
    executor_pronto,
    revisao,
    verificacao,
)

DADOS_DIR: Path = Path(__file__).resolve().parent / "dados"
ARQUIVO_EVENTOS: Path = DADOS_DIR / "goals_conduzidos_1_7_0.jsonl.gz"

SUITE_PYTHON: str = "python verificar.py"
COMANDO_ACEITE_PYTHON: str = "python aceite/aceite_c1.py"
SUBTRAIR_ERRADA: str = "def subtrair(a, b):\n    return 0\n"
SUBTRAIR_ACEITE: str = (
    '"""C1: subtrair(5, 3) devolve 2."""\nimport sys\n\nsys.path.insert(0, ".")\nfrom subtrair import subtrair\n\n\n'
    "def test_c1_subtrair():\n    assert subtrair(5, 3) == 2\n\n\ntest_c1_subtrair()\nprint('aceite ok')\n"
)


def _plano_limpo(titulo: str, *, c1_texto: str, c2_texto: str, f1_titulo: str, f1_arq: str) -> dict[str, Any]:
    """Plano sem caminho de maquina no comando da suite."""
    plano = copy.deepcopy(PLANO)
    plano["titulo"] = titulo
    plano["comando_suite"] = SUITE_PYTHON
    plano["criterios"][0]["texto"] = c1_texto
    plano["criterios"][1]["texto"] = c2_texto
    plano["fatias"][0]["titulo"] = f1_titulo
    plano["fatias"][0]["arquivos"] = [f1_arq, "verificar.py"]
    return plano


def _aceite_limpo(conteudo: str = ACEITE_C1) -> dict[str, Any]:
    """Resposta do autor de aceite usando `python` no PATH, sem caminho de maquina."""
    saida = {
        "resumo": "teste de C1 e checagem de C2",
        "comando_aceite": COMANDO_ACEITE_PYTHON,
        "criterios": [
            {"id": "C1", "testes": [{"arquivo": "aceite/aceite_c1.py", "nome": "test_c1_soma", "comando": COMANDO_ACEITE_PYTHON}],
             "checagem": [], "ja_atendido": ""},
            {"id": "C2", "testes": [], "checagem": ["abrir o README.md e achar um exemplo"], "ja_atendido": ""},
        ],
    }
    return {"saida": saida, "arquivos": {"aceite/aceite_c1.py": conteudo}, "custo": 0.2}


def _roteiro_soma() -> dict[str, list[dict[str, Any]]]:
    """Goal 1: duvida respondida, tentativa que falhou, revisao de risco, Achado e correcao."""
    duvida = {"saida": {"status": "duvida", "resumo": "parei", "arquivos": [], "testes": [], "duvida": "Inteiros ou decimais?"},
              "custo": 0.1}
    falha = executor_pronto({"soma.py": "def somar(a, b):\n    return 1\n", "verificar.py": VERIFICAR})
    f1_ok = executor_pronto({"soma.py": SOMA_CERTA, "verificar.py": VERIFICAR})
    f2_sem_exemplo = executor_pronto({"README.md": "# brinquedo\nUse somar(a, b).\n"})
    correcao = executor_pronto({"README.md": README_COM_EXEMPLO})
    ver1 = verificacao("parcial", [BLOQUEANTE_DO_README])
    ver1["bash"] = [SUITE_PYTHON]
    ver2 = verificacao("atende")
    ver2["bash"] = [SUITE_PYTHON]
    return {
        "planejador": [{"saida": _plano_limpo("Soma de dois numeros", c1_texto="somar(2, 3) devolve 5",
                                               c2_texto="o README explica como usar somar",
                                               f1_titulo="Funcao somar", f1_arq="soma.py"), "custo": 0.4}],
        "aceite": [_aceite_limpo()],
        "executor": [duvida, falha, f1_ok, f2_sem_exemplo, correcao],
        "revisor": [revisao()],
        "verificador": [ver1, ver2],
    }


def _roteiro_portao() -> dict[str, list[dict[str, Any]]]:
    """Goal 2: planeja, escreve aceite e para no portao do modo supervisionado."""
    aceite = _aceite_limpo(SUBTRAIR_ACEITE)
    aceite["saida"]["criterios"][0]["testes"][0]["nome"] = "test_c1_subtrair"
    return {
        "planejador": [{"saida": _plano_limpo("Subtracao de dois numeros", c1_texto="subtrair(5, 3) devolve 2",
                                               c2_texto="o README explica como usar subtrair",
                                               f1_titulo="Funcao subtrair", f1_arq="subtrair.py"), "custo": 0.4}],
        "aceite": [aceite],
    }


def _roteiro_calc() -> dict[str, list[dict[str, Any]]]:
    """Goal 3 (gerente): planeja, aprova e conclui apenas a primeira fatia."""
    return {
        "planejador": [{"saida": _plano_limpo("Calculadora", c1_texto="somar(2, 3) devolve 5",
                                               c2_texto="o README explica como usar somar",
                                               f1_titulo="Funcao somar", f1_arq="soma.py"), "custo": 0.4}],
        "aceite": [_aceite_limpo()],
        "executor": [executor_pronto({"soma.py": SOMA_CERTA, "verificar.py": VERIFICAR})],
    }


@contextmanager
def _com_python_no_path() -> Iterator[None]:
    """Garante que `python` no shell dos agentes aponta para o Python do venv."""
    anterior = os.environ.get("PATH", "")
    os.environ["PATH"] = str(Path(sys.executable).parent) + os.pathsep + anterior
    try:
        yield
    finally:
        os.environ["PATH"] = anterior


def _montar_orquestrador(
    raiz: Path, nome: str, roteiro: dict[str, list[dict[str, Any]]], kernel: WriteKernel, telemetria: RepositorioTelemetria,
) -> Orquestrador:
    """Cria pasta de roteiro/registro isolada para um Goal e devolve o Orquestrador."""
    pasta = raiz / f"sess-{nome}"
    pasta.mkdir(parents=True, exist_ok=True)
    caminho_roteiro = pasta / "roteiro.json"
    caminho_roteiro.write_text(json.dumps(roteiro), encoding="utf-8")
    ambiente = {
        **os.environ,
        "GRAPHOW_TESTE_ROTEIRO": str(caminho_roteiro),
        "GRAPHOW_TESTE_REGISTRO": str(pasta / "registro"),
        "CLAUDE_CODE_ENTRYPOINT": "teste",
    }
    executor = ExecutorDeSessao((sys.executable, str(CLAUDE_ROTEIRIZADO)), ambiente)
    return Orquestrador(DependenciasDoLaco(
        kernel=kernel, executor=executor, telemetria=telemetria, pasta_de_estado=raiz / "estado",
    ))


def _criar_goal_do_gerente(kernel: WriteKernel) -> None:
    """Cria Goal, Criterio, Constraint de fronteira e Decision pelo papel humano."""
    def no(id_no: str, tipo_no: str, rotulo: str, **propriedades: object) -> ItemPatch:
        return ItemPatch(OperacaoPatch.ADD, f"/nos/{id_no}", {"id": id_no, "tipo": tipo_no, "rotulo": rotulo, "propriedades": propriedades})

    def aresta(origem: str, destino: str, tipo: str) -> ItemPatch:
        return ItemPatch(OperacaoPatch.ADD, f"/arestas/{tipo}-{origem}-{destino}",
                         {"id": f"{tipo}-{origem}-{destino}", "origem_id": origem, "destino_id": destino, "tipo": tipo})

    operacoes = (
        no("proj-calc", "Projeto", "Calculadora"),
        no("setor-calc", "Setor", "Demandas"),
        aresta("proj-calc", "setor-calc", "contem"),
        no("sess-calc", "Sessao", "Gerente", status="ativa"),
        aresta("setor-calc", "sess-calc", "contem"),
        no("goal-calc", "Goal", "Calculadora", descricao="Operacoes basicas de calculo."),
        aresta("sess-calc", "goal-calc", "produz"),
        no("crit-calc-1", "Criterio", "C1: somar(2, 3) devolve 5", codigo="C1", texto="somar(2, 3) devolve 5", verificacao="teste"),
        aresta("sess-calc", "crit-calc-1", "produz"),
        aresta("crit-calc-1", "goal-calc", "escopa"),
        no("const-calc-fronteira", "Constraint", "Nao mexer em banco", tipo="fronteira", itens=["nao mexer em banco"]),
        aresta("sess-calc", "const-calc-fronteira", "produz"),
        aresta("const-calc-fronteira", "goal-calc", "escopa"),
        no("dec-calc-1", "Decision", "so a biblioteca padrao", codigo="D1", texto="so a biblioteca padrao",
           motivo="o repositorio nao tem dependencias"),
        aresta("sess-calc", "dec-calc-1", "produz"),
        aresta("dec-calc-1", "goal-calc", "orienta"),
    )
    recibo = kernel.submeter_patch(PropostaPatch.criar(DadosPropostaPatch(
        autor="david", papel=PapelAutor.HUMANO, operacoes=operacoes, justificativa="Goal do gerente",
    )))
    assert recibo.sucesso, recibo.mensagem


def _conduzir_goal_1(raiz: Path, kernel: WriteKernel, telemetria: RepositorioTelemetria) -> dict[str, str]:
    """Conduz Goal 1 ate fechar no modo autonomo e devolve mapa de substituicao de caminhos."""
    repo = criar_repositorio(raiz / "repos" / "soma", {"README.md": "# brinquedo\n", "soma.py": SOMA_ERRADA, "verificar.py": VERIFICAR_INICIAL})
    spec = raiz / "spec-soma.md"
    spec.write_text(SPEC, encoding="utf-8")
    orq = _montar_orquestrador(raiz, "soma", _roteiro_soma(), kernel, telemetria)
    p1 = orq.iniciar_da_spec(spec, repo, OpcoesDoLaco(modo="supervisionado"))
    assert p1.motivo == MotivoDaParada.AGUARDANDO_APROVACAO, p1.mensagem
    orq.aprovar_plano("goal-soma", "david")
    p2 = orq.rodar("goal-soma", OpcoesDoLaco(modo="supervisionado"))
    assert p2.motivo == MotivoDaParada.AGUARDANDO_RESPOSTA, p2.mensagem
    estado = ler_estado(kernel.obter_view(), "goal-soma")
    assert estado is not None
    id_questao = estado.fatias[0].duvidas[0].id
    resp = PropostaPatch.criar(DadosPropostaPatch(
        autor="david", papel=PapelAutor.HUMANO, justificativa="resposta da duvida",
        operacoes=(
            ItemPatch(OperacaoPatch.REPLACE, f"/nos/{id_questao}/propriedades/status", "respondida"),
            ItemPatch(OperacaoPatch.REPLACE, f"/nos/{id_questao}/propriedades/resposta", "So inteiros"),
        ),
    ))
    assert kernel.submeter_patch(resp).sucesso
    p3 = orq.rodar("goal-soma", OpcoesDoLaco(modo="autonomo"))
    assert p3.fechou, p3.mensagem
    return _mapa_caminhos(repo, raiz / "estado" / "goal-soma" / "area", "soma")


def _conduzir_goal_2(raiz: Path, kernel: WriteKernel, telemetria: RepositorioTelemetria) -> dict[str, str]:
    """Conduz Goal 2 ate parar no portao do plano no modo supervisionado."""
    repo = criar_repositorio(raiz / "repos" / "portao",
                             {"README.md": "# brinquedo\n", "subtrair.py": SUBTRAIR_ERRADA, "verificar.py": VERIFICAR_INICIAL})
    spec = raiz / "spec-portao.md"
    spec.write_text("# Pedido do humano\nQuero subtrair dois numeros.\n\n# Respostas do humano\nSo inteiros.\n", encoding="utf-8")
    orq = _montar_orquestrador(raiz, "portao", _roteiro_portao(), kernel, telemetria)
    parada = orq.iniciar_da_spec(spec, repo, OpcoesDoLaco(modo="supervisionado"))
    assert parada.motivo == MotivoDaParada.AGUARDANDO_APROVACAO, parada.mensagem
    return _mapa_caminhos(repo, raiz / "estado" / "goal-portao" / "area", "portao")


def _conduzir_goal_3(raiz: Path, kernel: WriteKernel, telemetria: RepositorioTelemetria) -> dict[str, str]:
    """Cria Goal 3 pelo gerente, adota e conclui a primeira fatia antes de parar por orcamento."""
    _criar_goal_do_gerente(kernel)
    repo = criar_repositorio(raiz / "repos" / "calc", {"README.md": "# brinquedo\n", "soma.py": SOMA_ERRADA, "verificar.py": VERIFICAR_INICIAL})
    orq = _montar_orquestrador(raiz, "calc", _roteiro_calc(), kernel, telemetria)
    opcoes = OpcoesDoLaco(modo="supervisionado", orcamento_usd=0.8)
    p1 = orq.rodar("goal-calc", opcoes, repo)
    assert p1.motivo == MotivoDaParada.AGUARDANDO_APROVACAO, p1.mensagem
    orq.aprovar_plano("goal-calc", "david")
    p2 = orq.rodar("goal-calc", opcoes, repo)
    assert p2.motivo == MotivoDaParada.ORCAMENTO, p2.mensagem
    return _mapa_caminhos(repo, raiz / "estado" / "goal-calc" / "area", "calc")


def _mapa_caminhos(repo: Path, area: Path, nome: str) -> dict[str, str]:
    """Pares (caminho real -> marcador fixo) nas duas formas de barra."""
    pares: dict[str, str] = {}
    for caminho, marcador in ((repo, f"/marcador/repos/{nome}"), (area, f"/marcador/areas/{nome}")):
        for variante in {str(caminho), str(caminho.resolve()), caminho.as_posix(), caminho.resolve().as_posix()}:
            pares[variante] = marcador
    return pares


def _limpar_valor(valor: Any, substituicoes: list[tuple[str, str]]) -> Any:
    """Substitui recursivamente caminhos de maquina por marcadores fixos."""
    if isinstance(valor, str):
        texto = valor
        for origem, destino in substituicoes:
            texto = texto.replace(origem, destino)
        return texto
    if isinstance(valor, list):
        return [_limpar_valor(item, substituicoes) for item in valor]
    if isinstance(valor, dict):
        return {chave: _limpar_valor(item, substituicoes) for chave, item in valor.items()}
    return valor


def _serializar_evento(evento: EventoLog, substituicoes: list[tuple[str, str]]) -> dict[str, Any]:
    """Converte EventoLog em registro JSON serializavel com caminhos mascarados."""
    return {
        "id": evento.id,
        "seq": evento.seq,
        "timestamp_utc": evento.timestamp_utc,
        "autor": _limpar_valor(evento.autor, substituicoes),
        "papel": evento.papel.value,
        "origem": evento.origem.value,
        "tipo_evento": evento.tipo_evento.value,
        "payload": _limpar_valor(dict(evento.payload), substituicoes),
        "ramo_id": evento.ramo_id,
        "parent_evento_id": evento.parent_evento_id,
        "trace_id": evento.trace_id,
        "versao_ontologia": evento.versao_ontologia,
    }


def _gravar_eventos_gz(eventos: list[dict[str, Any]], destino: Path) -> None:
    """Grava os eventos em JSONL comprimido deterministico, conferindo ausencia de Users."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    corpo = "\n".join(json.dumps(ev, sort_keys=True, separators=(",", ":")) for ev in eventos) + "\n"
    if "Users" in corpo or "users" in corpo.lower() and ("c:\\users" in corpo.lower() or "c:/users" in corpo.lower()):
        raise ValueError("Caminho de usuario vazou para os eventos serializados")
    with destino.open("wb") as arquivo:
        with gzip.GzipFile(fileobj=arquivo, mode="wb", mtime=0, filename="") as comprimido:
            comprimido.write(corpo.encode("utf-8"))


def _carregar_eventos_no_banco(arquivo_gz: Path, banco: Path) -> None:
    """Carrega o arquivo `.jsonl.gz` em um SQLiteEventStore limpo."""
    with gzip.open(arquivo_gz, "rt", encoding="utf-8") as arquivo:
        registros = [json.loads(linha) for linha in arquivo if linha.strip()]
    eventos = [
        EventoLog(
            id=str(r["id"]),
            seq=int(r["seq"]),
            timestamp_utc=str(r["timestamp_utc"]),
            autor=str(r["autor"]),
            papel=PapelAutor(str(r["papel"])),
            origem=OrigemEvento(str(r["origem"])),
            tipo_evento=TipoEvento(str(r["tipo_evento"])),
            payload=dict(r["payload"]),
            ramo_id=str(r.get("ramo_id", "main")),
            parent_evento_id=r.get("parent_evento_id"),
            trace_id=r.get("trace_id"),
            versao_ontologia=str(r["versao_ontologia"]),
        )
        for r in registros
    ]
    with SQLiteEventStore(banco) as store:
        store.append_eventos(eventos)


def _executar_cli_goal(banco: Path, dados: Path, id_goal: str, flag: str) -> str:
    """Executa `--status` ou `--rastro` pela CLI e devolve o texto sem a linha `Banco:`."""
    console = EscritorConsoleEmMemoria()
    ambiente = AmbienteEmMemoria({"LOCALAPPDATA": str(dados)}, dados)
    args = construir_parser().parse_args(["--db", str(banco), "orquestrar", "--goal", id_goal, flag])
    codigo = ExecutorLinhaDeComando(console, LocalizadorBancoEventos(ambiente)).executar(args)
    assert codigo == 0, console.linhas
    linhas = console.linhas[1:] if console.linhas and console.linhas[0].startswith("Banco: ") else console.linhas
    return "\n".join(linhas) + "\n"


def _gravar_referencias_cli(arquivo_gz: Path, pasta_dados: Path, ids_goal: tuple[str, ...]) -> None:
    """Carrega o arquivo comprimido num banco descartavel e grava `status_*.txt` e `rastro_*.txt`."""
    with tempfile.TemporaryDirectory(prefix="graphow-t4c-ref-") as tmp:
        dados = Path(tmp) / "dados"
        dados.mkdir(parents=True, exist_ok=True)
        banco = dados / "graphow.db"
        _carregar_eventos_no_banco(arquivo_gz, banco)
        for id_goal in ids_goal:
            status_txt = _executar_cli_goal(banco, dados, id_goal, "--status")
            rastro_txt = _executar_cli_goal(banco, dados, id_goal, "--rastro")
            for texto in (status_txt, rastro_txt):
                if "Users" in texto:
                    raise ValueError(f"Caminho com Users vazou na saida CLI de {id_goal}")
            (pasta_dados / f"status_{id_goal}.txt").write_text(status_txt, encoding="utf-8", newline="\n")
            (pasta_dados / f"rastro_{id_goal}.txt").write_text(rastro_txt, encoding="utf-8", newline="\n")


def main() -> int:
    """Gera `goals_conduzidos_1_7_0.jsonl.gz` e os arquivos de referencia CLI."""
    with tempfile.TemporaryDirectory(prefix="graphow-t4c-gen-") as tmp:
        raiz = Path(tmp)
        banco = raiz / "dados" / "graphow.db"
        banco.parent.mkdir(parents=True, exist_ok=True)
        store, kernel = abrir_kernel_sqlite(banco)
        telemetria = RepositorioTelemetria(store.conexao, trava=store.trava)
        substituicoes: dict[str, str] = {}
        try:
            with _com_python_no_path():
                substituicoes.update(_conduzir_goal_1(raiz, kernel, telemetria))
                substituicoes.update(_conduzir_goal_2(raiz, kernel, telemetria))
                substituicoes.update(_conduzir_goal_3(raiz, kernel, telemetria))
            for base, marcador in ((raiz, "/marcador/raiz"), (Path.home(), "/marcador/home")):
                for var in {str(base), str(base.resolve()), base.as_posix(), base.resolve().as_posix()}:
                    substituicoes.setdefault(var, marcador)
            pares_ordenados = sorted(substituicoes.items(), key=lambda item: len(item[0]), reverse=True)
            eventos = [_serializar_evento(ev, pares_ordenados) for ev in store.ler_eventos("main")]
        finally:
            store.fechar()
        _gravar_eventos_gz(eventos, ARQUIVO_EVENTOS)
    _gravar_referencias_cli(ARQUIVO_EVENTOS, DADOS_DIR, ("goal-soma", "goal-portao", "goal-calc"))
    print(f"Gerado {ARQUIVO_EVENTOS} ({len(eventos)} eventos) e referencias CLI em {DADOS_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
