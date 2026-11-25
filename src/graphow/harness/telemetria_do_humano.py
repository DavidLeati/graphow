"""A sessão do humano na telemetria: uma linha por sessão do Claude Code, aberta no início e fechada no fim.

O hook não grava nó no grafo. O que ele sabe de uma sessão (onde rodou, quando
começou e acabou, o modelo, os tokens e os turnos que a transcrição mostra) vai
para `telemetria_de_sessoes`, a mesma tabela das sessões de papel do
orquestrador, com papel `humano` e `id_goal` vazio. Uma sessão retomada reabre a
linha que já tem, em vez de abrir outra.

Sem consumo legível, a linha fecha sem tokens e diz por quê em `erro`: o motivo
da falta de leitura não é erro da sessão (`is_error` segue falso), é o que a
medição não pôde dizer.
"""

from dataclasses import dataclass, replace
from datetime import datetime

from graphow.harness.entrada_hook import MODELO_DESCONHECIDO
from graphow.harness.transcricao import LeituraDaTranscricao
from graphow.sessoes.leitura_stream import UsoDeTokens
from graphow.storage.telemetria_de_sessoes import (
    ESTADO_CONCLUIDA,
    ESTADO_EM_ANDAMENTO,
    PAPEL_DO_HUMANO,
    RepositorioTelemetria,
    SessaoRegistrada,
)


@dataclass(frozen=True)
class SessaoDoHook:
    """O que o hook sabe da sessão: o id, a raiz do repositório onde rodou e o modelo declarado."""

    id: str
    repositorio: str
    modelo: str = MODELO_DESCONHECIDO


def _agora() -> str:
    """O instante, com o fuso da máquina."""
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _modelo(declarado: str, anterior: str = "") -> str:
    """O modelo que se sabe; o desconhecido não apaga o que a linha já tinha."""
    return declarado if declarado and declarado != MODELO_DESCONHECIDO else anterior


def abrir_linha(telemetria: RepositorioTelemetria, sessao: SessaoDoHook) -> None:
    """Abre a linha da sessão; se ela já existe (sessão retomada), a devolve a `em_andamento` sem fim."""
    existente = telemetria.da_sessao_do_humano(sessao.id)
    if existente is None:
        telemetria.registrar(
            SessaoRegistrada(
                id_goal="",
                papel=PAPEL_DO_HUMANO,
                session_id=sessao.id,
                repositorio=sessao.repositorio,
                modelo=_modelo(sessao.modelo),
                inicio=_agora(),
                estado=ESTADO_EM_ANDAMENTO,
            )
        )
        return
    reaberta = replace(existente, fim="", estado=ESTADO_EM_ANDAMENTO, modelo=_modelo(sessao.modelo, existente.modelo))
    telemetria.atualizar(existente.id_linha, reaberta)


def fechar_linha(telemetria: RepositorioTelemetria, sessao: SessaoDoHook, leitura: LeituraDaTranscricao) -> None:
    """Fecha a linha com o consumo lido da transcrição; sem linha aberta (hook instalado no meio), abre e fecha."""
    existente = telemetria.da_sessao_do_humano(sessao.id)
    base = existente or SessaoRegistrada(
        id_goal="", papel=PAPEL_DO_HUMANO, session_id=sessao.id, repositorio=sessao.repositorio
    )
    fechada = replace(
        base,
        fim=_agora(),
        estado=ESTADO_CONCLUIDA,
        modelo=_modelo(sessao.modelo, _modelo(_do_consumo(leitura), base.modelo)),
        **_consumo_em_campos(leitura),
    )
    if existente is None:
        telemetria.registrar(fechada)
    else:
        telemetria.atualizar(existente.id_linha, fechada)


def _do_consumo(leitura: LeituraDaTranscricao) -> str:
    """O modelo que mais respondeu na transcrição; vazio sem ela."""
    return leitura.consumo.modelo_principal if leitura.consumo is not None else ""


def _consumo_em_campos(leitura: LeituraDaTranscricao) -> dict[str, object]:
    """Tokens, turnos e duração lidos da transcrição; sem consumo, só o motivo."""
    consumo = leitura.consumo
    if consumo is None:
        return {"erro": leitura.motivo_sem_consumo}
    uso = UsoDeTokens(
        entrada=consumo.tokens.get("tokens_entrada", 0),
        saida=consumo.tokens.get("tokens_saida", 0),
        cache_leitura=consumo.tokens.get("tokens_cache_leitura", 0),
        cache_criacao=consumo.tokens.get("tokens_cache_criacao", 0),
    )
    duracao = (consumo.fim - consumo.inicio).total_seconds() if consumo.inicio and consumo.fim else 0.0
    return {"tokens": uso.em_dicionario(), "turnos": consumo.mensagens_de_modelo, "duracao_s": duracao, "erro": ""}
