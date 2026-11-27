"""Testes da medição de escala: o fechamento no rollup e a saída da CLI após a mudança."""

from pathlib import Path
import re

from graphow.api.cli_execucao import CODIGO_SUCESSO, ExecutorLinhaDeComando
from graphow.api.cli_parser import construir_parser
from graphow.api.console import EscritorConsoleEmMemoria
from graphow.core.models import ArestaGrafo, GrafoEstado, NoGrafo
from graphow.core.types import TipoAresta, TipoNo
from graphow.kernel.patch_models import ItemPatch, OperacaoPatch
from graphow.kernel.write_kernel import WriteKernel
from graphow.observability.escala import MedidorDeEscala, medir_escala
from graphow.projection.graph_view import GrafoView
from graphow.storage.in_memory_store import InMemoryEventStore
from graphow.storage.sqlite_store import SQLiteEventStore
from tests.apoio_do_livro import gravar_legado

# Saída gravada de `graphow medir-escala` antes de mover `avaliacao/escala.py`,
# para o mesmo grafo pequeno abaixo (normalizando apenas os milissegundos do rollup).
# Os tamanhos do payload do canvas caíram 0,1 a 0,2 KB na T4i1: o nó deixou de levar `lock_ativo`. Na T4k2 voltaram a
# crescer 0,2 KB: o nó leva `goal_id`, `legado` e `estado`. A primeira linha é o que a tela abre, sem o legado; as
# demais o pedem (`legado=1`), como a árvore faz.
# O panorama da raiz subiu de 70 para 99 tokens na T4k1: a vista do Projeto passou a listar os Goals
# e as sessões com memória, e a contar o legado (Setor), em vez de listar os filhos por tipo.
SAIDA_GRAVADA_ANTES: tuple[str, ...] = (
    "=== ESCALA DO GRAFO ABERTO ===",
    "Nos: 6 | Arestas: 4",
    "Nos fora de qualquer hierarquia: 0",
    "Rollup por commit (com fechamento): <ms>",
    "Panorama da raiz a 1500 tokens: 99 tokens",
    "",
    "Payload do canvas por recorte:",
    "  sem recorte, sem legado       2 nos       1.3 KB",
    "  sem recorte                   6 nos       3.7 KB",
    "  colapsado em setor            3 nos       2.1 KB",
    "  colapsado em sessao           4 nos       2.9 KB",
    "  escopo ativo (raio 1)         4 nos       3.0 KB",
    "  caminho critico               6 nos       3.9 KB",
    "",
    "Descobrir onde ha trabalho aberto:",
    "  varredura de todos os conteineres     316 tokens",
    "  caminho guiado pelo rollup            289 tokens  (1.1x)",
    "  passos: proj-ativo -> setor-1 -> sess-1",
    "",
    "Busca (termo: encontrados | tokens no teto de 50 -> no limite padrao):",
    "  dados         2 achados |     66 ->    66 tokens",
    "  modelo        2 achados |     66 ->    66 tokens",
    "  a             6 achados |    164 ->   138 tokens",
)


def _popular_banco_pequeno(caminho_db: Path) -> None:
    """Cria um grafo pequeno e determinístico, na forma antiga que o banco do dono tem, direto no log de um banco descartável."""
    nos = (
        ("proj-vazio", TipoNo.PROJETO, "Projeto sem demanda", {}),
        ("proj-ativo", TipoNo.PROJETO, "Projeto modelo de dados", {}),
        ("setor-1", TipoNo.SETOR, "Setor principal", {}),
        ("sess-1", TipoNo.SESSAO, "Sessao inicial", {"status": "ativa"}),
        ("task-1", TipoNo.TASK, "Modelar dados iniciais", {"status": "pendente"}),
        ("dec-1", TipoNo.DECISION, "Usar modelo enxuto", {"motivo": "simplicidade"}),
    )
    arestas = (
        ("e-contem-1", "proj-ativo", "setor-1", TipoAresta.CONTEM),
        ("e-contem-2", "setor-1", "sess-1", TipoAresta.CONTEM),
        ("e-prod-1", "sess-1", "task-1", TipoAresta.PRODUZ),
        ("e-prod-2", "sess-1", "dec-1", TipoAresta.PRODUZ),
    )
    operacoes = [
        ItemPatch(
            op=OperacaoPatch.ADD,
            path=f"/nos/{id_no}",
            value={"id": id_no, "tipo": tipo.value, "rotulo": rotulo, "propriedades": props},
        )
        for id_no, tipo, rotulo, props in nos
    ] + [
        ItemPatch(
            op=OperacaoPatch.ADD,
            path=f"/arestas/{id_aresta}",
            value={"id": id_aresta, "origem_id": origem, "destino_id": destino, "tipo": tipo.value},
        )
        for id_aresta, origem, destino, tipo in arestas
    ]
    with SQLiteEventStore(str(caminho_db)) as store:
        gravar_legado(WriteKernel(store), operacoes)


def _normalizar_tempo_rollup(linhas: list[str]) -> tuple[str, ...]:
    """Substitui o tempo de relógio do rollup para comparar o restante linha a linha."""
    padrao = re.compile(r"^(Rollup por commit \(com fechamento\): )\d+\.\d{2} ms$")
    return tuple(padrao.sub(r"\1<ms>", linha) for linha in linhas)


def test_medir_escala_da_o_mesmo_relatorio_de_antes_sobre_banco_descartavel_nominal(tmp_path: Path) -> None:
    """Mover para observability mantém o mesmo relatório da CLI sobre o mesmo grafo."""
    caminho_db = tmp_path / "escala.db"
    _popular_banco_pequeno(caminho_db)
    console = EscritorConsoleEmMemoria()

    codigo = ExecutorLinhaDeComando(console).executar(
        construir_parser().parse_args(["--db", str(caminho_db), "medir-escala"])
    )

    assert codigo == CODIGO_SUCESSO
    assert console.linhas[0] == f"Banco: {caminho_db.resolve()}"
    assert _normalizar_tempo_rollup(console.linhas[1:]) == SAIDA_GRAVADA_ANTES


def test_relatorio_de_escala_mede_o_rollup_e_o_panorama_da_raiz_nominal(tmp_path: Path) -> None:
    """As duas medidas que decidem se o fechamento pode viajar no rollup."""
    caminho_db = tmp_path / "rollup.db"
    _popular_banco_pequeno(caminho_db)
    with SQLiteEventStore(str(caminho_db)) as store:
        relatorio = medir_escala(WriteKernel(store))

    assert relatorio.milissegundos_do_rollup >= 0.0
    assert relatorio.tokens_do_panorama_da_raiz > 0
    texto = "\n".join(relatorio.formatar())
    assert "Rollup por commit" in texto
    assert "Panorama da raiz" in texto


def test_descida_guiada_parte_do_projeto_com_trabalho_aberto_edge_case() -> None:
    """Caso de borda: partir do primeiro Projeto media a descida num projeto vazio e inflava o fator."""
    nos = {
        "p-vazio": NoGrafo("p-vazio", TipoNo.PROJETO, "Vazio"),
        "p-ativo": NoGrafo("p-ativo", TipoNo.PROJETO, "Ativo"),
        "s": NoGrafo("s", TipoNo.SETOR, "Setor"),
        "se": NoGrafo("se", TipoNo.SESSAO, "Sessao"),
        "t": NoGrafo("t", TipoNo.TASK, "Tarefa", {"status": "pendente"}),
    }
    arestas = {
        "c1": ArestaGrafo("c1", "p-ativo", "s", TipoAresta.CONTEM),
        "c2": ArestaGrafo("c2", "s", "se", TipoAresta.CONTEM),
        "p1": ArestaGrafo("p1", "se", "t", TipoAresta.PRODUZ),
    }
    view = GrafoView(GrafoEstado(nos=nos, arestas=arestas))

    assert MedidorDeEscala(WriteKernel(InMemoryEventStore()))._encontrar_raiz(view) == "p-ativo"
