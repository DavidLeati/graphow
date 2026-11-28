"""T5o3: o Git for Windows liga `core.autocrlf=true`, e o checkout do arquivo de conhecimento vem com CRLF."""

from pathlib import Path
from typing import Any

import pytest

from graphow.notas.conhecimento import CAMINHO_DO_ARQUIVO
from graphow.orquestrador.commit_do_conhecimento import conhecimento_do_fechamento

from tests.orquestrador.apoio_das_propostas import AUTONOMO
from tests.orquestrador.apoio_git import git
from tests.orquestrador.apoio_laco import Bancada, montar_bancada, roteiro_completo
from tests.orquestrador.test_conhecimento_no_fechamento import PROPOSTAS, _commits_do_conhecimento, _roteiro_com_propostas


def _autocrlf_ligado(monkeypatch: pytest.MonkeyPatch) -> None:
    """O efeito do gitconfig do sistema do Git for Windows em todo git do processo, o clone do Goal inclusive."""
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "core.autocrlf")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "true")


def _arquivo_sem_aprendizado(tmp_path: Path) -> str:
    """O arquivo que o Goal gera sem nada a promover: o de um Goal que fecha limpo, lido da main dele."""
    bancada = montar_bancada(tmp_path / "gerador", roteiro_completo())
    assert bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO).fechou
    conhecimento = conhecimento_do_fechamento(bancada.kernel.obter_view(), "goal-soma", AUTONOMO.modo)
    assert conhecimento is not None
    return conhecimento.texto


def _bancada_com_o_arquivo_commitado(tmp_path: Path, roteiro: dict[str, list[dict[str, Any]]], texto: str) -> Bancada:
    """Uma bancada cujo repositorio ja tem o arquivo commitado com o texto dado."""
    bancada = montar_bancada(tmp_path / "goal", roteiro)
    (bancada.repositorio / "docs").mkdir(exist_ok=True)
    (bancada.repositorio / CAMINHO_DO_ARQUIVO).write_text(texto, encoding="utf-8", newline="\n")
    git(bancada.repositorio, "add", "-A")
    git(bancada.repositorio, "commit", "-q", "-m", "Humano commita o conhecimento")
    return bancada


def test_com_autocrlf_o_fechamento_sem_mudanca_no_arquivo_nao_commita_nem_falha_nominal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """T5o3.1: o arquivo ja commitado, o fechamento gera o mesmo conteudo, e o checkout CRLF nao vira mudanca."""
    texto = _arquivo_sem_aprendizado(tmp_path)
    _autocrlf_ligado(monkeypatch)
    bancada = _bancada_com_o_arquivo_commitado(tmp_path, roteiro_completo(), texto)

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    assert _commits_do_conhecimento(bancada.repositorio, "main") == []


def test_com_autocrlf_o_conteudo_novo_do_arquivo_segue_commitado_com_o_trailer_nominal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """T5o3.2: o arquivo commitado tem o texto velho, o Goal promove aprendizados, e o commit sai com o trailer."""
    texto = _arquivo_sem_aprendizado(tmp_path)
    _autocrlf_ligado(monkeypatch)
    bancada = _bancada_com_o_arquivo_commitado(tmp_path, _roteiro_com_propostas(), texto)

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    (commit,) = _commits_do_conhecimento(bancada.repositorio, "main")
    novo = git(bancada.repositorio, "show", f"{commit}:{CAMINHO_DO_ARQUIVO}")
    assert all(proposta["afirmacao"] in novo for proposta in PROPOSTAS)
