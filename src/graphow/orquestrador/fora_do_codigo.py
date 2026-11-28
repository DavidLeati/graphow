"""O que o orquestrador commita e não conta como código: o documento do Goal e o arquivo de conhecimento.

A verificação final vale para o "commit do código": o último commit que mudou
algo além destes arquivos. O commit que só leva o documento (as pendências) ou
o arquivo de conhecimento (os aprendizados que o fechamento promove) não
muda esse commit, e a verificação segue valendo para a ponta da branch. Todo
lugar que trata o documento como fora do código lê a lista daqui, para o
arquivo de conhecimento entrar em todos de uma vez.
"""

from graphow.notas.conhecimento import CAMINHO_DO_ARQUIVO
from graphow.orquestrador.documento_do_goal import caminho_do_documento


def fora_do_codigo(slug: str) -> tuple[str, ...]:
    """Os caminhos que o orquestrador escreve e que não são código: o documento do Goal e o arquivo de conhecimento."""
    return (caminho_do_documento(slug), CAMINHO_DO_ARQUIVO)


def exclusoes_do_git(fora: tuple[str, ...]) -> tuple[str, ...]:
    """Cada caminho como pathspec de exclusão (`:(exclude)<caminho>`), para o `git log` e o `git diff`."""
    return tuple(f":(exclude){caminho}" for caminho in fora)
