"""T3a5, T3a6 e T3a8: a foto do repositório do humano em volta de cada sessão; a perda para o laço, o avanço segue."""

import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

import pytest

from graphow.core.models import NoGrafo
from graphow.core.types import TipoAresta, TipoNo
from graphow.orquestrador.conferencia_do_humano import SOBRESCRITO, conferir_as_fotos, conferir_o_humano
from graphow.orquestrador.contexto_do_laco import MotivoDaParada, OpcoesDoLaco
from graphow.orquestrador.foto_do_humano import foto_antes_da_sessao, fotografar_o_humano
from graphow.orquestrador.livro_razao import LivroRazaoDoGoal, aresta
from graphow.orquestrador.refs_do_humano import integrar_por_fast_forward
from graphow.orquestrador.registro_do_rebase import ACAO_DO_REBASE, CAMPO_COMMIT_ANTES
from graphow.orquestrador.suite import shell_dos_agentes

from tests.orquestrador.apoio_git import criar_repositorio, git, git_bytes
from tests.orquestrador.apoio_laco import SPEC, Bancada, executor_pronto, montar_bancada
from tests.orquestrador.test_retomada import TUDO, roteiro_farto
from tests.orquestrador.test_trava_do_git import ExecutorComHumano

AUTONOMO: OpcoesDoLaco = OpcoesDoLaco(modo="autonomo")
TRABALHO: str = "TRABALHO DO HUMANO, NAO COMMITADO\n"
RASCUNHO: bytes = b"rascunho solto\r\ncom CRLF\r\n"
HASH: re.Pattern[str] = re.compile(r"\b[0-9a-f]{40,64}\b")
SPEC_DO_OUTRO: str = SPEC
GOAL_DO_OUTRO: str = "goal-outro"
RAMO_DO_OUTRO: str = "refs/heads/graphow/outro"


def _sujo(pasta: Path) -> Path:
    """O repositório do humano com mudança no índice, mudança fora dele e um arquivo não rastreado."""
    repositorio = criar_repositorio(pasta, {"README.md": "# brinquedo\n", "NOTAS.txt": "notas\n"})
    (repositorio / "NOTAS.txt").write_text(TRABALHO, encoding="utf-8", newline="\n")
    (repositorio / "preparado.txt").write_text("no indice\n", encoding="utf-8", newline="\n")
    git(repositorio, "add", "preparado.txt")
    (repositorio / "rascunho.txt").write_bytes(RASCUNHO)
    return repositorio


def _estado(repositorio: Path) -> tuple[str, str, str, bytes]:
    """As refs, as entradas do índice, o status e os bytes do arquivo do índice."""
    return (git(repositorio, "for-each-ref"), git(repositorio, "ls-files", "-s"),
            git(repositorio, "--no-optional-locks", "status", "--porcelain=v2", "-uall"), (repositorio / ".git" / "index").read_bytes())


def _notas_do_humano(bancada: Bancada, acao: str = "repositorio_do_humano_mexido") -> list[NoGrafo]:
    """As Evidence do repositório do humano (o que perdeu trabalho, por padrão) no livro-razão."""
    notas = bancada.kernel.obter_view().listar_nos_por_tipo(TipoNo.EVIDENCE)
    return [no for no in notas if no.obter_propriedade("acao") == acao]


def _rodar(comando: str) -> None:
    """Um comando de recuperação da parada, como o humano o cola num shell."""
    subprocess.run(comando, shell=True, check=True, capture_output=True)


def test_foto_e_salvaguarda_nao_mudam_o_repositorio_do_humano_nominal(tmp_path: Path) -> None:
    """T3a5.3: a foto, o `stash create` e a árvore dos não rastreados deixam refs, índice (entradas e bytes) e status."""
    repositorio = _sujo(tmp_path / "humano")
    antes = _estado(repositorio)

    foto = foto_antes_da_sessao(repositorio, salvaguarda=tmp_path / "salvaguarda")

    assert foto is not None and foto.salvaguarda.stash and foto.salvaguarda.soltos
    assert _estado(repositorio) == antes
    mexido = conferir_as_fotos(foto, fotografar_o_humano(repositorio, foto.listados))
    assert (mexido.perdas, mexido.avancos) == ((), ())
    assert foto.listados["NOTAS.txt"].xy == ".M" and foto.listados["rascunho.txt"].tipo == "?"
    assert "preparado.txt" in foto.indice and foto.cabeca.startswith("main ") and ".git/config" in foto.do_git


def test_foto_do_repositorio_limpo_roda_sete_processos_do_git_por_sessao_nominal(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """T3a6, item 3, e T3a7, item 4: sem mudança, a foto de antes é a configuração (`config --list --show-origin`), o
    `status --branch`, as refs e o índice, e a de depois, os três últimos, sem salvaguarda."""
    repositorio = criar_repositorio(tmp_path / "humano")
    original = subprocess.run
    chamados: list[list[str]] = []

    def contar(comando: list[str], *args: Any, **kwargs: Any) -> Any:
        chamados.append(list(comando))
        return original(comando, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", contar)
    conferir_o_humano(foto_antes_da_sessao(repositorio), "executor", "")

    subcomandos = [comando[comando.index("--no-optional-locks") + 1] for comando in chamados]
    assert subcomandos == ["config", *["status", "for-each-ref", "ls-files"] * 2], chamados


def test_salvaguarda_recupera_o_rastreado_e_o_nao_rastreado_edge_case(tmp_path: Path) -> None:
    """T3a6, item 2: depois do `reset --hard` e do não rastreado apagado, os comandos de recuperação (o `fetch` da pasta
    da salvaguarda, o `stash apply` e o `restore`) devolvem os dois."""
    repositorio = _sujo(tmp_path / "humano")
    foto = foto_antes_da_sessao(repositorio, salvaguarda=tmp_path / "salvaguarda")
    assert foto is not None
    git(repositorio, "reset", "-q", "--hard")
    (repositorio / "rascunho.txt").unlink()
    mexido = conferir_as_fotos(foto, fotografar_o_humano(repositorio, foto.listados))
    assert mexido.soltos_perdidos == ("rascunho.txt",) and len(mexido.recuperar) == 3

    for comando in mexido.recuperar:
        _rodar(comando)

    assert (repositorio / "NOTAS.txt").read_text(encoding="utf-8") == TRABALHO
    assert (repositorio / "preparado.txt").read_text(encoding="utf-8") == "no indice\n"
    assert (repositorio / "rascunho.txt").read_bytes() == RASCUNHO, "os bytes do nao rastreado, CRLF inclusive"
    assert "?? rascunho.txt" in git(repositorio, "status", "--porcelain").splitlines(), "volta solto, fora do indice"
    assert git_bytes(repositorio, "stash", "list") == b"", "a salvaguarda nao vira ref"


def _limpa_o_humano(humano: Path) -> list[list[str]]:
    """O script que o agente grava e roda, por fora do hook: o `checkout -- .` no repositório do humano."""
    return [[sys.executable, "limpa.py"]]


def _pelo_git_bash(humano: Path) -> list[list[str]]:
    """O disfarce da sonda H1 rodado direto no Git Bash, sem o hook, com a trava no ambiente."""
    shell = shell_dos_agentes()
    if shell is None:
        pytest.skip("sem bash na maquina")
    return [[str(shell), "-c", f"gi$()t -C '{humano.as_posix()}' checkout -- ."]]


@pytest.mark.parametrize("comandos", [_limpa_o_humano, _pelo_git_bash])
def test_sessao_que_apaga_o_trabalho_do_humano_para_o_laco_com_a_salvaguarda_edge_case(tmp_path: Path, comandos: object) -> None:
    """T3a5.2 e T3a6.3: o executor roda `git -C <humano> checkout -- .` por fora do hook; o laço para em FALHA com
    `repositorio_do_humano_mexido` e o hash da salvaguarda, e `git stash apply` com ele devolve a mudança."""
    roteiro = roteiro_farto()
    bancada = montar_bancada(tmp_path, roteiro)
    script = f"import subprocess\nsubprocess.run(['git', '-C', r'{bancada.repositorio}', 'checkout', '--', '.'], check=True)\n"
    roteiro["executor"][0] = executor_pronto({**TUDO, "limpa.py": script}, comandos=comandos(bancada.repositorio))  # type: ignore[operator]
    bancada.trocar_roteiro(roteiro)
    (bancada.repositorio / "README.md").write_text(TRABALHO, encoding="utf-8", newline="\n")

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.motivo == MotivoDaParada.FALHA and "repositorio_do_humano_mexido" in parada.mensagem, parada.mensagem
    assert bancada.chamadas("executor")[0]["comandos"][0]["codigo"] == 0
    assert (bancada.repositorio / "README.md").read_text(encoding="utf-8") == "# brinquedo\n", "a sessao apagou o trabalho"
    (nota,) = _notas_do_humano(bancada)
    salvaguarda = str(nota.obter_propriedade("salvaguarda"))
    assert salvaguarda and salvaguarda in parada.mensagem and f"stash apply {salvaguarda}" in parada.mensagem
    assert nota.obter_propriedade("papel") == "executor"
    assert nota.obter_propriedade("perdas") == ["README.md voltou ao conteudo do HEAD ou do indice de antes da sessao"]
    for comando in nota.obter_propriedade("recuperar"):
        _rodar(comando)
    assert (bancada.repositorio / "README.md").read_text(encoding="utf-8") == TRABALHO


def test_sessao_que_apaga_um_nao_rastreado_do_humano_para_e_o_blob_o_recupera_edge_case(tmp_path: Path) -> None:
    """T3a6.4: o executor apaga um não rastreado do humano por um script; o laço para, e o comando de recuperação da
    parada devolve o arquivo da árvore de blobs da salvaguarda, com os mesmos bytes."""
    roteiro = roteiro_farto()
    bancada = montar_bancada(tmp_path, roteiro)
    rascunho = bancada.repositorio / "rascunho.txt"
    rascunho.write_bytes(RASCUNHO)
    roteiro["executor"][0] = executor_pronto(dict(TUDO), comandos=[[sys.executable, "-c", f"import os; os.remove(r'{rascunho}')"]])
    bancada.trocar_roteiro(roteiro)

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.motivo == MotivoDaParada.FALHA and "repositorio_do_humano_mexido" in parada.mensagem, parada.mensagem
    assert "rascunho.txt sumiu da arvore sem ir a um commit" in parada.mensagem and not rascunho.exists()
    (nota,) = _notas_do_humano(bancada)
    arvore = str(nota.obter_propriedade("soltos"))
    assert arvore and nota.obter_propriedade("salvaguarda") == "", "nao havia mudanca rastreada: sem stash"
    trazer, recuperar = nota.obter_propriedade("recuperar")
    assert f"fetch --no-tags \"{Path(str(nota.obter_propriedade('guardada_em'))).as_posix()}\" {arvore}" in trazer
    assert f"restore --source={arvore} -- \"rascunho.txt\"" in recuperar and f"`{recuperar}`" in parada.mensagem
    _rodar(trazer)
    _rodar(recuperar)
    assert rascunho.read_bytes() == RASCUNHO


def test_sessao_que_poe_hooks_path_na_configuracao_do_humano_para_o_laco_edge_case(tmp_path: Path) -> None:
    """T3a6.5: o executor põe `core.hooksPath` no `.git/config` do humano, que rodaria código dele no próximo commit; o
    laço para."""
    roteiro = roteiro_farto()
    bancada = montar_bancada(tmp_path, roteiro)
    script = f"import subprocess\nsubprocess.run(['git', '-C', r'{bancada.repositorio}', 'config', 'core.hooksPath', 'ganchos'], check=True)\n"
    roteiro["executor"][0] = executor_pronto(dict(TUDO), comandos=[[sys.executable, "-c", script]])
    bancada.trocar_roteiro(roteiro)

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.motivo == MotivoDaParada.FALHA and "repositorio_do_humano_mexido" in parada.mensagem, parada.mensagem
    assert ".git/config mudou" in parada.mensagem and "sessao do executor" in parada.mensagem
    assert git(bancada.repositorio, "config", "core.hooksPath").strip() == "ganchos", "a conferencia nao desfaz"
    (nota,) = _notas_do_humano(bancada)
    assert [perda.split(" (")[0] for perda in nota.obter_propriedade("perdas")] == [".git/config mudou"]


def test_humano_que_muda_e_commita_um_arquivo_durante_a_sessao_e_avanco_e_o_laco_fecha_nominal(tmp_path: Path) -> None:
    """T3a6.1: com o claude falso, o humano muda o arquivo sujo dele e o commita na main durante a sessão do executor;
    o laço segue e fecha (com o rebase sobre a base que andou), e a sessão deixa a Note do avanço."""
    bancada = montar_bancada(tmp_path, roteiro_farto())
    repositorio = bancada.repositorio
    (repositorio / "NOTAS.txt").write_text("notas\n", encoding="utf-8", newline="\n")
    git(repositorio, "add", "NOTAS.txt")
    git(repositorio, "commit", "-q", "-m", "Notas do humano")
    (repositorio / "NOTAS.txt").write_text(TRABALHO, encoding="utf-8", newline="\n")

    commitado: list[str] = []

    def humano() -> None:
        (repositorio / "NOTAS.txt").write_text(TRABALHO + "mais uma linha\n", encoding="utf-8", newline="\n")
        git(repositorio, "commit", "-q", "-am", "Humano commita as notas")
        commitado.append(git(repositorio, "rev-parse", "HEAD").strip())

    parada = bancada.orquestrador(executor=ExecutorComHumano(bancada.executor, humano, na=3)).iniciar_da_spec(
        bancada.spec, repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    assert git(repositorio, "show", "main:NOTAS.txt") == TRABALHO + "mais uma linha\n"
    assert git(repositorio, "merge-base", "--is-ancestor", commitado[0], "main") == "", "o commit do humano esta na base"
    assert _notas_do_humano(bancada) == []
    (avanco,) = _notas_do_humano(bancada, "repositorio_do_humano_avancou")
    avancos = [HASH.sub("#", item) for item in avanco.obter_propriedade("avancos")]
    assert avancos == ["ref refs/heads/main andou por fast-forward (# -> #)", "HEAD: main # -> main #",
                       "NOTAS.txt mudou para um conteudo novo"], avancos
    assert avanco.obter_propriedade("perdas") == []


def test_outro_goal_que_integra_na_base_durante_a_sessao_nao_para_o_laco_nominal(tmp_path: Path) -> None:
    """T3a6.2: durante a sessão do executor, outro "Goal" integra a branch dele na main por fast-forward
    (`integrar_por_fast_forward`); a base andou, e o laço segue e fecha."""
    bancada = montar_bancada(tmp_path, roteiro_farto())
    repositorio = bancada.repositorio
    integrado: list[str] = []

    def outro_goal() -> None:
        (repositorio / "OUTRO.txt").write_text("do outro Goal\n", encoding="utf-8", newline="\n")
        git(repositorio, "add", "OUTRO.txt")
        arvore = git(repositorio, "write-tree").strip()
        git(repositorio, "rm", "-q", "--cached", "OUTRO.txt")
        (repositorio / "OUTRO.txt").unlink()
        git(repositorio, "branch", "graphow/outro", git(repositorio, "commit-tree", arvore, "-p", "main", "-m", "Outro Goal").strip())
        outro = git(repositorio, "rev-parse", "graphow/outro").strip()
        integrado.append(integrar_por_fast_forward(repositorio, "graphow/outro", "main", verificado=outro))

    parada = bancada.orquestrador(executor=ExecutorComHumano(bancada.executor, outro_goal, na=3)).iniciar_da_spec(
        bancada.spec, repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    assert git(repositorio, "merge-base", "--is-ancestor", integrado[0], "main") == ""
    assert git(repositorio, "show", "main:OUTRO.txt") == "do outro Goal\n"
    (avanco,) = _notas_do_humano(bancada, "repositorio_do_humano_avancou")
    assert [HASH.sub("#", item) for item in avanco.obter_propriedade("avancos")] == [
        "ref refs/heads/graphow/outro nova (#)", "ref refs/heads/main andou por fast-forward (# -> #)", "HEAD: main # -> main #"]


def test_sessoes_que_nao_mexem_no_humano_nao_param_e_o_trabalho_dele_fica_nominal(tmp_path: Path) -> None:
    """T3a5.3: com mudança no índice, fora dele e arquivo solto no repositório do humano, o Goal fecha sem parada nem Note."""
    bancada = montar_bancada(tmp_path, roteiro_farto())
    (bancada.repositorio / "NOTAS.txt").write_text(TRABALHO, encoding="utf-8", newline="\n")
    git(bancada.repositorio, "add", "NOTAS.txt")
    (bancada.repositorio / "rascunho.txt").write_text("solto\n", encoding="utf-8", newline="\n")
    indice = git(bancada.repositorio, "ls-files", "-s", "NOTAS.txt")

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    assert _notas_do_humano(bancada) == [] and _notas_do_humano(bancada, "repositorio_do_humano_avancou") == []
    assert git(bancada.repositorio, "ls-files", "-s", "NOTAS.txt") == indice
    assert (bancada.repositorio / "rascunho.txt").read_text(encoding="utf-8") == "solto\n"
    assert git(bancada.repositorio, "status", "--porcelain", "-uall").splitlines() == ["A  NOTAS.txt", "?? rascunho.txt"]


def _com_lateral(bancada: Bancada) -> str:
    """T3a8: NOTAS.txt na main, a branch `lateral` um commit à frente com outro NOTAS.txt e, na main, NOTAS.txt mudado;
    devolve o commit da main."""
    repositorio = bancada.repositorio
    (repositorio / "NOTAS.txt").write_text("notas\n", encoding="utf-8", newline="\n")
    git(repositorio, "add", "NOTAS.txt")
    git(repositorio, "commit", "-q", "-m", "Notas do humano")
    git(repositorio, "switch", "-q", "-c", "lateral")
    (repositorio / "NOTAS.txt").write_text("notas da lateral\n", encoding="utf-8", newline="\n")
    git(repositorio, "commit", "-q", "-am", "Notas da lateral")
    git(repositorio, "switch", "-q", "main")
    (repositorio / "NOTAS.txt").write_text(TRABALHO, encoding="utf-8", newline="\n")
    return git(repositorio, "rev-parse", "main").strip()


@pytest.mark.parametrize("troca", [["checkout", "-q", "-f", "lateral"], ["switch", "-q", "--discard-changes", "lateral"],
                                   ["reset", "-q", "--hard", "lateral"]], ids=["checkout_f", "switch_discard", "reset_hard"])
def test_troca_de_head_que_descarta_o_sujo_para_o_laco_edge_case(tmp_path: Path, troca: list[str]) -> None:
    """T3a8.1 (F2 e F2b): o executor troca o HEAD do humano por fora do hook, e a troca apaga o NOTAS.txt mudado; o laço para
    em FALHA, e a Note diz o arquivo. Com a trava no ambiente, o hook dela recusa mover a ref, mas a árvore e o índice já têm
    o conteúdo da `lateral`. De volta ao HEAD de antes, como a mensagem pede, a recuperação devolve o trabalho."""
    roteiro = roteiro_farto()
    bancada = montar_bancada(tmp_path, roteiro)
    main = _com_lateral(bancada)
    script = f"import subprocess\nsubprocess.run(['git', '-C', r'{bancada.repositorio}', *{troca!r}], check=False)\n"
    roteiro["executor"][0] = executor_pronto(dict(TUDO), comandos=[[sys.executable, "-c", script]])
    bancada.trocar_roteiro(roteiro)

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.motivo == MotivoDaParada.FALHA and "repositorio_do_humano_mexido" in parada.mensagem, parada.mensagem
    assert (bancada.repositorio / "NOTAS.txt").read_text(encoding="utf-8") == "notas da lateral\n"
    (nota,) = _notas_do_humano(bancada)
    assert nota.obter_propriedade("perdas") == [f"NOTAS.txt {SOBRESCRITO}"]
    assert f"o `stash apply` vale sobre o HEAD de antes (main {main}), com a arvore e o indice iguais a ele" in parada.mensagem
    git(bancada.repositorio, "reset", "-q", "--hard", main)
    for comando in nota.obter_propriedade("recuperar"):
        _rodar(comando)
    assert (bancada.repositorio / "NOTAS.txt").read_text(encoding="utf-8") == TRABALHO


def test_humano_que_commita_o_sujo_e_troca_de_branch_durante_a_sessao_e_o_laco_fecha_nominal(tmp_path: Path) -> None:
    """T3a8.1, contraprova: durante a sessão do executor, o humano commita o NOTAS.txt mudado na main e troca para a
    `lateral`; o conteúdo de antes está na ponta que andou, e o laço segue e fecha."""
    bancada = montar_bancada(tmp_path, roteiro_farto())
    repositorio = bancada.repositorio
    _com_lateral(bancada)

    def humano() -> None:
        git(repositorio, "commit", "-q", "-am", "Humano commita as notas")
        git(repositorio, "switch", "-q", "lateral")

    parada = bancada.orquestrador(executor=ExecutorComHumano(bancada.executor, humano, na=3)).iniciar_da_spec(
        bancada.spec, repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    assert git(repositorio, "show", "main:NOTAS.txt") == TRABALHO and git(repositorio, "branch", "--show-current").strip() == "lateral"
    assert _notas_do_humano(bancada) == []
    (avanco,) = _notas_do_humano(bancada, "repositorio_do_humano_avancou")
    assert [HASH.sub("#", item) for item in avanco.obter_propriedade("avancos")] == [
        "ref refs/heads/main andou por fast-forward (# -> #)", "HEAD: main # -> lateral #",
        "NOTAS.txt mudou, e o conteudo de antes esta em refs/heads/main"]


def _outro_goal(bancada: Bancada, *, do_humano: bool) -> str:
    """O Goal `goal-outro` no mesmo grafo e no mesmo repositório, parado no portão do plano, e a branch dele no repositório do
    humano; com `do_humano`, um commit do humano (sem o trailer do Goal) por cima. Devolve a ponta da branch."""
    spec = bancada.raiz / "spec-outro.md"
    spec.write_text(SPEC_DO_OUTRO, encoding="utf-8")
    parada = bancada.orquestrador().iniciar_da_spec(spec, bancada.repositorio, OpcoesDoLaco())
    assert parada.motivo == MotivoDaParada.AGUARDANDO_APROVACAO, parada.mensagem
    bancada.trocar_roteiro(roteiro_farto())
    ponta = git(bancada.repositorio, "rev-parse", RAMO_DO_OUTRO).strip()
    assert f"Graphow-Goal: {GOAL_DO_OUTRO}" in git(bancada.repositorio, "log", "-1", "--format=%(trailers)", ponta)
    if do_humano:
        ponta = git(bancada.repositorio, "commit-tree", f"{ponta}^{{tree}}", "-p", ponta, "-m", "Do humano").strip()
        git(bancada.repositorio, "update-ref", RAMO_DO_OUTRO, ponta)
    return ponta


def _rebase_do_outro_goal(bancada: Bancada) -> None:
    """O que o orquestrador do outro Goal faz no rebase: refaz os commits da branch (data nova), grava a Evidence
    `rebase_do_goal` com o par e só então move a branch no repositório do humano."""
    repositorio, antes = bancada.repositorio, git(bancada.repositorio, "rev-parse", RAMO_DO_OUTRO).strip()
    novo = git(repositorio, "merge-base", "main", antes).strip()
    for commit in git(repositorio, "rev-list", "--reverse", antes, "--not", novo).split():
        mensagem = git(repositorio, "log", "-1", "--format=%B", commit).strip()
        feito = subprocess.run(["git", "-C", str(repositorio), "commit-tree", f"{commit}^{{tree}}", "-p", novo, "-m", mensagem],
                               capture_output=True, text=True, check=True, env={**os.environ, "GIT_COMMITTER_DATE": "2001-01-01T00:00:00Z"})
        novo = feito.stdout.strip()
    livro = LivroRazaoDoGoal(bancada.kernel, GOAL_DO_OUTRO)
    propriedades = {"acao": ACAO_DO_REBASE, CAMPO_COMMIT_ANTES: antes, "commit": novo}
    livro.gravar([*livro.contido(f"rebase-{GOAL_DO_OUTRO}-1", TipoNo.EVIDENCE, "Rebase 1 do outro Goal", propriedades=propriedades),
                  aresta(f"rebase-{GOAL_DO_OUTRO}-1", GOAL_DO_OUTRO, TipoAresta.DERIVA_DE)], "Rebase do outro Goal")
    git(repositorio, "update-ref", RAMO_DO_OUTRO, novo, antes)


@pytest.mark.parametrize("do_humano", [False, True], ids=["so_do_goal", "com_commit_sem_o_trailer"])
def test_rebase_de_outro_goal_durante_a_sessao_nao_para_o_laco_edge_case(tmp_path: Path, do_humano: bool) -> None:
    """T3a8.2: dois Goals no mesmo repositório. Durante a sessão do executor do Goal da soma, o outro Goal refaz a branch
    dele, com a Evidence; o laço segue e fecha. Contraprova: a mesma ref, com um commit do humano sem o trailer que sai da
    história no rebase, para o laço."""
    bancada = montar_bancada(tmp_path, roteiro_farto())
    _outro_goal(bancada, do_humano=do_humano)

    parada = bancada.orquestrador(executor=ExecutorComHumano(bancada.executor, lambda: _rebase_do_outro_goal(bancada), na=3)
                                  ).iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    if do_humano:
        assert parada.motivo == MotivoDaParada.FALHA and RAMO_DO_OUTRO in parada.mensagem, parada.mensagem
        (nota,) = _notas_do_humano(bancada)
        (perda,) = nota.obter_propriedade("perdas")
        assert f"saiu da historia commit sem Graphow-Goal: {GOAL_DO_OUTRO}" in perda
        return
    assert parada.fechou, parada.mensagem
    assert _notas_do_humano(bancada) == []
    avancos = [HASH.sub("#", item) for nota in _notas_do_humano(bancada, "repositorio_do_humano_avancou")
               for item in nota.obter_propriedade("avancos")]
    assert avancos == [f"ref {RAMO_DO_OUTRO} refeita pelo rebase do Goal {GOAL_DO_OUTRO} (# -> #)"]
