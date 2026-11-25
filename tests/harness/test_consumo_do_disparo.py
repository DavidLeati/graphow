"""O que o fim da sessão grava na telemetria: tokens, modelo, turnos e duração da transcrição, ou o motivo de não haver consumo."""

import json
from pathlib import Path
import sqlite3

import pytest

from graphow.harness.consumo_do_disparo import ler_disparo
from graphow.harness.entrada_hook import EntradaDeHook
from graphow.harness.servico_harness import FaseDoHarness, PedidoDeCicloDeVida, ServicoHarness
from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.storage.telemetria_de_sessoes import SessaoRegistrada, RepositorioTelemetria


def _gravar(caminho: Path, entradas: list[dict]) -> Path:
    """Escreve a transcrição, uma entrada por linha."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text("\n".join(json.dumps(entrada) for entrada in entradas) + "\n", encoding="utf-8")
    return caminho


def _resposta(instante: str, modelo: str = "claude-opus-5", entrada: int = 3) -> dict:
    """Uma resposta do modelo, datada."""
    mensagem = {"id": f"m-{instante}", "model": modelo, "usage": {"input_tokens": entrada}, "content": []}
    return {"type": "assistant", "timestamp": instante, "message": mensagem}


def _fechar(entrada: EntradaDeHook) -> SessaoRegistrada:
    """Passa o fim pelo mesmo caminho do hook, até a linha da telemetria, e devolve a linha da sessão."""
    telemetria = RepositorioTelemetria(sqlite3.connect(":memory:"))
    pedido = PedidoDeCicloDeVida(fase=FaseDoHarness.FIM, id_sessao="sess-1", leitura=ler_disparo(FaseDoHarness.FIM, entrada))
    ServicoHarness(montar_kernel_em_memoria(), telemetria).registrar(pedido)
    linha = telemetria.da_sessao_do_humano("sess-1")
    assert linha is not None
    return linha


def test_fim_grava_modelo_tokens_turnos_e_duracao_da_transcricao_nominal(tmp_path: Path) -> None:
    """A linha leva o modelo que mais respondeu, os tokens por categoria, os turnos e a duração entre as pontas."""
    transcricao = _gravar(tmp_path / "sess-1.jsonl", [
        _resposta("2026-09-29T14:00:00.000Z", entrada=3),
        _resposta("2026-09-29T14:10:30.500Z", modelo="claude-sonnet-5", entrada=4),
        _resposta("2026-09-29T14:12:00.000Z", entrada=5),
    ])

    linha = _fechar(EntradaDeHook(id_sessao="sess-1", transcricao=str(transcricao)))

    assert linha.modelo == "claude-opus-5"
    assert linha.tokens is not None and linha.tokens["entrada"] == 12 and linha.tokens_total == 12
    assert linha.turnos == 3
    assert linha.duracao_s == 720.0
    assert (linha.erro, linha.is_error) == ("", False)


@pytest.mark.parametrize(
    ("entrada", "motivo"),
    [
        (EntradaDeHook(id_sessao="sess-1"), "sem_transcript_path"),
        (EntradaDeHook(id_sessao="sess-1", transcricao="x/nao-existe.jsonl"), "transcricao_ausente"),
    ],
)
def test_linha_sem_consumo_grava_o_motivo_edge_case(entrada: EntradaDeHook, motivo: str) -> None:
    """Caso de borda: sem tokens, a linha diz o que faltou, em vez do mesmo vazio para toda causa; não é erro da sessão."""
    linha = _fechar(entrada)

    assert (linha.erro, linha.is_error) == (motivo, False)
    assert linha.tokens is None


def test_transcricao_que_nao_se_le_grava_erro_de_leitura_edge_case(tmp_path: Path) -> None:
    """Caso de borda: o caminho existe e não se lê (aqui, uma pasta); o motivo é outro que o ausente."""
    pasta = tmp_path / "sess-1.jsonl"
    pasta.mkdir()

    assert _fechar(EntradaDeHook(id_sessao="sess-1", transcricao=str(pasta))).erro == "erro_de_leitura"


def test_fase_de_inicio_nao_le_nem_grava_motivo_edge_case() -> None:
    """Caso de borda: o início não lê transcrição, então não tem consumo a explicar."""
    leitura = ler_disparo(FaseDoHarness.INICIO, EntradaDeHook(id_sessao="sess-1"))

    assert (leitura.consumo, leitura.motivo_sem_consumo) == (None, "")
