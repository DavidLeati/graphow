"""O comando `aprendizados-por-promover`: lista por Projeto e nao grava evento (T5j)."""

from pathlib import Path

from graphow.api.cli_execucao import CODIGO_SUCESSO, ExecutorLinhaDeComando
from graphow.api.cli_parser import construir_parser
from graphow.api.console import EscritorConsoleEmMemoria
from graphow.core.types import PapelAutor
from graphow.kernel.patch_models import DadosPropostaPatch, PropostaPatch
from graphow.kernel.write_kernel import WriteKernel
from graphow.storage.localizador_banco import AmbienteEmMemoria, LocalizadorBancoEventos
from graphow.storage.sqlite_store import SQLiteEventStore
from tests.compat.test_banco_real import _contar_eventos_sql
from tests.kernel.lotes_sob_o_projeto import aresta, no
from tests.notas.cenario_de_conhecimento import OUTRO_PROJETO, PROJETO, aprendizado

CODIGO_FALHA_DOMINIO: int = 1


def _banco(tmp_path: Path) -> Path:
    """Dois Projetos com aprendizado esperando e um Goal com o seu."""
    banco = tmp_path / "graphow" / "graphow.db"
    operacoes = (
        no(PROJETO, "Projeto"),
        no(OUTRO_PROJETO, "Projeto"),
        no("sess-a", "Sessao", status="concluida"),
        aresta(PROJETO, "sess-a", "contem"),
        no("sess-b", "Sessao", status="concluida"),
        aresta(OUTRO_PROJETO, "sess-b", "contem"),
        no("dec-1", "Decision", motivo="m"),
        aresta("sess-a", "dec-1", "produz"),
        *aprendizado("apr-1"),
        no("goal-x", "Goal"),
        aresta(OUTRO_PROJETO, "goal-x", "contem"),
        no("apr-g", "Aprendizado", como_aplicar="x"),
        aresta("goal-x", "apr-g", "contem"),
        aresta("apr-g", "dec-1", "deriva_de"),
    )
    banco.parent.mkdir(parents=True)
    with SQLiteEventStore(str(banco)) as store:
        recibo = WriteKernel(store).submeter_patch(PropostaPatch.criar(DadosPropostaPatch("david", PapelAutor.HUMANO, operacoes)))
    assert recibo.sucesso, recibo.mensagem
    return banco


def _executar(argumentos: list[str], diretorio_dados: Path) -> tuple[int, str]:
    """Roda o subcomando com o diretorio de dados na pasta descartavel."""
    console = EscritorConsoleEmMemoria()
    ambiente = AmbienteEmMemoria({"LOCALAPPDATA": str(diretorio_dados)}, diretorio_dados)
    executor = ExecutorLinhaDeComando(console, LocalizadorBancoEventos(ambiente))
    codigo = executor.executar(construir_parser().parse_args(argumentos))
    return codigo, "\n".join(console.linhas)


def test_lista_por_projeto_com_o_do_goal_e_nao_grava_evento(tmp_path: Path) -> None:
    """T5j.1, T5j.2: um grupo por Projeto, o do Goal como 'do Goal', e a contagem de eventos igual."""
    banco = _banco(tmp_path)
    antes = _contar_eventos_sql(banco)

    codigo, saida = _executar(["aprendizados-por-promover"], tmp_path)

    assert codigo == CODIGO_SUCESSO
    assert f"Projeto {PROJETO} ({PROJETO}): 1" in saida and f"Projeto {OUTRO_PROJETO} ({OUTRO_PROJETO}): 1" in saida
    assert "registrado do Goal goal-x" in saida and "registrado da Sessao sess-a" in saida
    assert "Como promover" in saida and "Como descartar" in saida
    assert _contar_eventos_sql(banco) == antes


def test_projeto_mostra_so_o_dado_e_o_inexistente_falha(tmp_path: Path) -> None:
    """T5j.1: o filtro tira o outro Projeto; um id que nao e Projeto da erro e nao grava."""
    banco = _banco(tmp_path)
    antes = _contar_eventos_sql(banco)

    _, saida = _executar(["aprendizados-por-promover", "--projeto", PROJETO], tmp_path)
    codigo, erro = _executar(["aprendizados-por-promover", "--projeto", "nao-existe"], tmp_path)

    assert "apr-1" in saida and "apr-g" not in saida
    assert codigo == CODIGO_FALHA_DOMINIO and "nenhum Projeto" in erro
    assert _contar_eventos_sql(banco) == antes
