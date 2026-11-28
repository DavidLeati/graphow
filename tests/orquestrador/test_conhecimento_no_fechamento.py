"""T5i: o orquestrador commita o arquivo de conhecimento na branch do Goal, antes da integracao ou da parada."""

from pathlib import Path

import pytest

from graphow.core.types import PapelAutor
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.notas.conhecimento import AVISO_DE_GERACAO, CAMINHO_DO_ARQUIVO
from graphow.orquestrador import verificacao_do_goal
from graphow.orquestrador.contexto_do_laco import ContextoDoGoal, MotivoDaParada, OpcoesDoLaco, Parada
from graphow.orquestrador.leitura_do_goal import ler_estado

from tests.orquestrador.apoio_das_propostas import APR_1, AUTONOMO, projeto_do_goal
from tests.orquestrador.apoio_git import git
from tests.orquestrador.apoio_laco import Bancada, ate_o_portao_aprovado, montar_bancada, roteiro_completo
from tests.orquestrador.test_base_que_andou import RAMO, _commit_do_humano
from tests.orquestrador.test_promocao_no_fechamento import PROPOSTAS, _roteiro_com_propostas

TRAILER: str = "Graphow-Conhecimento"


def _commits_do_conhecimento(repositorio: Path, ref: str) -> list[str]:
    """Os hashes dos commits da `ref` com o trailer do arquivo de conhecimento, do mais novo ao mais antigo."""
    saida = git(repositorio, "log", ref, f"--format=%H %(trailers:key={TRAILER},valueonly,separator=)").splitlines()
    return [linha.split()[0] for linha in saida if len(linha.split()) > 1]


def _arquivos_do_commit(repositorio: Path, commit: str) -> list[str]:
    """Os arquivos que o commit mudou."""
    return git(repositorio, "show", "--name-only", "--format=", commit).split()


def _papeis(bancada: Bancada) -> list[str]:
    """O papel de cada sessao que o falso recebeu, na ordem."""
    return [chamada["papel"] for chamada in bancada.chamadas()]


def _humano_promove(bancada: Bancada, id_aprendizado: str) -> None:
    """O dono promove o aprendizado ao Projeto do Goal, pela aresta `vale_para`, como na tela de Memoria."""
    destino = projeto_do_goal(bancada)
    aresta = {"id": f"vp-{id_aprendizado}", "origem_id": id_aprendizado, "destino_id": destino, "tipo": "vale_para"}
    recibo = bancada.kernel.submeter_patch(PropostaPatch.criar(DadosPropostaPatch(
        autor="david", papel=PapelAutor.HUMANO, operacoes=(ItemPatch(OperacaoPatch.ADD, f"/arestas/{aresta['id']}", aresta),),
        justificativa="promover")))
    assert recibo.sucesso, recibo.mensagem


def test_o_goal_autonomo_fecha_com_um_commit_do_conhecimento_com_o_que_ele_promove_nominal(tmp_path: Path) -> None:
    """T5i.1: a base tem um commit `Graphow-Conhecimento` so com o arquivo, que traz os aprendizados promovidos, e a
    verificacao final nao roda de novo depois dele."""
    bancada = montar_bancada(tmp_path, _roteiro_com_propostas())

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    (commit,) = _commits_do_conhecimento(bancada.repositorio, "main")
    assert _arquivos_do_commit(bancada.repositorio, commit) == [CAMINHO_DO_ARQUIVO]
    texto = git(bancada.repositorio, "show", f"main:{CAMINHO_DO_ARQUIVO}")
    assert all(proposta["afirmacao"] in texto for proposta in PROPOSTAS) and "Nenhum aprendizado" not in texto
    assert git(bancada.repositorio, "rev-parse", "main").strip() == commit
    estado = ler_estado(bancada.kernel.obter_view(), "goal-soma")
    assert estado is not None and estado.fechado and len(estado.verificacoes) == 1
    assert _papeis(bancada).count("verificador") == 1 and "conferencia" not in _papeis(bancada)


def test_o_supervisionado_para_na_ponta_com_o_commit_do_arquivo_e_o_merge_nao_commita_de_novo_nominal(tmp_path: Path) -> None:
    """T5i.2 e T5i.3: com um aprendizado ja promovido pelo dono, a parada da o hash da ponta com o commit do arquivo; rodar
    de novo, sem mudar o conteudo, nao commita; depois do merge, o fechamento tambem nao."""
    bancada = montar_bancada(tmp_path, _roteiro_com_propostas())
    orquestrador = ate_o_portao_aprovado(bancada)
    assert orquestrador.rodar("goal-soma", OpcoesDoLaco()).motivo == MotivoDaParada.PRONTO_PARA_INTEGRAR
    assert _commits_do_conhecimento(bancada.repositorio, RAMO) == []
    _humano_promove(bancada, APR_1)

    pronto = orquestrador.rodar("goal-soma", OpcoesDoLaco())

    ponta = git(bancada.repositorio, "rev-parse", RAMO).strip()
    assert pronto.motivo == MotivoDaParada.PRONTO_PARA_INTEGRAR and ponta[:12] in pronto.mensagem, pronto.mensagem
    assert _commits_do_conhecimento(bancada.repositorio, RAMO) == [ponta]
    assert PROPOSTAS[0]["afirmacao"] in git(bancada.repositorio, "show", f"{RAMO}:{CAMINHO_DO_ARQUIVO}")
    de_novo = orquestrador.rodar("goal-soma", OpcoesDoLaco())
    assert ponta[:12] in de_novo.mensagem and git(bancada.repositorio, "rev-parse", RAMO).strip() == ponta
    git(bancada.repositorio, "merge", "-q", "--ff-only", ponta)
    fechado = orquestrador.rodar("goal-soma", OpcoesDoLaco())
    assert fechado.fechou, fechado.mensagem
    assert _commits_do_conhecimento(bancada.repositorio, "main") == [ponta]
    assert git(bancada.repositorio, "rev-parse", "main").strip() == ponta


def test_sem_aprendizado_e_sem_arquivo_o_goal_fecha_sem_commit_do_conhecimento_nominal(tmp_path: Path) -> None:
    """T5i.3: sem nada a dizer e sem arquivo no repositorio, o laco nao cria um arquivo vazio."""
    bancada = montar_bancada(tmp_path, roteiro_completo())

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    assert _commits_do_conhecimento(bancada.repositorio, "main") == []
    assert CAMINHO_DO_ARQUIVO not in git(bancada.repositorio, "ls-tree", "-r", "--name-only", "main")


def test_o_repositorio_que_ignora_o_caminho_nao_recebe_o_commit_e_a_mensagem_diz_nominal(tmp_path: Path) -> None:
    """T5i.6: com o caminho no .gitignore, o Goal fecha sem commit do arquivo, e a mensagem do fechamento diz por que."""
    bancada = montar_bancada(tmp_path, _roteiro_com_propostas())
    _commit_do_humano(bancada.repositorio, ".gitignore", f"{CAMINHO_DO_ARQUIVO}\n")()

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    assert _commits_do_conhecimento(bancada.repositorio, "main") == []
    assert f"ignora {CAMINHO_DO_ARQUIVO}" in parada.mensagem and "nao o commitou" in parada.mensagem
    assert git(bancada.repositorio, "status", "--porcelain", "--untracked-files=all").strip() == ""


def test_o_supervisionado_num_repositorio_que_ignora_o_caminho_avisa_na_parada_nominal(tmp_path: Path) -> None:
    """T5i.6: a parada PRONTO_PARA_INTEGRAR tambem diz que o arquivo nao foi commitado."""
    bancada = montar_bancada(tmp_path, _roteiro_com_propostas())
    _commit_do_humano(bancada.repositorio, ".gitignore", f"{CAMINHO_DO_ARQUIVO}\n")()

    pronto = ate_o_portao_aprovado(bancada).rodar("goal-soma", OpcoesDoLaco())

    assert pronto.motivo == MotivoDaParada.PRONTO_PARA_INTEGRAR, pronto.mensagem
    assert f"ignora {CAMINHO_DO_ARQUIVO}" in pronto.mensagem
    assert _commits_do_conhecimento(bancada.repositorio, RAMO) == []


def test_a_base_que_anda_com_outro_arquivo_de_conhecimento_tira_o_commit_antes_do_rebase_nominal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """T5i.5: a base muda o `docs/conhecimento.md` depois do commit do orquestrador; o commit sai antes do rebase, a fatia de
    conflito nao e chamada, o arquivo e gerado de novo e o Goal fecha, sem outra verificacao."""
    bancada = montar_bancada(tmp_path, _roteiro_com_propostas())
    humano = _commit_do_humano(bancada.repositorio, CAMINHO_DO_ARQUIVO, f"{AVISO_DE_GERACAO}\n\n# escrito pelo humano na base\n")
    original, feitos = verificacao_do_goal._cancelado_depois_da_leitura, []

    def base_anda_antes_de_integrar(contexto: ContextoDoGoal) -> Parada | None:
        if not feitos:
            (bancada.repositorio / "docs").mkdir(exist_ok=True)
            feitos.append(humano())
        return original(contexto)

    monkeypatch.setattr(verificacao_do_goal, "_cancelado_depois_da_leitura", base_anda_antes_de_integrar)

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou and feitos, parada.mensagem
    assert "conflito" not in _papeis(bancada) and _papeis(bancada).count("verificador") == 1
    (commit,) = _commits_do_conhecimento(bancada.repositorio, f"{feitos[0]}..main")
    assert git(bancada.repositorio, "rev-parse", "main").strip() == commit
    texto = git(bancada.repositorio, "show", f"main:{CAMINHO_DO_ARQUIVO}")
    assert "escrito pelo humano" not in texto and all(proposta["afirmacao"] in texto for proposta in PROPOSTAS)
