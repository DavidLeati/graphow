"""Testes da instalação do ambiente: as skills do humano, a conferência e a limpeza das cópias obsoletas."""

from pathlib import Path

import pytest

from graphow.documentacao.instalacao_ambiente import (
    AGENTES_OBSOLETOS,
    InstaladorDoAmbiente,
    RepositorioSemAmbiente,
)

RAIZ_DO_REPOSITORIO: Path = Path(__file__).resolve().parents[2]


def _copias_antigas(diretorio_claude: Path) -> None:
    """O que a versão 0.4 instalava e saiu: a skill de orquestração e os sete subagentes, e algo do usuário ao lado."""
    skill = diretorio_claude / "skills" / "graphow-orquestracao" / "references"
    skill.mkdir(parents=True)
    (skill.parent / "SKILL.md").write_text("antiga\n", encoding="utf-8")
    (skill / "despacho.md").write_text("antiga\n", encoding="utf-8")
    agentes = diretorio_claude / "agents"
    agentes.mkdir(parents=True)
    for nome in AGENTES_OBSOLETOS:
        (agentes / nome).write_text("antigo\n", encoding="utf-8")
    (agentes / "meu-agente.md").write_text("do usuario\n", encoding="utf-8")
    (diretorio_claude / "skills" / "minha-skill").mkdir()


def test_instalacao_copia_so_as_skills_da_sessao_do_humano_nominal(tmp_path: Path) -> None:
    """A graphow-mcp e a graphow-gerente; nenhum subagente nem a skill de orquestração."""
    resultado = InstaladorDoAmbiente(RAIZ_DO_REPOSITORIO, tmp_path).instalar()

    assert dict(resultado.arquivos_por_skill).keys() == {"graphow-mcp", "graphow-gerente"}
    assert (tmp_path / "skills" / "graphow-gerente" / "SKILL.md").is_file()
    assert not (tmp_path / "skills" / "graphow-orquestracao").exists()
    assert not (tmp_path / "agents").exists()
    assert resultado.removidos == ()


def test_instalacao_remove_as_copias_obsoletas_e_so_elas_nominal(tmp_path: Path) -> None:
    """A skill de orquestração e os sete subagentes saem; o agente e a skill do usuário ficam."""
    _copias_antigas(tmp_path)

    resultado = InstaladorDoAmbiente(RAIZ_DO_REPOSITORIO, tmp_path).instalar()

    assert len(resultado.removidos) == 1 + len(AGENTES_OBSOLETOS)
    assert not (tmp_path / "skills" / "graphow-orquestracao").exists()
    assert [arquivo.name for arquivo in (tmp_path / "agents").iterdir()] == ["meu-agente.md"]
    assert (tmp_path / "skills" / "minha-skill").is_dir()


def test_conferencia_acusa_o_que_falta_o_que_mudou_e_o_obsoleto_nominal(tmp_path: Path) -> None:
    """Antes da instalação falta tudo e sobra o obsoleto; depois, só o arquivo mexido à mão aparece."""
    _copias_antigas(tmp_path)
    instalador = InstaladorDoAmbiente(RAIZ_DO_REPOSITORIO, tmp_path)
    assert tmp_path / "agents" / "graphow-condutor.md" in instalador.desatualizados()

    instalador.instalar()
    assert instalador.desatualizados() == ()
    skill = tmp_path / "skills" / "graphow-mcp" / "SKILL.md"
    skill.write_text(skill.read_text(encoding="utf-8") + "editado\n", encoding="utf-8")

    assert instalador.desatualizados() == (skill,)


def test_origem_fora_de_um_checkout_e_recusada_edge_case(tmp_path: Path) -> None:
    """Caso de borda: pacote instalado sem checkout; a recusa diz onde procurou e nada é gravado."""
    with pytest.raises(RepositorioSemAmbiente) as erro:
        InstaladorDoAmbiente(tmp_path / "nada", tmp_path / "claude").instalar()

    assert "--origem" in erro.value.mensagem
    assert not (tmp_path / "claude").exists()


def _skills_de_hoje_instaladas(diretorio_claude: Path) -> None:
    """As duas skills como estavam antes da reescrita: SKILL.md velho e as referencias que sairam."""
    for nome in ("graphow-mcp", "graphow-gerente"):
        pasta = diretorio_claude / "skills" / nome
        pasta.mkdir(parents=True)
        (pasta / "SKILL.md").write_text("versao antiga\n", encoding="utf-8")
    referencias = diretorio_claude / "skills" / "graphow-mcp" / "references"
    referencias.mkdir()
    (referencias / "patch_cookbook.md").write_text("antigo\n", encoding="utf-8")
    (referencias / "ontology_matrix.md").write_text("antigo\n", encoding="utf-8")


def _arquivos(pasta: Path) -> list[str]:
    """Os caminhos relativos dos arquivos de uma pasta, sem caches, em ordem estavel."""
    return sorted(a.relative_to(pasta).as_posix() for a in pasta.rglob("*") if a.is_file() and "__pycache__" not in a.parts)


def test_skills_antigas_ficam_desatualizadas_e_o_setup_as_iguala_ao_repositorio_nominal(tmp_path: Path) -> None:
    """T4l1.3: as duas antigas aparecem como desatualizadas; depois de instalar, so ha o que o repositorio tem."""
    _skills_de_hoje_instaladas(tmp_path)
    instalador = InstaladorDoAmbiente(RAIZ_DO_REPOSITORIO, tmp_path)

    antes = {caminho.relative_to(tmp_path).as_posix() for caminho in instalador.desatualizados()}
    assert {"skills/graphow-mcp/SKILL.md", "skills/graphow-gerente/SKILL.md"} <= antes
    assert "skills/graphow-mcp/references/patch_cookbook.md" in antes

    resultado = instalador.instalar()

    assert instalador.desatualizados() == ()
    assert {caminho.name for caminho in resultado.removidos} == {"patch_cookbook.md", "ontology_matrix.md"}
    for nome in ("graphow-mcp", "graphow-gerente"):
        copia = tmp_path / "skills" / nome
        origem = RAIZ_DO_REPOSITORIO / ".agents" / "skills" / nome
        assert _arquivos(copia) == _arquivos(origem)
        assert (copia / "SKILL.md").read_bytes() == (origem / "SKILL.md").read_bytes()


def test_o_arquivo_do_usuario_fora_das_duas_skills_nao_e_tocado_edge_case(tmp_path: Path) -> None:
    """Caso de borda: o que sobra sai so de dentro de graphow-mcp e graphow-gerente; a skill do usuario fica."""
    _skills_de_hoje_instaladas(tmp_path)
    minha = tmp_path / "skills" / "minha-skill"
    minha.mkdir()
    (minha / "SKILL.md").write_text("do usuario\n", encoding="utf-8")

    InstaladorDoAmbiente(RAIZ_DO_REPOSITORIO, tmp_path).instalar()

    assert (minha / "SKILL.md").read_text(encoding="utf-8") == "do usuario\n"
