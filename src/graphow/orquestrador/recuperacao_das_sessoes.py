"""A telemetria das sessões de papel: a linha que nasce em andamento, o fim dela e o que se relê do stream gravado.

Fora do grafo. É o que a retomada depois da queda usa: a linha que ficou em andamento é recuperada do stream, e a
saída conferida que o processo não chegou a gravar é relida dele.
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from datetime import datetime
from pathlib import Path
import json
from typing import Any

from graphow.sessoes.leitura_stream import LeituraDoStream, ler_stream
from graphow.sessoes.sessao_claude import ResultadoDeSessao, em_iso
from graphow.storage.telemetria_de_sessoes import ESTADO_CONCLUIDA, ESTADO_EM_ANDAMENTO, ESTADO_RECUPERADA, RepositorioTelemetria, SessaoRegistrada

Conferencia = Callable[[Mapping[str, Any]], tuple[str, ...]]


def saida_conferida_da_telemetria(
    registros: Sequence[SessaoRegistrada], papel: str, problemas: Conferencia
) -> Mapping[str, Any] | None:
    """A saída mais nova do papel, relida do stream gravado, que passa na conferência; None sem nenhuma.

    É o que salva a sessão paga quando o processo caiu entre o fim dela e a
    gravação do que ela devolveu.
    """
    for registro in reversed([registro for registro in registros if registro.papel == papel]):
        caminho = Path(registro.arquivo_stream)
        if not caminho.is_file():
            continue
        with caminho.open(encoding="utf-8", errors="replace") as stream:
            dados = dados_da_leitura(ler_stream(stream))
        if dados is not None and not problemas(dados):
            return dados
    return None


def com_o_resultado(aberta: SessaoRegistrada, resultado: ResultadoDeSessao) -> SessaoRegistrada:
    """A linha da invocação com o fim dela; a sessão retomada que morreu sem dizer o id fica com o id retomado."""
    tokens = resultado.tokens
    return replace(
        aberta, session_id=resultado.session_id or aberta.session_id, modelo=resultado.leitura.modelo or aberta.modelo,
        inicio=em_iso(resultado.inicio), fim=em_iso(resultado.fim), duracao_s=resultado.duracao_s,
        custo_usd=resultado.custo_usd, tokens=tokens.em_dicionario() if tokens else None, turnos=resultado.turnos,
        codigo_saida=resultado.codigo_saida, tempo_esgotado=resultado.tempo_esgotado, is_error=resultado.is_error,
        erro=resultado.motivo_do_erro, arquivo_stream=str(resultado.arquivo_stream), comando=resultado.comando,
        estado=ESTADO_CONCLUIDA,
    )


def recuperar_sessoes_em_andamento(telemetria: RepositorioTelemetria, id_goal: str) -> int:
    """As linhas que ficaram em andamento porque o orquestrador caiu; devolve quantas recuperou.

    A invocação cujo stream chegou ao `result` ganha o custo, os tokens e o id
    dele; a que não chegou fica em andamento, com o custo desconhecido.
    """
    recuperadas = 0
    for registro in telemetria.listar(id_goal):
        relido = _relido(registro) if registro.estado == ESTADO_EM_ANDAMENTO else None
        if relido is not None and relido.leitura.resultado is not None:
            erro = "recuperada do stream: o orquestrador parou antes de registrar o fim"
            linha = replace(com_o_resultado(registro, relido), estado=ESTADO_RECUPERADA, codigo_saida=None,
                            is_error=relido.leitura.resultado.is_error, erro=erro)
            telemetria.atualizar(registro.id_linha, linha)
            recuperadas += 1
    return recuperadas


def _relido(registro: SessaoRegistrada) -> ResultadoDeSessao:
    """A invocação relida do stream gravado; sem fim registrado, o fim é a última escrita do stream."""
    caminho = Path(registro.arquivo_stream)
    leitura = LeituraDoStream()
    inicio = registro.inicio or em_iso(datetime.now().astimezone())
    fim = registro.fim or inicio
    if caminho.is_file():
        with caminho.open(encoding="utf-8", errors="replace") as stream:
            leitura = ler_stream(stream)
        fim = registro.fim or em_iso(datetime.fromtimestamp(caminho.stat().st_mtime).astimezone())
    return ResultadoDeSessao(
        comando=registro.comando, arquivo_stream=caminho, inicio=datetime.fromisoformat(inicio),
        fim=datetime.fromisoformat(fim), codigo_saida=registro.codigo_saida, tempo_esgotado=registro.tempo_esgotado,
        leitura=leitura,
    )


def resultados_da_telemetria(registros: Sequence[SessaoRegistrada]) -> tuple[ResultadoDeSessao, ...]:
    """As invocações relidas dos streams gravados, como a bancada as mede."""
    return tuple(_relido(registro) for registro in registros)


def dados_da_leitura(leitura: LeituraDoStream) -> dict[str, Any] | None:
    """O objeto que a sessão devolveu: o `structured_output`, senão o JSON do texto final (o do `result` com erro é o erro, e não saída)."""
    resultado = leitura.resultado
    if resultado is None:
        return None
    if isinstance(resultado.saida_estruturada, dict):
        return resultado.saida_estruturada
    return None if resultado.is_error else _json_do_texto(resultado.texto)


def _json_do_texto(texto: str) -> dict[str, Any] | None:
    """O objeto JSON do texto final, do primeiro abre-chaves ao último fecha-chaves; None quando não há."""
    inicio, fim = texto.find("{"), texto.rfind("}")
    if inicio < 0 or fim <= inicio:
        return None
    try:
        valor = json.loads(texto[inicio:fim + 1])
    except json.JSONDecodeError:
        return None
    return valor if isinstance(valor, dict) else None
