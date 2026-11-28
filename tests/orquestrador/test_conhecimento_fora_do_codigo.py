"""T5i.4: o commit do arquivo de conhecimento nao muda o commit do codigo, em cada lugar que trata o documento como fora dele."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import cast

from graphow.notas.conhecimento import CAMINHO_DO_ARQUIVO
from graphow.orquestrador.contexto_do_laco import ContextoDoGoal
from graphow.orquestrador.diff_das_correcoes import diff_das_correcoes
from graphow.orquestrador.documento_do_goal import caminho_do_documento
from graphow.orquestrador.fatia_de_conflito import _alvo_sem_conflito
from graphow.orquestrador.fora_do_codigo import fora_do_codigo
from graphow.orquestrador.git_do_goal import GitDoGoal
from graphow.orquestrador.leitura_do_goal import EstadoDoGoal
from graphow.orquestrador.rebase_no_clone import ConflitoNoRebase
from graphow.orquestrador.registro_do_rebase import _codigo_em
from graphow.orquestrador.tipo_da_verificacao import _fora_do_diff
from graphow.orquestrador.verificacao_do_marco import arquivos_da_entrega

from tests.orquestrador.apoio_git import criar_repositorio, git

DOCUMENTO: str = caminho_do_documento("soma")


@dataclass(frozen=True)
class _Configuracao:
    """O que os lugares leem da configuracao do Goal."""

    slug: str = "soma"
    base: str = "main"


@dataclass(frozen=True)
class _Contexto:
    """O que os lugares leem do contexto do Goal: o git da area e a configuracao."""

    git: GitDoGoal
    configuracao: _Configuracao = field(default_factory=_Configuracao)


@dataclass(frozen=True)
class _Estado:
    """O que os lugares leem do estado do Goal: sem plano nem fatia, e sem teste de aceite."""

    configuracao: _Configuracao = field(default_factory=_Configuracao)
    plano: None = None
    fatias: tuple[()] = ()

    def arquivos_protegidos(self) -> tuple[str, ...]:
        """Sem teste de aceite."""
        return ()


def _commitar(area: Path, arquivo: str, conteudo: str) -> str:
    """Grava o arquivo, commita so ele e devolve o hash do commit."""
    (area / arquivo).parent.mkdir(parents=True, exist_ok=True)
    (area / arquivo).write_text(conteudo, encoding="utf-8", newline="\n")
    git(area, "add", "--", arquivo)
    git(area, "commit", "-q", "-m", f"muda {arquivo}")
    return git(area, "rev-parse", "HEAD").strip()


def _area_com_o_conhecimento_na_ponta(tmp_path: Path) -> tuple[Path, str, str, str]:
    """Uma area com o codigo, o documento do Goal e, por ultimo, o arquivo de conhecimento: (area, base, codigo, ponta)."""
    area = criar_repositorio(tmp_path / "area", {"soma.py": "def somar(a, b):\n    return a - b\n"})
    base = git(area, "rev-parse", "HEAD").strip()
    codigo = _commitar(area, "soma.py", "def somar(a, b):\n    return a + b\n")
    _commitar(area, DOCUMENTO, "# Goal\n")
    ponta = _commitar(area, CAMINHO_DO_ARQUIVO, "# Conhecimento\n")
    return area, base, codigo, ponta


def test_a_lista_do_fora_do_codigo_tem_o_documento_e_o_arquivo_de_conhecimento_nominal() -> None:
    """A lista que todo lugar le: o documento do Goal e o arquivo de conhecimento."""
    assert fora_do_codigo("soma") == (DOCUMENTO, CAMINHO_DO_ARQUIVO)


def test_o_git_do_goal_pula_o_arquivo_de_conhecimento_ao_achar_o_commit_do_codigo_nominal(tmp_path: Path) -> None:
    """`GitDoGoal.commit_do_codigo`: o commit do codigo fica o da soma, e nao o que so levou o documento ou o conhecimento."""
    area, _, codigo, ponta = _area_com_o_conhecimento_na_ponta(tmp_path)

    assert GitDoGoal(area).commit_do_codigo(*fora_do_codigo("soma")) == codigo
    assert GitDoGoal(area).commit_do_codigo(DOCUMENTO) != codigo and GitDoGoal(area).head() == ponta


def test_o_contexto_do_laco_pula_o_arquivo_de_conhecimento_nominal(tmp_path: Path) -> None:
    """`ContextoDoGoal.commit_do_codigo`, de onde o laco grava a ponta que o kernel compara."""
    area, _, codigo, _ = _area_com_o_conhecimento_na_ponta(tmp_path)

    assert ContextoDoGoal.commit_do_codigo(cast(ContextoDoGoal, _Contexto(GitDoGoal(area)))) == codigo


def test_o_registro_do_rebase_pula_o_arquivo_de_conhecimento_nominal(tmp_path: Path) -> None:
    """`_codigo_em` do registro do rebase: o commit do codigo antes e depois do rebase ignora o arquivo."""
    area, _, codigo, ponta = _area_com_o_conhecimento_na_ponta(tmp_path)

    assert _codigo_em(GitDoGoal(area), ponta, fora_do_codigo("soma")) == codigo


def test_o_diff_das_correcoes_nao_traz_o_arquivo_de_conhecimento_nominal(tmp_path: Path) -> None:
    """`diff_das_correcoes`: o que so mudou o documento e o conhecimento nao chega ao verificador."""
    area, _, codigo, _ = _area_com_o_conhecimento_na_ponta(tmp_path)

    assert diff_das_correcoes(GitDoGoal(area), codigo, "soma") == ""


def test_a_fatia_de_conflito_nao_mira_o_arquivo_de_conhecimento_nominal(tmp_path: Path) -> None:
    """`_alvo_sem_conflito`: dos arquivos do Goal, nem o documento nem o conhecimento viram alvo da fatia."""
    area, base, codigo, ponta = _area_com_o_conhecimento_na_ponta(tmp_path)
    contexto = cast(ContextoDoGoal, _Contexto(GitDoGoal(area)))

    alvo = _alvo_sem_conflito(contexto, cast(EstadoDoGoal, _Estado()), ConflitoNoRebase(base, base, ponta, ()), vermelho=None)

    assert alvo == ("soma.py",) and codigo != ponta


def test_o_tipo_da_verificacao_nao_conta_o_arquivo_de_conhecimento_no_diff_nominal() -> None:
    """`_fora_do_diff`: o documento e o conhecimento nao contam como arquivo que as correcoes mudaram."""
    assert _fora_do_diff(cast(EstadoDoGoal, _Estado())) == frozenset(fora_do_codigo("soma"))


def test_a_entrega_da_verificacao_nao_lista_o_arquivo_de_conhecimento_nominal(tmp_path: Path) -> None:
    """`arquivos_da_entrega`: o que a Evidence da verificacao afirma que a entrega mudou nao leva o documento nem o conhecimento."""
    area, base, _, ponta = _area_com_o_conhecimento_na_ponta(tmp_path)
    contexto = cast(ContextoDoGoal, _Contexto(GitDoGoal(area), _Configuracao(base=base)))

    assert arquivos_da_entrega(contexto, ponta) == ("soma.py",)
