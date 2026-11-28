"""T5o2.1: o `docs/conhecimento.md` que ja existia sem o cabecalho de geracao nao e do graphow, e o laco nao o sobrescreve."""

from pathlib import Path

from graphow.notas.conhecimento import AVISO_DE_GERACAO, CAMINHO_DO_ARQUIVO
from graphow.orquestrador.contexto_do_laco import MotivoDaParada, OpcoesDoLaco

from tests.orquestrador.apoio_das_propostas import APR_1, AUTONOMO
from tests.orquestrador.apoio_git import git
from tests.orquestrador.apoio_laco import ate_o_portao_aprovado, montar_bancada
from tests.orquestrador.test_base_que_andou import RAMO, _commit_do_humano
from tests.orquestrador.test_conhecimento_no_fechamento import PROPOSTAS, _commits_do_conhecimento, _humano_promove
from tests.orquestrador.test_promocao_no_fechamento import _roteiro_com_propostas

DO_HUMANO: str = "# Conhecimento do time\n\nEscrito por gente, sem o cabecalho de geracao.\n"


def _humano_ja_tinha_o_arquivo(repositorio: Path, texto: str) -> None:
    """O humano commita o `docs/conhecimento.md` na main antes de o Goal comecar."""
    (repositorio / "docs").mkdir(exist_ok=True)
    _commit_do_humano(repositorio, CAMINHO_DO_ARQUIVO, texto)()


def test_o_arquivo_sem_cabecalho_sobrevive_ao_fechamento_autonomo_e_o_aviso_sai_nominal(tmp_path: Path) -> None:
    """T5o2.1: o Goal fecha sem commit do arquivo, o texto do humano segue na base, e a mensagem do fechamento avisa."""
    bancada = montar_bancada(tmp_path, _roteiro_com_propostas())
    _humano_ja_tinha_o_arquivo(bancada.repositorio, DO_HUMANO)

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    assert _commits_do_conhecimento(bancada.repositorio, "main") == []
    assert git(bancada.repositorio, "show", f"main:{CAMINHO_DO_ARQUIVO}").replace("\r\n", "\n") == DO_HUMANO
    assert f"{CAMINHO_DO_ARQUIVO} nao e do graphow" in parada.mensagem and "nao o regravou" in parada.mensagem
    assert git(bancada.repositorio, "status", "--porcelain", "--untracked-files=all").strip() == ""


def test_o_supervisionado_tambem_nao_regrava_o_arquivo_sem_cabecalho_e_avisa_na_parada_nominal(tmp_path: Path) -> None:
    """T5o2.1: a parada PRONTO_PARA_INTEGRAR, com um aprendizado ja promovido, deixa o arquivo como esta e avisa."""
    bancada = montar_bancada(tmp_path, _roteiro_com_propostas())
    _humano_ja_tinha_o_arquivo(bancada.repositorio, DO_HUMANO)
    orquestrador = ate_o_portao_aprovado(bancada)
    orquestrador.rodar("goal-soma", OpcoesDoLaco())
    _humano_promove(bancada, APR_1)

    pronto = orquestrador.rodar("goal-soma", OpcoesDoLaco())

    assert pronto.motivo == MotivoDaParada.PRONTO_PARA_INTEGRAR, pronto.mensagem
    assert f"{CAMINHO_DO_ARQUIVO} nao e do graphow" in pronto.mensagem
    assert _commits_do_conhecimento(bancada.repositorio, RAMO) == []
    assert git(bancada.repositorio, "show", f"{RAMO}:{CAMINHO_DO_ARQUIVO}").replace("\r\n", "\n") == DO_HUMANO


def test_o_arquivo_gerado_que_o_humano_editou_a_mao_continua_sendo_regenerado_nominal(tmp_path: Path) -> None:
    """T5o2.1: com o cabecalho de geracao o arquivo e projecao: a edicao a mao some, e o commit do arquivo sai."""
    bancada = montar_bancada(tmp_path, _roteiro_com_propostas())
    _humano_ja_tinha_o_arquivo(bancada.repositorio, f"{AVISO_DE_GERACAO}\n\nEditado a mao.\n")

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    assert len(_commits_do_conhecimento(bancada.repositorio, "main")) == 1 and "nao e do graphow" not in parada.mensagem
    texto = git(bancada.repositorio, "show", f"main:{CAMINHO_DO_ARQUIVO}")
    assert "Editado a mao" not in texto and all(proposta["afirmacao"] in texto for proposta in PROPOSTAS)
