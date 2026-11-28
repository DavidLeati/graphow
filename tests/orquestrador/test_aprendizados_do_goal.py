"""T5e: toda sessao de papel leva os aprendizados que alcancam o Goal, e so os do Projeto dele e os globais."""

import copy
from datetime import datetime
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys

from graphow.core.types import TipoNo
from graphow.kernel.write_kernel import WriteKernel
from graphow.orquestrador.aprendizados_do_goal import ABERTURA_DO_BLOCO, LIMITE_COM_COMO_APLICAR, bloco_de_aprendizados
from graphow.orquestrador.contexto_do_laco import MotivoDaParada, OpcoesDoLaco
from graphow.orquestrador.esquemas import ESQUEMA_POR_PAPEL
from graphow.orquestrador.sessoes_de_papel import ConfiguracaoDasSessoes, PedidoDePapel, SessoesDePapel
from graphow.orquestrador.trava_do_git import gravar_hook_da_trava
from graphow.sessoes.leitura_stream import ler_stream
from graphow.sessoes.pedido import PedidoDeSessao
from graphow.sessoes.sessao_claude import ExecutorDeSessao, ResultadoDeSessao
from graphow.storage.telemetria_de_sessoes import RepositorioTelemetria

from tests.apoio_do_livro import gravar_legado
from tests.context.cenario_de_alcance import APRENDIZADO, PROJETO_A, PROJETO_B, kernel_do_aprendizado_promovido_ao_setor
from tests.kernel.lotes_sob_o_projeto import aresta, no
from tests.orquestrador.apoio_git import criar_repositorio
from tests.orquestrador.apoio_laco import Bancada, montar_bancada, roteiro_completo, roteiro_em_dois_marcos_com_um_ciclo_cada

AUTONOMO: OpcoesDoLaco = OpcoesDoLaco(modo="autonomo")
COM_ORCAMENTO: OpcoesDoLaco = OpcoesDoLaco(modo="autonomo", orcamento_usd=10.0)
TITULO: str = "Aprendizados que alcancam o Goal"


def _promover(kernel: WriteKernel, id_aprendizado: str, destino: str) -> None:
    """O humano promove o aprendizado ao destino, como a tela de Memoria faz."""
    gravar_legado(kernel, (aresta(id_aprendizado, destino, "vale_para"),))


def _cenario_de_dois_projetos() -> WriteKernel:
    """O cenario do alcance (A promove a um Setor, B nada) com um de B, um global e um sem promocao."""
    kernel = kernel_do_aprendizado_promovido_ao_setor()
    gravar_legado(kernel, (
        no("apr-b", "Aprendizado", como_aplicar="so vale em B"),
        no("apr-g", "Aprendizado", como_aplicar="vale em todo lugar", alcance="global"),
        no("apr-solto", "Aprendizado", como_aplicar="ninguem promoveu"),
    ))
    _promover(kernel, "apr-b", PROJETO_B)
    return kernel


def _bloco(kernel: WriteKernel, id_goal: str) -> str:
    """O bloco do Goal sobre a projecao de agora."""
    return bloco_de_aprendizados(kernel.obter_view(), id_goal)


def test_goal_de_a_recebe_o_de_a_e_o_global_e_nunca_o_de_b_nem_o_sem_promocao_nominal() -> None:
    """T5e.2 (F5.3): dois Projetos e um global; o Goal de A le o de A (promovido ao Setor dele) e o global."""
    kernel = _cenario_de_dois_projetos()

    bloco_de_a, bloco_de_b = _bloco(kernel, "goal-a"), _bloco(kernel, "goal-b")

    assert APRENDIZADO in bloco_de_a and "apr-g" in bloco_de_a
    assert "apr-b" not in bloco_de_a and "apr-solto" not in bloco_de_a
    assert "apr-b" in bloco_de_b and "apr-g" in bloco_de_b
    assert APRENDIZADO not in bloco_de_b and "apr-solto" not in bloco_de_b


def test_a_primeira_linha_diz_o_que_o_bloco_e_e_a_regra_do_pedido_vem_logo_depois_nominal() -> None:
    """T5e: a abertura diz que sao os Goals anteriores e que o pedido do humano vence."""
    primeira, segunda, *_ = _bloco(_cenario_de_dois_projetos(), "goal-a").splitlines()

    assert primeira == ABERTURA_DO_BLOCO and TITULO in primeira and "Goals anteriores" in primeira
    assert "quando couber" in primeira and "perde para o pedido" in segunda


def test_montar_o_bloco_nao_grava_evento_e_o_aprendizado_do_setor_alcanca_o_projeto_nominal() -> None:
    """T5e.6: sobre o recorte, ler nao grava; o promovido a um Setor chega ao Goal do Projeto que contem o Setor."""
    kernel = _cenario_de_dois_projetos()
    antes = kernel.repositorio.obter_ultimo_seq("main")

    bloco = _bloco(kernel, "goal-a")

    assert kernel.repositorio.obter_ultimo_seq("main") == antes
    assert APRENDIZADO in bloco


def test_sem_vigente_nao_ha_bloco_edge_case() -> None:
    """T5e.3: so aprendizado sem promocao, ou Goal sem Projeto, nao produz bloco."""
    sem_nada = kernel_do_aprendizado_promovido_ao_setor()
    gravar_legado(sem_nada, (no("apr-solto", "Aprendizado", como_aplicar="ninguem promoveu"),))
    assert _bloco(sem_nada, "goal-b") == ""


def test_acima_de_4000_caracteres_o_resto_vai_so_com_a_afirmacao_e_o_id_edge_case() -> None:
    """T5e.3: os mais novos levam o como aplicar ate o limite; os mais antigos so a afirmacao, ainda com o id."""
    kernel = kernel_do_aprendizado_promovido_ao_setor()
    longo = "x" * 900
    for numero in range(8):
        gravar_legado(kernel, (no(f"apr-{numero}", "Aprendizado", como_aplicar=f"{longo}{numero}"),))
        _promover(kernel, f"apr-{numero}", PROJETO_A)

    linhas = _bloco(kernel, "goal-a").splitlines()[2:]

    ids = [linha.split("]")[0].removeprefix("- [") for linha in linhas]
    assert ids[:8] == [f"apr-{numero}" for numero in range(7, -1, -1)]
    com = [linha for linha in linhas if "como aplicar" in linha and "[vale_para" in linha]
    sem = [linha for linha in linhas if "-> como aplicar" not in linha]
    assert 0 < len(com) < 8 and sum(len(linha) for linha in com) <= LIMITE_COM_COMO_APLICAR
    assert [linha for linha in linhas[:len(com)]] == com and sem and all(longo not in linha for linha in sem)


def _com_aprendizado_no_projeto(bancada: Bancada) -> None:
    """Cria o Goal da spec (orcamento zero) e promove um aprendizado ao Projeto dele."""
    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, OpcoesDoLaco(orcamento_usd=0.0))
    assert parada.motivo == MotivoDaParada.ORCAMENTO, parada.mensagem
    projetos = bancada.kernel.obter_view().listar_nos_por_tipo(TipoNo.PROJETO)
    assert len(projetos) == 1
    gravar_legado(bancada.kernel, (no("apr-real", "Aprendizado", afirmacao="rode o teste antes", como_aplicar="rode antes de commitar"),))
    _promover(bancada.kernel, "apr-real", projetos[0].id)


def test_toda_sessao_de_papel_do_goal_leva_o_bloco_com_o_aprendizado_nominal(tmp_path: Path) -> None:
    """T5e.1: com o claude falso, cada papel, a fatia de correcao e a de marco recebem o bloco na primeira invocacao."""
    bancada = montar_bancada(tmp_path, roteiro_em_dois_marcos_com_um_ciclo_cada())
    _com_aprendizado_no_projeto(bancada)

    parada = bancada.orquestrador().rodar("goal-soma", COM_ORCAMENTO)

    assert parada.fechou, parada.mensagem
    chamadas = bancada.chamadas()
    assert {c["papel"] for c in chamadas} >= {"planejador", "aceite", "executor", "verificador", "conferencia"}
    for chamada in chamadas:
        if "--resume" not in chamada["argv"]:
            assert TITULO in chamada["stdin"] and "apr-real" in chamada["stdin"], chamada["papel"]


def test_sem_aprendizado_o_briefing_nao_leva_o_bloco_nominal(tmp_path: Path) -> None:
    """T5e.3: sem vigente, nenhuma sessao traz o bloco; o resto do briefing e o de sempre."""
    bancada = montar_bancada(tmp_path, roteiro_completo())

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    assert all(TITULO not in chamada["stdin"] for chamada in bancada.chamadas())


def test_a_retomada_por_schema_nao_repete_o_bloco_edge_case(tmp_path: Path) -> None:
    """T5e.4: a primeira resposta do planejador sai do schema; a retomada leva so os problemas."""
    roteiro = roteiro_completo()
    roteiro["planejador"] = [{"saida": {"titulo": "sem o resto"}, "custo": 0.1}, *copy.deepcopy(roteiro["planejador"])]
    bancada = montar_bancada(tmp_path, roteiro)
    _com_aprendizado_no_projeto(bancada)

    parada = bancada.orquestrador().rodar("goal-soma", COM_ORCAMENTO)

    assert parada.fechou, parada.mensagem
    planejador = bancada.chamadas("planejador")
    assert len(planejador) == 2 and "--resume" not in planejador[0]["argv"] and "--resume" in planejador[1]["argv"]
    assert TITULO in planejador[0]["stdin"] and TITULO not in planejador[1]["stdin"]


def test_importar_o_laco_num_processo_limpo_nao_cai_em_ciclo_edge_case() -> None:
    """T5e.5: o bloco usa `context/`, que importa o orquestrador por outro lado; o laco ainda importa limpo."""
    raiz = str(Path(sys.modules["graphow"].__file__ or "").resolve().parent.parent)
    ambiente = {**os.environ, "PYTHONPATH": raiz}

    for modulo in ("graphow.orquestrador.laco", "graphow.orquestrador.aprendizados_do_goal"):
        feito = subprocess.run([sys.executable, "-c", f"import {modulo}"], env=ambiente, capture_output=True, text=True, check=False)
        assert feito.returncode == 0, feito.stderr


class _ExecutorQueAnota(ExecutorDeSessao):
    """O executor que guarda o prompt de cada invocacao e devolve uma saida que o schema recusa."""

    def __init__(self) -> None:
        super().__init__(("claude",), {})
        self.prompts: list[str] = []

    def rodar(self, pedido: PedidoDeSessao) -> ResultadoDeSessao:
        self.prompts.append(pedido.prompt)
        linha = json.dumps({"type": "result", "subtype": "success", "is_error": False, "session_id": "s1", "result": "{}",
                            "structured_output": {}, "total_cost_usd": 0, "num_turns": 1})
        agora = datetime.now()
        return ResultadoDeSessao(comando=("claude",), arquivo_stream=pedido.arquivo_stream, inicio=agora, fim=agora,
                                 codigo_saida=0, tempo_esgotado=False, leitura=ler_stream([linha]))


def _sessoes(tmp_path: Path, bloco: str) -> tuple[SessoesDePapel, _ExecutorQueAnota, Path]:
    """As sessoes sobre um repositorio de brinquedo, com o executor que anota e a funcao do bloco dada."""
    area = criar_repositorio(tmp_path / "area", {"README.md": "# brinquedo\n"})
    executor = _ExecutorQueAnota()
    configuracao = ConfiguracaoDasSessoes(
        pasta_das_sessoes=tmp_path / "sessoes", ambiente_da_trava={}, hook_da_trava=gravar_hook_da_trava(tmp_path / "estado"),
        bloco_de_aprendizados=lambda: bloco,
    )
    telemetria = RepositorioTelemetria(sqlite3.connect(":memory:", check_same_thread=False))
    return SessoesDePapel(executor, telemetria, configuracao), executor, area


def test_os_oito_papeis_recebem_o_bloco_na_primeira_invocacao_e_a_retomada_nao_o_repete_nominal(tmp_path: Path) -> None:
    """T5e.1 e T5e.4: o ponto unico e `rodar`; a primeira invocacao leva o bloco apos o briefing, a retomada so os problemas."""
    for papel in ESQUEMA_POR_PAPEL:
        sessoes, executor, area = _sessoes(tmp_path / papel, "BLOCO DE TESTE")
        pedido = PedidoDePapel(papel=papel, id_goal="g", pasta=area, briefing="o briefing", conferir=lambda dados: ())

        resposta = sessoes.rodar(pedido)

        assert resposta.dados is None and len(executor.prompts) == 2, papel
        assert executor.prompts[0] == "o briefing\n\nBLOCO DE TESTE", papel
        assert "BLOCO DE TESTE" not in executor.prompts[1], papel


def test_sem_bloco_o_briefing_vai_byte_a_byte_como_era_nominal(tmp_path: Path) -> None:
    """T5e.3: a funcao que devolve vazio nao muda um byte do briefing."""
    sessoes, executor, area = _sessoes(tmp_path, "")

    sessoes.rodar(PedidoDePapel(papel="executor", id_goal="g", pasta=area, briefing="o briefing", conferir=lambda dados: ()))

    assert executor.prompts[0] == "o briefing"
