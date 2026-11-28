"""O git do Goal: a área de trabalho numa branch própria e o commit de cada fatia.

O trabalho do Goal acontece num clone local só dele, na branch do Goal: um
`git clone --local` do repositório do humano, sem remoto, só com a branch do
Goal e a base, sem tags, de modo que o agente não enxerga ref, configuração nem
hook do humano. A base vem ao clone a cada chamada, puxada do repositório do
humano, para que `base..HEAD` diga os commits do Goal. Um worktree dividiria tudo isso com o repositório dele, e o que o
agente fizesse ali (ou o que o humano fizesse durante a sessão) se misturaria.
Os objetos vêm por hardlink quando a pasta está no mesmo disco, sem
alternates que apontem o repositório.

Quem commita é o orquestrador, no clone, depois de rodar a suíte; o executor
não escreve no git. A branch do Goal no repositório do humano é só do
orquestrador: ele a cria e a avança puxando do clone (`git fetch <clone>`,
rodado no repositório do humano), sem forçar, depois de cada commit dele e no
começo de cada chamada. A integração na base continua por fast-forward no
repositório do humano (orquestrador/refs_do_humano.py). A trava que impede o
agente de escrever no git e a restauração do clone depois de cada sessão moram em orquestrador/trava_do_git.py;
aqui fica o git do próprio orquestrador, que roda sem a trava e sem o programa que uma configuração plantada
aponte (`SEM_CODIGO_PLANTADO`, os hooks numa pasta vazia nova a cada comando).
"""

from collections.abc import Callable
from dataclasses import dataclass
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
from typing import Any

from graphow.core.exceptions import GraphowError

EXECUTAVEL_DO_GIT: str = "git"
VARIAVEIS_DE_OUTRO_REPOSITORIO: frozenset[str] = frozenset({"GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"})
# Os trailers dos commits do orquestrador: o Goal em todos e, no da fatia, a Task (a retomada acha a
# fatia por ele, e a branch que já existe é conferida por eles); o commit que pode deixar a suíte vermelha
# leva `Graphow-Aceite: vermelho`, que a medida `historico` da bancada conta como vermelho esperado.
TRAILER_DO_GOAL: str = "Graphow-Goal"
TRAILER_DA_TASK: str = "Graphow-Task"
TRAILER_DO_ACEITE: str = "Graphow-Aceite"
ACEITE_VERMELHO: str = "vermelho"
# A configuração do repositório do humano que o clone leva: quem assina os
# commits e como o fim de linha vira arquivo, para o clone commitar o que o
# checkout dele commitaria. O resto (remotos, hooks, includes) fica de fora.
CHAVES_COPIADAS_PARA_O_CLONE: tuple[str, ...] = ("user.name", "user.email", "core.autocrlf", "core.eol", "core.safecrlf")
REMOTO_DO_CLONE: str = "origin"
IDENTIDADE_DE_RESERVA: tuple[str, ...] = ("-c", "user.name=graphow orquestrar", "-c", "user.email=orquestrador@graphow.invalid")
LIMITE_DO_RESUMO_DO_DIFF: int = 4000
# Sem isto o git cita o nome com acento (`relatório.md` sai `"relat\303\263rio.md"`): todo comando que lista caminhos o leva.
SEM_ASPAS: tuple[str, ...] = ("-c", "core.quotepath=false")
# Todo git do orquestrador, no clone e no humano, vai sem o fsmonitor e sem assinar nem conferir assinatura (o
# `gpg.program`), e com o `core.hooksPath` numa pasta vazia: a sessão que planta isso na global, no `.git/config` ou nos
# hooks do clone não roda nada pelo git dele. O que o `-c` não desliga (filtro, driver de diff, `insteadOf`): notas T3a10.
SEM_CODIGO_PLANTADO: tuple[str, ...] = ("-c", "core.fsmonitor=false", "-c", "commit.gpgSign=false", "-c", "log.showSignature=false",
                                        "-c", "merge.verifySignatures=false")
CHAVE_DOS_HOOKS: str = "core.hooksPath"


class FalhaDoGitDoGoal(GraphowError):
    """O git recusou o que o orquestrador pediu; o contexto traz o comando e a saída de erro."""


@dataclass(frozen=True)
class SaidaDoGit:
    """O código de saída e as duas saídas de um comando do git."""

    codigo: int
    saida: str
    erro: str


@dataclass(frozen=True)
class GitDoGoal:
    """Roda o git numa pasta (o repositório do humano ou a área do Goal), sem a trava do agente."""

    pasta: Path

    def tentar(self, *argumentos: str) -> SaidaDoGit:
        """O comando, sem recusar quando o git sai com erro."""
        codigo, saida, erro = self._executar(argumentos)
        return SaidaDoGit(codigo, _texto_do_git(saida), _texto_do_git(erro))

    def bytes_de(self, *argumentos: str) -> bytes:
        """A saída padrão em bytes, sem decodificar; recusa quando o git falha.

        É assim que o .patch de uma entrega se guarda: lido como texto, o
        arquivo em ANSI virava o caractere de substituição e o CRLF virava LF,
        o `git apply` passava e o arquivo corrompido ia ao commit.
        """
        codigo, saida, erro = self._executar(argumentos)
        if codigo != 0:
            raise FalhaDoGitDoGoal("git recusou o comando", {"comando": " ".join(argumentos), "pasta": str(self.pasta),
                                                             "erro": erro.decode("utf-8", errors="replace").strip()})
        return saida

    def _executar(self, argumentos: tuple[str, ...]) -> tuple[int, bytes, bytes]:
        """O git na pasta, sem código plantado e sem as variáveis que apontariam outro repositório; o código e as duas saídas
        em bytes."""
        ambiente = {nome: valor for nome, valor in os.environ.items() if nome.upper() not in VARIAVEIS_DE_OUTRO_REPOSITORIO}
        with tempfile.TemporaryDirectory(prefix="graphow-ganchos-") as vazia:
            comando = [EXECUTAVEL_DO_GIT, "-C", str(self.pasta), *SEM_CODIGO_PLANTADO, "-c", f"{CHAVE_DOS_HOOKS}={vazia}", *argumentos]
            try:
                feito = subprocess.run(comando, capture_output=True, check=False, env=ambiente)
            except OSError as erro:
                raise FalhaDoGitDoGoal("git indisponivel", {"erro": str(erro)}) from erro
        return feito.returncode, feito.stdout, feito.stderr

    def rodar(self, *argumentos: str) -> str:
        """A saída padrão; recusa com a saída de erro quando o git falha."""
        feito = self.tentar(*argumentos)
        if feito.codigo != 0:
            raise FalhaDoGitDoGoal(
                "git recusou o comando", {"comando": " ".join(argumentos), "pasta": str(self.pasta), "erro": feito.erro.strip()}
            )
        return feito.saida

    def head(self) -> str:
        """O commit em que a pasta está."""
        return self.rodar("rev-parse", "HEAD").strip()

    def ramo_atual(self) -> str:
        """A branch do HEAD; vazio com o HEAD destacado."""
        return self.rodar("branch", "--show-current").strip()

    def ramo_existe(self, ramo: str) -> bool:
        """A branch local existe."""
        return self.tentar("rev-parse", "--verify", "--quiet", f"refs/heads/{ramo}").codigo == 0

    def mudancas(self, *caminhos: str) -> tuple[str, ...]:
        """As linhas do `status --porcelain` (só dos caminhos, quando dados): o que está fora de commit, ignorados de fora."""
        return tuple(linha for linha in self.rodar("status", "--porcelain", "--", *caminhos).splitlines() if linha.strip())

    def caminhos_mudados(self) -> tuple[str, ...]:
        """Cada arquivo criado, mudado, apagado ou renomeado fora de commit (as duas pontas do renomeado), um por um."""
        linhas = self.rodar(*SEM_ASPAS, "status", "--porcelain", "--untracked-files=all").splitlines()
        caminhos = (parte.strip().strip('"') for linha in linhas if len(linha) > 3 for parte in linha[3:].split(" -> "))
        return tuple(dict.fromkeys(caminho for caminho in caminhos if caminho))

    def e_ancestral(self, antes: str, depois: str) -> bool:
        """`antes` está na história de `depois` (ou é ele)."""
        return self.tentar("merge-base", "--is-ancestor", antes, depois).codigo == 0

    def resumo_do_diff(self, antes: str, depois: str) -> str:
        """O `diff --stat` entre os dois commits, cortado para caber no briefing."""
        return self.rodar(*SEM_ASPAS, "diff", "--stat", antes, depois).strip()[:LIMITE_DO_RESUMO_DO_DIFF]

    def commit_do_codigo(self, *fora: str) -> str:
        """O último commit, a partir do HEAD, que mudou algo além dos arquivos dados; o HEAD quando não há."""
        saida = self.rodar("log", "-1", "--format=%H", "HEAD", "--", ".", *(f":(exclude){caminho}" for caminho in fora))
        return saida.strip() or self.head()

    def commits_desde(self, base: str) -> tuple[str, ...]:
        """Hash curto e assunto de cada commit da branch desde a base, do mais antigo ao mais novo."""
        saida = self.rodar("log", "--reverse", "--format=%h %s", f"{base}..HEAD")
        return tuple(linha for linha in saida.splitlines() if linha.strip())


def raiz_do_repositorio(pasta: Path) -> Path:
    """A raiz do repositório git que contém a pasta."""
    return Path(GitDoGoal(pasta).rodar("rev-parse", "--show-toplevel").strip())


@dataclass(frozen=True)
class AreaDoGoal:
    """Onde o trabalho do Goal acontece: o repositório do humano, o clone do Goal, a branch e a base."""

    repositorio: Path
    pasta: Path
    ramo: str
    base: str


def preparar_area(area: AreaDoGoal) -> None:
    """O clone do Goal na branch dele, e a branch do Goal no repositório do humano no commit do clone.

    O clone que já existe é reaproveitado; a área de uma versão anterior, que
    era um worktree do repositório do humano, sai e dá lugar ao clone.
    """
    if (area.pasta / ".git").is_file():
        _tirar_worktree_antigo(area)
    if (area.pasta / ".git").is_dir():
        if GitDoGoal(area.pasta).ramo_atual() != area.ramo:
            raise FalhaDoGitDoGoal("a area do Goal esta em outra branch", {"area": str(area.pasta), "ramo": area.ramo})
    else:
        _clonar(area)
    GitDoGoal(area.pasta).rodar(
        "fetch", "-q", "--no-tags", str(area.repositorio), f"+refs/heads/{area.base}:refs/heads/{area.base}"
    )
    limpar_rastros_do_clone(area.pasta)
    sincronizar_ramo(area)


def _clonar(area: AreaDoGoal) -> None:
    """O clone local da branch do Goal (ou da base, quando ela ainda não existe), sem remoto, tag, reflog nem hook."""
    repositorio = GitDoGoal(area.repositorio)
    if area.pasta.exists() and any(area.pasta.iterdir()):
        raise FalhaDoGitDoGoal("a pasta da area ja existe e nao e um clone do Goal", {"area": str(area.pasta)})
    inicio = area.ramo if repositorio.ramo_existe(area.ramo) else area.base
    area.pasta.parent.mkdir(parents=True, exist_ok=True)
    repositorio.rodar(
        "clone", "-q", "--local", "--no-checkout", "--single-branch", "--no-tags", "--branch", inicio,
        str(area.repositorio), str(area.pasta),
    )
    clone = GitDoGoal(area.pasta)
    if inicio != area.ramo:
        clone.rodar("branch", area.ramo, inicio)
        clone.rodar("symbolic-ref", "HEAD", f"refs/heads/{area.ramo}")
    clone.rodar("remote", "remove", REMOTO_DO_CLONE)
    for chave in CHAVES_COPIADAS_PARA_O_CLONE:
        valor = repositorio.tentar("config", "--get", chave)
        if valor.codigo == 0 and valor.saida.strip():
            clone.rodar("config", chave, valor.saida.strip())
    clone.rodar("reset", "-q", "--hard", "HEAD")


def limpar_rastros_do_clone(pasta: Path) -> None:
    """Tira do clone o reflog (que diz de onde ele veio) e os hooks: nada ali roda nos commits do orquestrador."""
    git_do_clone = pasta / ".git"
    _apagar_arvore(git_do_clone / "logs")
    _apagar_arvore(git_do_clone / "hooks")
    (git_do_clone / "hooks").mkdir(exist_ok=True)


def _tirar_worktree_antigo(area: AreaDoGoal) -> None:
    """A área que era worktree do repositório do humano sai; a branch do Goal fica nele, e o clone parte dela."""
    if GitDoGoal(area.repositorio).tentar("worktree", "remove", "--force", str(area.pasta)).codigo != 0:
        _apagar_arvore(area.pasta)
    GitDoGoal(area.repositorio).tentar("worktree", "prune")


def sincronizar_ramo(area: AreaDoGoal) -> None:
    """A branch do Goal no repositório do humano vai ao commit do clone, puxada dele, só por fast-forward.

    A branch que andou no repositório do humano fora do orquestrador não é
    sobrescrita: a chamada para dizendo isso.
    """
    repositorio = GitDoGoal(area.repositorio)
    destino = f"refs/heads/{area.ramo}"
    head = GitDoGoal(area.pasta).rodar("rev-parse", destino).strip()
    if repositorio.ramo_existe(area.ramo):
        atual = repositorio.rodar("rev-parse", destino).strip()
        if atual == head:
            return
        if not GitDoGoal(area.pasta).e_ancestral(atual, head):
            raise FalhaDoGitDoGoal(
                "a branch do Goal andou no repositorio fora do orquestrador: ela nao e sobrescrita",
                {"ramo": area.ramo, "no_repositorio": atual[:12], "no_clone": head[:12]},
            )
    repositorio.rodar("fetch", "-q", "--no-tags", str(area.pasta), f"{destino}:{destino}")


def mensagem_do_orquestrador(assunto: str, corpo: str, *, id_goal: str, id_task: str = "", aceite_vermelho: bool = False) -> str:
    """A mensagem do commit com os trailers do Goal, da Task (na fatia e no aceite) e do aceite vermelho, quando pedido."""
    trailers = [f"{TRAILER_DO_GOAL}: {id_goal}", *([f"{TRAILER_DA_TASK}: {id_task}"] if id_task else []),
                *([f"{TRAILER_DO_ACEITE}: {ACEITE_VERMELHO}"] if aceite_vermelho else [])]
    partes = [assunto.strip(), corpo.strip(), "\n".join(trailers)]
    return "\n\n".join(parte for parte in partes if parte)


def commitar(area: Path, mensagem: str, *, vazio_permitido: bool = False) -> str:
    """Tudo o que mudou na área num commit do orquestrador; devolve o hash.

    O commit vazio vale para a fatia que fechou sem mudar arquivo: cada fatia
    tem o seu commit, com os trailers que a retomada lê.
    """
    git = GitDoGoal(area)
    git.rodar("add", "-A")
    identidade = () if git.tentar("config", "user.email").saida.strip() else IDENTIDADE_DE_RESERVA
    git.rodar(*identidade, "commit", "-q", *(["--allow-empty"] if vazio_permitido else []), "-m", mensagem)
    return git.head()


@dataclass(frozen=True)
class CommitDoGit:
    """Um commit da branch: o hash, a mensagem inteira e as linhas que o git leu como trailers dela."""

    hash: str
    mensagem: str
    trailers: tuple[str, ...] = ()

    def tem_trailer(self, chave: str, valor: str) -> bool:
        """O git leu o trailer `chave: valor` no fim da mensagem (a chave sem caixa, como no git); a linha do corpo não conta."""
        return any(c.strip().lower() == chave.lower() and v.strip() == valor for c, _, v in (t.partition(":") for t in self.trailers))

    def valor_do_trailer(self, chave: str) -> str:
        """O valor do último trailer `chave` (a chave sem caixa); vazio sem ele."""
        valores = [v.strip() for c, _, v in (t.partition(":") for t in self.trailers) if c.strip().lower() == chave.lower()]
        return valores[-1] if valores else ""


def commits_entre(area: Path, antes: str, depois: str = "HEAD", *, primeiro_pai: bool = False) -> tuple[CommitDoGit, ...]:
    """Os commits de `antes..depois`, do mais novo ao mais antigo, com a mensagem e os trailers que o git leu nela.

    Os trailers vêm do git (`%(trailers:only,unfold)`), não de uma busca na
    mensagem: a linha `Graphow-Task: <outra>` no resumo do executor, que vai
    no corpo, não é trailer. Com `primeiro_pai`, só a linha da branch, sem o
    lado mesclado de um merge. O NUL separa os campos: o git não o aceita na mensagem.
    """
    linha = ("--first-parent",) if primeiro_pai else ()
    partes = GitDoGoal(area).rodar("log", "-z", *linha, "--format=%H%x00%(trailers:only,unfold)%x00%B", f"{antes}..{depois}").split("\0")
    return tuple(CommitDoGit(partes[i].strip(), partes[i + 2].strip(), tuple(t for t in partes[i + 1].splitlines() if t.strip()))
                 for i in range(0, len(partes) - 2, 3))


def commit_da_fatia(area: Path, id_task: str, base: str) -> CommitDoGit | None:
    """O commit mais novo da branch, desde a base, que o orquestrador fez para a fatia; None sem nenhum."""
    return next((commit for commit in commits_entre(area, base) if commit.tem_trailer(TRAILER_DA_TASK, id_task)), None)


def arquivos_do_commit(area: Path, hash_do_commit: str) -> tuple[str, ...]:
    """Os arquivos que o commit mudou, sem as aspas e os octais com que o git cita o nome com acento."""
    saida = GitDoGoal(area).rodar(*SEM_ASPAS, "show", "--name-only", "--format=", hash_do_commit)
    return tuple(linha for linha in saida.splitlines() if linha.strip())


def ultimo_commit_do_arquivo(area: Path, caminho: str) -> str:
    """O commit mais novo que tocou o arquivo; o HEAD quando nenhum tocou."""
    git = GitDoGoal(area)
    return git.rodar("log", "-1", "--format=%H", "--", caminho).strip() or git.head()


def _texto_do_git(bruto: bytes) -> str:
    """A saída do git como texto, como o modo texto do subprocess a dava: UTF-8, e toda quebra de linha como LF."""
    return bruto.decode("utf-8", errors="replace").replace("\r\n", "\n").replace("\r", "\n")


def guardar_patch(area: Path, arquivo_patch: Path) -> None:
    """O que está fora de commit, os arquivos novos inclusive, num .patch binário, byte a byte; a área fica como está, no índice.

    O .patch é `git diff --binary` gravado em bytes e se aplica com
    `git apply --binary`: nada nele passa por texto.
    """
    git = GitDoGoal(area)
    git.rodar("add", "-A")
    arquivo_patch.parent.mkdir(parents=True, exist_ok=True)
    arquivo_patch.write_bytes(git.bytes_de("diff", "--cached", "--binary", "HEAD"))


def descartar_mudancas(area: Path, arquivo_patch: Path) -> bool:
    """Guarda o que está fora de commit num .patch e volta a área ao HEAD; diz se havia o que guardar.

    Os arquivos ignorados (dependências instaladas, caches) ficam: não são do agente.
    """
    git = GitDoGoal(area)
    if not git.mudancas():
        return False
    guardar_patch(area, arquivo_patch)
    git.rodar("reset", "-q", "--hard", "HEAD")
    git.rodar("clean", "-q", "-fd")
    return True


def restaurar_head(area: Path, ramo: str, esperado: str) -> str:
    """Desfaz o que o agente fez no git: volta à branch e, com `reset --soft`, ao commit esperado.

    As mudanças do commit desfeito voltam à árvore, para o orquestrador
    commitá-las ele mesmo. Devolve o que foi desfeito; vazio quando nada.
    """
    git = GitDoGoal(area)
    feito: list[str] = []
    if git.ramo_atual() != ramo:
        git.rodar("symbolic-ref", "HEAD", f"refs/heads/{ramo}")
        feito.append(f"o agente trocou de branch; a area voltou para {ramo}")
    atual = git.head()
    if atual != esperado:
        git.rodar("reset", "-q", "--soft", esperado)
        feito.append(f"o agente commitou ({atual[:12]}); o commit foi desfeito com reset --soft")
    return "; ".join(feito)


def remover_area(area: Path) -> bool:
    """Apaga o clone do Goal depois da integração; a branch fica no repositório do humano. Diz se conseguiu."""
    try:
        _apagar_arvore(area)
    except OSError:
        return False
    return not area.exists()


def _apagar_arvore(pasta: Path) -> None:
    """A pasta inteira, inclusive os objetos que o git deixa somente leitura (no Windows, o rmtree recusa)."""
    if not pasta.exists():
        return
    chave = "onexc" if sys.version_info >= (3, 12) else "onerror"
    shutil.rmtree(pasta, **{chave: _liberar_e_repetir})


def _liberar_e_repetir(funcao: Callable[[str], Any], caminho: str, _erro: object) -> None:
    """Tira o somente leitura do arquivo que o rmtree não apagou e tenta de novo."""
    os.chmod(caminho, stat.S_IWRITE)
    funcao(caminho)

