"""T4l1.1: o tamanho do que o agente le. Skill que cresce deixa de ser lida; o numero e o teto que a fase 4 fixou."""

from pathlib import Path

RAIZ_PROJETO: Path = Path(__file__).parent.parent.parent
PASTA_DAS_SKILLS: Path = RAIZ_PROJETO / ".agents" / "skills"
PASTA_DOS_PROMPTS: Path = RAIZ_PROJETO / "src" / "graphow" / "orquestrador" / "prompts"
LIMITE_DO_SKILL_MD: int = 5_000
LIMITE_DAS_SKILLS: int = 30_000
LIMITE_DO_PROMPT: int = 5_000


def _tamanho(caminho: Path) -> int:
    """Os bytes do arquivo no disco: e o que o agente carrega."""
    return caminho.stat().st_size


def test_cada_skill_md_tem_menos_de_5000_bytes_nominal() -> None:
    """O SKILL.md carrega inteiro quando a skill dispara; o detalhe mora nas referencias."""
    principais = sorted(PASTA_DAS_SKILLS.glob("*/SKILL.md"))

    assert [caminho.parent.name for caminho in principais] == ["graphow-gerente", "graphow-mcp"]
    grandes = {caminho.parent.name: _tamanho(caminho) for caminho in principais if _tamanho(caminho) >= LIMITE_DO_SKILL_MD}
    assert not grandes, grandes


def test_as_skills_inteiras_somam_menos_de_30000_bytes_nominal() -> None:
    """SKILL.md, referencias e script das duas skills, juntos."""
    arquivos = [caminho for caminho in PASTA_DAS_SKILLS.rglob("*") if caminho.is_file() and "__pycache__" not in caminho.parts]

    total = sum(_tamanho(caminho) for caminho in arquivos)

    assert total < LIMITE_DAS_SKILLS, f"{total} bytes em {len(arquivos)} arquivos"


def test_cada_prompt_de_papel_do_orquestrador_tem_menos_de_5000_bytes_nominal() -> None:
    """Os oito prompts ja cabiam; o teste impede que voltem a engordar sem ninguem ver."""
    prompts = sorted(PASTA_DOS_PROMPTS.glob("*.md"))

    grandes = {caminho.name: _tamanho(caminho) for caminho in prompts if _tamanho(caminho) >= LIMITE_DO_PROMPT}

    assert len(prompts) == 8
    assert not grandes, grandes
