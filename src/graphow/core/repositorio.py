"""Onde um caminho mora: a raiz do repositório git, a chave que a identifica e o nome da pasta.

O Projeto do grafo é o repositório, e o repositório é a raiz do git que contém
o caminho. Um worktree é a mesma base de código que o repositório principal:
o `.git` dele é um arquivo que aponta para o repositório principal, e é ele que
é seguido. Sem git nenhum, a própria pasta responde. A chave compara dois
caminhos que dizem o mesmo lugar (barras, letra da unidade, acento composto ou
decomposto, e no Windows a caixa), e o slug dá o pedaço do id que o nome da
pasta empresta.
"""

import os
from pathlib import Path
import re
import unicodedata

MARCADOR_DO_GIT: str = ".git"
PREFIXO_DO_GITDIR: str = "gitdir:"
PASTA_DE_WORKTREES: str = "worktrees"
NOME_DE_PROJETO_RESERVA: str = "projeto"
# A propriedade do Projeto que diz a raiz do repositório dele.
CAMPO_REPOSITORIO: str = "repositorio"
SLUG_RESERVA: str = "projeto"
_NAO_ALFANUMERICO: re.Pattern[str] = re.compile(r"[^a-z0-9]+")


def localizar_raiz_do_repositorio(caminho: Path) -> Path:
    """A raiz do repositório que contém o caminho; sem git, o próprio caminho.

    Num worktree, a raiz devolvida é a do repositório principal.
    """
    absoluto = caminho.expanduser().resolve()
    for candidato in (absoluto, *absoluto.parents):
        marcador = candidato / MARCADOR_DO_GIT
        if marcador.is_dir():
            return candidato
        if marcador.is_file():
            return _raiz_principal_do_worktree(marcador) or candidato
    return absoluto


def nome_da_raiz(raiz: Path) -> str:
    """O nome da pasta da raiz, que é o nome natural do projeto."""
    return raiz.name or NOME_DE_PROJETO_RESERVA


def texto_da_raiz(raiz: Path) -> str:
    """A raiz como se grava: absoluta, com barras para a frente e o acento composto."""
    return unicodedata.normalize("NFC", raiz.expanduser().resolve().as_posix())


def chave_do_caminho(caminho: Path | str, *, diferenciar_maiusculas: bool | None = None) -> str:
    """A chave que iguala dois caminhos que dizem o mesmo lugar.

    Sem dizer, a caixa conta onde o sistema de arquivos a distingue (fora do
    Windows). A letra da unidade, em minúscula ou não, cai na mesma chave.
    """
    texto = texto_da_raiz(Path(caminho))
    diferenciar = os.name != "nt" if diferenciar_maiusculas is None else diferenciar_maiusculas
    return texto if diferenciar else texto.casefold()


def gerar_slug(texto: str) -> str:
    """Identificador estável a partir de um nome: minúsculas e hífens, sem acento nem espaço."""
    sem_acentos = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    slug = _NAO_ALFANUMERICO.sub("-", sem_acentos.lower()).strip("-")
    return slug or SLUG_RESERVA


def _raiz_principal_do_worktree(marcador: Path) -> Path | None:
    """Segue `gitdir: <principal>/.git/worktrees/<nome>` até o repositório principal."""
    gitdir = _ler_gitdir(marcador)
    if gitdir is None:
        return None
    partes = gitdir.parts
    if len(partes) < 4 or partes[-2] != PASTA_DE_WORKTREES or partes[-3] != MARCADOR_DO_GIT:
        return None
    return Path(*partes[:-3])


def _ler_gitdir(marcador: Path) -> Path | None:
    """O caminho declarado no arquivo `.git`, absoluto; None se o arquivo não o declara."""
    try:
        primeira_linha = marcador.read_text(encoding="utf-8").splitlines()[0]
    except (OSError, UnicodeDecodeError, IndexError):
        return None
    if not primeira_linha.startswith(PREFIXO_DO_GITDIR):
        return None
    declarado = Path(primeira_linha[len(PREFIXO_DO_GITDIR) :].strip())
    if declarado.is_absolute():
        return declarado
    return (marcador.parent / declarado).resolve()
