"""T5k: `graphow bancada rodar --memoria-de`, a bancada com a memória da execução anterior, com o claude falso."""

import hashlib
import json
import os
from pathlib import Path
import sys
from typing import Any

import pytest

from graphow.api.cli_bancada import executar_bancada
from graphow.api.cli_parser import construir_parser
from graphow.api.console import EscritorConsoleEmMemoria
from graphow.bancada.arquiteturas import registro_padrao
from graphow.bancada.execucao import ConfiguracaoDaRodada, rodar_projetos
from graphow.bancada.memoria_herdada import herdar_memoria
from graphow.bancada.projetos import Bancada, ErroDaBancada
from graphow.core.types import TipoAresta, TipoNo
from graphow.kernel.composicao import montar_kernel_sqlite
from graphow.projection.projeto_do_repositorio import VARIAVEL_DO_PROJETO
from graphow.sessoes.sessao_claude import ExecutorDeSessao
from graphow.storage.sqlite_store import SQLiteEventStore

from tests.apoio_do_livro import gravar_legado
from tests.bancada.test_rodar_orquestrar import _roteiro as roteiro_de_uma_fatia
from tests.kernel.lotes_sob_o_projeto import aresta, no
from tests.orquestrador.apoio_laco import CLAUDE_ROTEIRIZADO

TITULO_DO_BLOCO: str = "Aprendizados que alcancam o Goal"
APRENDIZADO: str = "apr-da-primeira"


def _executor(tmp_path: Path, nome: str, copias: int = 1) -> tuple[ExecutorDeSessao, Path]:
    """O claude falso com o roteiro da fatia repetido `copias` vezes (uma por execucao da rodada), e o registro dele."""
    roteiro = tmp_path / f"roteiro-{nome}.json"
    todos = {papel: respostas * copias for papel, respostas in roteiro_de_uma_fatia().items()}
    roteiro.write_text(json.dumps(todos), encoding="utf-8")
    registro = tmp_path / f"registro-{nome}"
    ambiente = {**os.environ, "GRAPHOW_TESTE_ROTEIRO": str(roteiro), "GRAPHOW_TESTE_REGISTRO": str(registro)}
    return ExecutorDeSessao((sys.executable, str(CLAUDE_ROTEIRIZADO)), ambiente), registro


def _rodar(tmp_path: Path, nome: str, projetos: tuple[str, ...], memoria_de: tuple[Path, ...] = ()) -> tuple[Path, ...]:
    """Uma rodada da arquitetura orquestrar nos projetos, numa saida propria; devolve a pasta de cada execucao."""
    bancada = Bancada()
    executor, _ = _executor(tmp_path, nome, len(projetos))
    configuracao = ConfiguracaoDaRodada(
        bancada=bancada, saida=tmp_path / nome, raiz_das_transcricoes=tmp_path / "sem-transcricoes", memoria_de=memoria_de
    )
    gravadas = rodar_projetos(
        lambda: registro_padrao().criar("orquestrar"), tuple(bancada.projeto(p) for p in projetos), configuracao, sessoes=executor
    )
    assert [g.registro["erro"] for g in gravadas] == [""] * len(projetos)
    return tuple(g.diretorio for g in gravadas)


def _com_o_banco(pasta: Path) -> SQLiteEventStore:
    """O banco da execucao, aberto para ler ou gravar."""
    return SQLiteEventStore(pasta / "graphow.db")


def _projeto_do_goal(pasta: Path) -> tuple[str, str]:
    """O id do Goal da execucao e o id do Projeto que o contem, lidos do banco dela."""
    id_goal = json.loads((pasta / "orquestrar.json").read_text(encoding="utf-8"))["id_goal"]
    with _com_o_banco(pasta) as store:
        view = montar_kernel_sqlite(store).obter_view()
        (entrada,) = view.obter_arestas_entrada(id_goal, TipoAresta.CONTEM)
        return id_goal, entrada.origem_id


def _promover(pasta: Path, id_aprendizado: str) -> None:
    """O humano registra um aprendizado e o promove ao Projeto do Goal da execucao, como a tela de Memoria faz."""
    _, projeto = _projeto_do_goal(pasta)
    with _com_o_banco(pasta) as store:
        kernel = montar_kernel_sqlite(store)
        novo = no(id_aprendizado, "Aprendizado", afirmacao="rode o teste antes", como_aplicar="rode antes de commitar")
        gravar_legado(kernel, (novo,))
        gravar_legado(kernel, (aresta(id_aprendizado, projeto, "vale_para"),))


def _sha(pasta: Path) -> str:
    """O sha256 do banco da execucao."""
    return hashlib.sha256((pasta / "graphow.db").read_bytes()).hexdigest()


def _registro(pasta: Path) -> dict[str, Any]:
    """O `execucao.json` gravado."""
    return json.loads((pasta / "execucao.json").read_text(encoding="utf-8"))


def _projetos_do_banco(pasta: Path) -> list[str]:
    """Os ids dos Projetos do banco da execucao."""
    with _com_o_banco(pasta) as store:
        return [item.id for item in montar_kernel_sqlite(store).obter_view().listar_nos_por_tipo(TipoNo.PROJETO)]


def test_a_memoria_promovida_chega_ao_briefing_e_o_goal_novo_mora_no_projeto_da_anterior_nominal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """T5k.1, T5k.3, T5k.4: pela CLI, o aprendizado promovido na primeira vai a todo briefing da segunda; a primeira nao muda."""
    monkeypatch.delenv(VARIAVEL_DO_PROJETO, raising=False)
    (primeira,) = _rodar(tmp_path, "um", ("api-tarefas",))
    _promover(primeira, APRENDIZADO)
    antes, (goal_anterior, projeto) = _sha(primeira), _projeto_do_goal(primeira)
    executor, registro = _executor(tmp_path, "dois")
    argumentos = construir_parser().parse_args(
        ["bancada", "rodar", "--arquitetura", "orquestrar", "--projeto", "api-tarefas", "--saida", str(tmp_path / "dois"),
         "--transcricoes", str(tmp_path / "sem-transcricoes"), "--memoria-de", str(primeira)]
    )
    console = EscritorConsoleEmMemoria()

    codigo = executar_bancada(argumentos, console, sessoes=executor)

    (segunda,) = (tmp_path / "dois").iterdir()
    gravado, (id_goal, projeto_do_goal) = _registro(segunda), _projeto_do_goal(segunda)
    assert codigo == 0, gravado["erro"]
    assert gravado["memoria"] == {"pasta": str(primeira), "projeto": projeto, "vigentes": 1}
    saida = "\n".join(console.linhas)
    assert "memoria herdada de" in saida and "1 aprendizado(s) vigente(s)" in saida
    assert (id_goal, projeto_do_goal, _projetos_do_banco(segunda)) == (f"{goal_anterior}-2", projeto, [projeto])
    chamadas = [json.loads(arquivo.read_text(encoding="utf-8")) for arquivo in sorted(registro.glob("*.json"))]
    novas = [chamada for chamada in chamadas if "--resume" not in chamada["argv"]]
    assert novas and all(TITULO_DO_BLOCO in c["stdin"] and APRENDIZADO in c["stdin"] for c in novas)
    assert _sha(primeira) == antes
    assert "memoria" not in _registro(primeira)
    assert (len(gravado["sessoes"]), gravado["metricas"]["custo_usd"]) == (4, 1.3)


def test_duas_execucoes_de_projetos_diferentes_em_paralelo_cada_uma_no_projeto_certo_nominal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """T5k.2: duas memorias na mesma rodada; cada Goal novo no Projeto da sua anterior, e o ambiente do processo intacto."""
    monkeypatch.delenv(VARIAVEL_DO_PROJETO, raising=False)
    anteriores = _rodar(tmp_path, "um", ("api-tarefas", "estoque-loja"))
    projetos = [_projeto_do_goal(pasta)[1] for pasta in anteriores]
    assert projetos[0] != projetos[1]
    shas = [_sha(pasta) for pasta in anteriores]

    novas = _rodar(tmp_path, "dois", ("api-tarefas", "estoque-loja"), memoria_de=anteriores)

    assert [_projeto_do_goal(pasta)[1] for pasta in novas] == projetos
    assert [_projetos_do_banco(pasta) for pasta in novas] == [[projetos[0]], [projetos[1]]]
    assert [_registro(pasta)["memoria"]["projeto"] for pasta in novas] == projetos
    assert [_sha(pasta) for pasta in anteriores] == shas
    assert VARIAVEL_DO_PROJETO not in os.environ


def test_sem_a_opcao_a_execucao_nao_herda_nada_e_o_projeto_sai_do_caminho_nominal(tmp_path: Path) -> None:
    """T5k.6: sem `--memoria-de` nao ha chave `memoria` e um banco novo ganha o proprio Projeto."""
    (execucao,) = _rodar(tmp_path, "um", ("api-tarefas",))

    assert "memoria" not in _registro(execucao)
    assert len(_projetos_do_banco(execucao)) == 1


def _recusa(tmp_path: Path, projeto: str, memoria: Path, arquitetura: str = "orquestrar") -> str:
    """O motivo da recusa de uma rodada com a memoria dada; a saida fica sem pasta nenhuma."""
    bancada = Bancada()
    configuracao = ConfiguracaoDaRodada(
        bancada=bancada, saida=tmp_path / "recusada", raiz_das_transcricoes=tmp_path / "sem", memoria_de=(memoria,)
    )
    with pytest.raises(ErroDaBancada) as recusa:
        rodar_projetos(
            lambda: registro_padrao().criar(arquitetura), (bancada.projeto(projeto),), configuracao,
            sessoes=_executor(tmp_path, "recusa")[0],
        )
    assert not (tmp_path / "recusada").exists()
    return recusa.value.formatar_para_llm()


def test_a_memoria_de_outro_brinquedo_e_recusada_com_o_motivo_edge_case(tmp_path: Path) -> None:
    """T5k.5: a execucao anterior e do estoque-loja e a rodada e do api-tarefas."""
    (anterior,) = _rodar(tmp_path, "um", ("estoque-loja",))

    motivo = _recusa(tmp_path, "api-tarefas", anterior)

    assert "outro brinquedo" in motivo and "estoque-loja" in motivo and "api-tarefas" in motivo


def test_a_memoria_de_outra_arquitetura_e_recusada_com_o_motivo_edge_case(tmp_path: Path) -> None:
    """T5k.5: uma execucao da enxuta nao tem Goal nem aprendizado; e a rodada da enxuta nao herda."""
    enxuta = tmp_path / "enxuta"
    enxuta.mkdir()
    (enxuta / "execucao.json").write_text(json.dumps({"arquitetura": "enxuta", "projeto": "api-tarefas"}), encoding="utf-8")
    (anterior,) = _rodar(tmp_path, "um", ("api-tarefas",))

    assert "so vem de uma execucao orquestrar" in _recusa(tmp_path, "api-tarefas", enxuta)
    assert "so a arquitetura orquestrar herda memoria" in _recusa(tmp_path, "api-tarefas", anterior, arquitetura="enxuta")


def test_a_pasta_sem_execucao_ou_sem_banco_e_recusada_edge_case(tmp_path: Path) -> None:
    """T5k.5: a pasta que nao e de uma execucao, ou que perdeu o banco, recusa com o arquivo que falta."""
    vazia = tmp_path / "vazia"
    vazia.mkdir()
    (anterior,) = _rodar(tmp_path, "um", ("api-tarefas",))
    (anterior / "graphow.db").unlink()

    assert "execucao.json" in _recusa(tmp_path, "api-tarefas", vazia)
    assert "graphow.db" in _recusa(tmp_path, "api-tarefas", anterior)


def test_duas_memorias_do_mesmo_projeto_sao_recusadas_edge_case(tmp_path: Path) -> None:
    """Duas anteriores do mesmo projeto nao dizem qual herdar."""
    (primeira,) = _rodar(tmp_path, "um", ("api-tarefas",))
    (segunda,) = _rodar(tmp_path, "dois", ("api-tarefas",))
    bancada = Bancada()
    configuracao = ConfiguracaoDaRodada(
        bancada=bancada, saida=tmp_path / "tres", raiz_das_transcricoes=tmp_path / "sem", memoria_de=(primeira, segunda)
    )

    with pytest.raises(ErroDaBancada, match="duas memorias"):
        rodar_projetos(
            lambda: registro_padrao().criar("orquestrar"), (bancada.projeto("api-tarefas"),), configuracao,
            sessoes=_executor(tmp_path, "tres")[0],
        )


def _ultimo_seq(pasta: Path) -> int:
    """O ultimo seq do livro-razao do banco da pasta."""
    with _com_o_banco(pasta) as store:
        return montar_kernel_sqlite(store).repositorio.obter_ultimo_seq("main")


def test_herdar_a_memoria_copia_o_banco_e_nao_grava_evento_nenhum_nominal(tmp_path: Path) -> None:
    """Compatibilidade: a copia traz os mesmos eventos da original, ler dela nao grava, e a original fica intacta."""
    (anterior,) = _rodar(tmp_path, "um", ("api-tarefas",))
    _promover(anterior, APRENDIZADO)
    eventos, antes = _ultimo_seq(anterior), _sha(anterior)
    destino = tmp_path / "copia"
    destino.mkdir()

    memoria = herdar_memoria(anterior, destino / "graphow.db")

    assert (memoria.vigentes, memoria.pasta) == (1, anterior)
    assert _ultimo_seq(destino) == eventos
    assert _sha(anterior) == antes
