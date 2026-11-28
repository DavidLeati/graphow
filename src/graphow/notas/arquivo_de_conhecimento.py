"""O arquivo de conhecimento em disco: onde mora, como se lê, se grava e se confere.

O texto é de `notas/conhecimento.py`. Aqui está só o que toca o arquivo: ler e
gravar em bytes, para a quebra de linha não mudar de uma máquina para outra, e
dizer a diferença entre o gravado e o gerado, que é a edição à mão ou o arquivo
velho.
"""

from difflib import unified_diff
from pathlib import Path

from graphow.notas.conhecimento import CAMINHO_DO_ARQUIVO

LINHAS_DE_DIFERENCA: int = 40


def caminho_do_arquivo(raiz: Path) -> Path:
    """Onde o arquivo mora sob a raiz do repositório."""
    return raiz / CAMINHO_DO_ARQUIVO


def ler_arquivo(raiz: Path) -> str | None:
    """O que está gravado, com a quebra de linha do Git desfeita; `None` se o arquivo não existe."""
    caminho = caminho_do_arquivo(raiz)
    if not caminho.is_file():
        return None
    return caminho.read_bytes().decode("utf-8").replace("\r\n", "\n")


def gravar_arquivo(raiz: Path, texto: str) -> Path:
    """Grava o texto em UTF-8 com quebra de linha `\\n`, criando a pasta, e devolve o caminho."""
    caminho = caminho_do_arquivo(raiz)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_bytes(texto.encode("utf-8"))
    return caminho


def diferenca_do_arquivo(gravado: str | None, gerado: str) -> tuple[str, ...]:
    """As linhas que diferem, no molde do diff; vazio quando o arquivo está em dia."""
    if gravado == gerado:
        return ()
    if gravado is None:
        return (f"o arquivo {CAMINHO_DO_ARQUIVO} nao existe",)
    linhas = unified_diff(
        gravado.splitlines(), gerado.splitlines(), fromfile="gravado", tofile="gerado", lineterm="", n=0
    )
    return tuple(list(linhas)[:LINHAS_DE_DIFERENCA])
