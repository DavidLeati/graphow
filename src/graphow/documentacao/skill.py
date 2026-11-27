"""Instalação das skills do agente no diretório de skills do ambiente.

As duas skills, `graphow-mcp` e `graphow-gerente`, vivem no repositório, em
`.agents/skills/`, e só valem para o agente que as encontra. As cópias feitas à
mão por projeto envelhecem: a de um projeto real dizia 19 ferramentas e não
sabia que Aprendizado existia. O instalador copia as skills do repositório em
que o pacote foi instalado para o diretório de skills do usuário, onde todo
projeto as vê, e rodar de novo atualiza a cópia e tira dela o arquivo que o
repositório já não tem: a referência que saiu continuaria a ser lida.
"""

from dataclasses import dataclass
from pathlib import Path
import shutil

from graphow.core.exceptions import GraphowError

NOME_DA_SKILL: str = "graphow-mcp"
NOMES_DAS_SKILLS: tuple[str, ...] = (NOME_DA_SKILL, "graphow-gerente")
PASTA_DAS_SKILLS_NO_REPOSITORIO: Path = Path(".agents") / "skills"
DIRETORIO_DE_SKILLS_PADRAO: str = "~/.claude/skills"
ARQUIVO_PRINCIPAL: str = "SKILL.md"
PASTAS_IGNORADAS: frozenset[str] = frozenset({"__pycache__"})


class SkillNaoEncontrada(GraphowError):
    """A origem não tem a skill: o pacote foi instalado fora de um checkout do repositório."""


@dataclass(frozen=True)
class ResultadoDaInstalacao:
    """Onde a skill ficou e o que foi copiado, em caminhos relativos à skill."""

    destino: Path
    arquivos_copiados: tuple[str, ...]
    arquivos_removidos: tuple[str, ...] = ()


def listar_arquivos_da_skill(origem: Path) -> tuple[Path, ...]:
    """Os arquivos da skill, em ordem estável em qualquer sistema, sem os caches do interpretador."""
    arquivos = (
        caminho
        for caminho in origem.rglob("*")
        if caminho.is_file() and not PASTAS_IGNORADAS.intersection(caminho.relative_to(origem).parts)
    )
    return tuple(sorted(arquivos, key=lambda caminho: caminho.relative_to(origem).as_posix()))


def arquivos_que_sobraram(origem: Path, alvo: Path) -> tuple[Path, ...]:
    """Os arquivos da cópia que a skill do repositório já não tem, sem os caches do interpretador."""
    if not alvo.is_dir():
        return ()
    esperados = {arquivo.relative_to(origem) for arquivo in listar_arquivos_da_skill(origem)}
    return tuple(arquivo for arquivo in listar_arquivos_da_skill(alvo) if arquivo.relative_to(alvo) not in esperados)


class InstaladorDeSkill:
    """Copia a skill inteira (SKILL.md, referências e scripts) para o diretório de skills."""

    def __init__(self, origem: Path, destino: Path, nome: str = NOME_DA_SKILL) -> None:
        self._origem: Path = origem
        self._destino: Path = destino
        self._nome: str = nome

    def instalar(self) -> ResultadoDaInstalacao:
        """Copia arquivo por arquivo, sobrescrevendo a cópia anterior; devolve o que copiou."""
        if not (self._origem / ARQUIVO_PRINCIPAL).is_file():
            raise SkillNaoEncontrada(
                f"Skill '{self._nome}' nao encontrada em {self._origem}: "
                "rode de um checkout do graphow ou passe --origem",
                {"origem": str(self._origem)},
            )
        alvo = self._destino / self._nome
        copiados = [self._copiar(arquivo, alvo) for arquivo in listar_arquivos_da_skill(self._origem)]
        sobras = arquivos_que_sobraram(self._origem, alvo)
        for sobra in sobras:
            sobra.unlink()
        removidos = tuple(sobra.relative_to(alvo).as_posix() for sobra in sobras)
        return ResultadoDaInstalacao(destino=alvo, arquivos_copiados=tuple(copiados), arquivos_removidos=removidos)

    def _copiar(self, arquivo: Path, alvo: Path) -> str:
        """Copia um arquivo preservando o caminho relativo dentro da skill."""
        relativo = arquivo.relative_to(self._origem)
        destino = alvo / relativo
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(arquivo, destino)
        return relativo.as_posix()


class InstaladorDeSkills:
    """Instala as duas skills do repositório: `pasta_das_skills` é a `.agents/skills` e cada skill, uma pasta dela."""

    def __init__(self, pasta_das_skills: Path, destino: Path) -> None:
        self._pasta: Path = pasta_das_skills
        self._destino: Path = destino

    def instalar(self) -> tuple[ResultadoDaInstalacao, ...]:
        """Uma instalação por skill, na ordem de `NOMES_DAS_SKILLS`; a primeira que falta recusa o conjunto."""
        instaladores = tuple(InstaladorDeSkill(self._pasta / nome, self._destino, nome) for nome in NOMES_DAS_SKILLS)
        faltando = [nome for nome in NOMES_DAS_SKILLS if not (self._pasta / nome / ARQUIVO_PRINCIPAL).is_file()]
        if faltando:
            raise SkillNaoEncontrada(
                f"Skills {', '.join(faltando)} nao encontradas em {self._pasta}: "
                "rode de um checkout do graphow ou passe --origem",
                {"origem": str(self._pasta)},
            )
        return tuple(instalador.instalar() for instalador in instaladores)
