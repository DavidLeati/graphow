"""T5i: dois commits de conhecimento empilhados saem juntos antes do rebase (revisao em contexto novo)."""

from pathlib import Path

from graphow.notas.conhecimento import AVISO_DE_GERACAO, CAMINHO_DO_ARQUIVO
from graphow.orquestrador.contexto_do_laco import MotivoDaParada, OpcoesDoLaco

from tests.orquestrador.apoio_das_propostas import APR_1, APR_2
from tests.orquestrador.apoio_git import git
from tests.orquestrador.apoio_laco import ate_o_portao_aprovado, montar_bancada
from tests.orquestrador.test_base_que_andou import RAMO, _commit_do_humano
from tests.orquestrador.test_conhecimento_no_fechamento import PROPOSTAS, _commits_do_conhecimento, _humano_promove, _papeis
from tests.orquestrador.test_promocao_no_fechamento import _roteiro_com_propostas


def test_dois_commits_de_conhecimento_empilhados_saem_antes_do_rebase_e_o_arquivo_nao_conflita_nominal(tmp_path: Path) -> None:
    """O dono promove um aprendizado e roda, promove outro e roda: dois commits do arquivo no topo. A base muda o mesmo
    arquivo: os dois saem antes do rebase, nao ha conflito, e o arquivo e gerado de novo, num commit so, com os dois."""
    bancada = montar_bancada(tmp_path, _roteiro_com_propostas())
    orquestrador = ate_o_portao_aprovado(bancada)
    orquestrador.rodar("goal-soma", OpcoesDoLaco())
    _humano_promove(bancada, APR_1)
    orquestrador.rodar("goal-soma", OpcoesDoLaco())
    _humano_promove(bancada, APR_2)
    orquestrador.rodar("goal-soma", OpcoesDoLaco())
    assert len(_commits_do_conhecimento(bancada.repositorio, RAMO)) == 2
    (bancada.repositorio / "docs").mkdir(exist_ok=True)
    _commit_do_humano(bancada.repositorio, CAMINHO_DO_ARQUIVO, f"{AVISO_DE_GERACAO}\n\n# escrito pelo humano na base\n")()

    parada = orquestrador.rodar("goal-soma", OpcoesDoLaco())

    assert parada.motivo == MotivoDaParada.PRONTO_PARA_INTEGRAR, parada.mensagem
    assert "conflito" not in _papeis(bancada)
    assert len(_commits_do_conhecimento(bancada.repositorio, RAMO)) == 1
    texto = git(bancada.repositorio, "show", f"{RAMO}:{CAMINHO_DO_ARQUIVO}")
    assert "escrito pelo humano" not in texto and all(proposta["afirmacao"] in texto for proposta in PROPOSTAS[:2])
