"""Guarda contra a deriva entre o que a documentação afirma e o que o código faz.

Já houve três contagens diferentes de ferramentas MCP (README dizia 5,
a skill dizia 12, o código expunha 14) e duas promessas que o código contradizia.
Documentação que discorda do código custa mais do que rende — para a pessoa e para
qualquer agente que a leia como contexto.
"""

from pathlib import Path
import re

from graphow.mcp.tool_definitions import DEFINICOES_FERRAMENTAS_MCP
from graphow.orquestrador.leituras_do_git import ACOES_QUE_LEEM_CONFIG, LEITURAS_DO_GIT, LEITURAS_EM_TEXTO
from tests.compat.ferramentas_removidas import AS_DEZESSETE_REMOVIDAS, OS_DOIS_COMANDOS_REMOVIDOS

RAIZ_PROJETO: Path = Path(__file__).parent.parent.parent
CAMINHO_README: Path = RAIZ_PROJETO / "README.md"
CAMINHO_SKILL: Path = RAIZ_PROJETO / ".agents" / "skills" / "graphow-mcp" / "SKILL.md"
CAMINHO_FERRAMENTAS: Path = RAIZ_PROJETO / ".agents" / "skills" / "graphow-mcp" / "references" / "ferramentas.md"

CONTAGENS_ANTIGAS_DE_FERRAMENTAS: tuple[str, ...] = ("expõe 5 ferramentas", "expõe 29 ferramentas")

# Afirmações que o código passou a sustentar. Se alguma sumir do README, ou o
# comportamento regrediu, ou a documentação parou de descrevê-lo.
MECANISMOS_QUE_O_README_DEVE_DESCREVER: tuple[str, ...] = (
    "ponteiro `(ramo_base, seq_corte)`",
    "BEGIN IMMEDIATE",
    "UNIQUE(ramo_id, seq)",
)

# O que a fase 4 tirou e o README descrevia: as ferramentas MCP e os dois comandos de
# tarefa (T4g2, T4n1), o nome da ancora da governanca que saiu (T4i2), o selo do
# arbitro (T4j2), a condensacao por Task (T4l1, T4o3) e a skill de antes. Os nomes
# das ferramentas e dos comandos vem de `tests/compat`, que os guarda de proposito.
TERMOS_QUE_A_FASE_4_TIROU: tuple[str, ...] = (
    *AS_DEZESSETE_REMOVIDAS,
    *OS_DOIS_COMANDOS_REMOVIDOS,
    "ONTOLOGY.md#5-governan",
    "pelo árbitro",
    "graphow avaliar",
    "graphow-orquestracao",
    "motivo_modelo",
    "acao: condensar_sessao",
    "condensacao_de_sessao",
    "29 ferramentas",
)
TITULO_DA_TABELA_DE_FERRAMENTAS: str = "## As doze ferramentas MCP"
TETO_DO_README_EM_BYTES: int = 64_000
PADRAO_DE_LINK_RELATIVO: re.Pattern[str] = re.compile(r"\]\(([^)#:\s]+)(#[^)\s]*)?\)")
PADRAO_DE_CAMINHO_EM_CODIGO: re.Pattern[str] = re.compile(r"`([\w.-]+(?:/[\w.-]+)+\.(?:py|md|json|sh|js|mjs|toml))`")


def _ler(caminho: Path) -> str:
    """Lê um documento do repositório em UTF-8."""
    return caminho.read_text(encoding="utf-8")


def test_contagem_de_ferramentas_bate_com_o_codigo_nominal() -> None:
    """README e skill precisam citar o mesmo número de ferramentas que o servidor expõe."""
    total = len(DEFINICOES_FERRAMENTAS_MCP)
    assert f"{total} ferramentas" in _ler(CAMINHO_README)
    assert f"{total} ferramentas" in _ler(CAMINHO_SKILL)


def test_contagens_antigas_de_ferramentas_nao_reaparecem_edge_case() -> None:
    """Caso de borda: as três contagens divergentes não podem voltar."""
    readme = _ler(CAMINHO_README)
    skill = _ler(CAMINHO_SKILL)
    for contagem in CONTAGENS_ANTIGAS_DE_FERRAMENTAS:
        assert contagem not in readme, contagem
        assert contagem not in skill, contagem


def test_readme_descreve_os_mecanismos_que_sustentam_as_promessas_edge_case() -> None:
    """Caso de borda: promessa sem mecanismo descrito volta a ser afirmação vazia."""
    readme = _ler(CAMINHO_README)
    ausentes = [mecanismo for mecanismo in MECANISMOS_QUE_O_README_DEVE_DESCREVER if mecanismo not in readme]
    assert not ausentes, ausentes


def test_skill_nao_instrui_agente_a_declarar_papel_edge_case() -> None:
    """Caso de borda: instruir o agente a mandar 'papel' voltaria a quebrar o portão."""
    for caminho in (CAMINHO_SKILL, CAMINHO_FERRAMENTAS):
        conteudo = _ler(caminho)
        assert '"papel":' not in conteudo, caminho.name


def test_toda_ferramenta_do_codigo_aparece_no_readme() -> None:
    """Cada ferramenta exposta precisa estar documentada na tabela do README."""
    readme = _ler(CAMINHO_README)
    ausentes = [
        ferramenta["name"]
        for ferramenta in DEFINICOES_FERRAMENTAS_MCP
        if f"`{ferramenta['name']}`" not in readme
    ]
    assert not ausentes, ausentes


def test_nenhuma_descricao_promete_agente_respondendo_duvida_edge_case() -> None:
    """Caso de borda: a descrição de uma ferramenta de dúvida ficou para trás do kernel.

    Ela dizia que a dúvida bloqueia "até que o humano ou agente responda". Desde
    que o RoleGate passou a reservar `respondida` e `descartada` ao humano, isso
    é uma promessa que o produto recusa — e é o agente quem a lê.
    """
    descricoes = " ".join(str(ferramenta["description"]) for ferramenta in DEFINICOES_FERRAMENTAS_MCP)

    assert "humano ou agente responda" not in descricoes


def test_nenhum_schema_de_ferramenta_expoe_papel() -> None:
    """O contrato publicado aos agentes não pode reintroduzir o campo recusado."""
    for ferramenta in DEFINICOES_FERRAMENTAS_MCP:
        propriedades = ferramenta["inputSchema"]["properties"]
        assert "papel" not in propriedades, ferramenta["name"]


def test_catalogo_gerado_esta_em_dia_com_o_codigo() -> None:
    """O que está em docs/ tem de ser exatamente o que o código produziria agora.

    Este é o teste que substitui a manutenção manual: se alguém alterar o código
    sem regenerar, ou editar um documento gerado à mão, a suíte acusa aqui.
    """
    from graphow.documentacao import MontadorDocumentacaoDoRepositorio

    montador = MontadorDocumentacaoDoRepositorio(RAIZ_PROJETO / "src" / "graphow", RAIZ_PROJETO / "docs")
    desatualizados = [
        documento.caminho_relativo
        for documento in montador.montar_documentos()
        if not _documento_confere(documento.caminho_relativo, documento.conteudo)
    ]
    assert not desatualizados, "Rode 'graphow docs-gerar':\n" + "\n".join(desatualizados)


def _documento_confere(caminho_relativo: str, conteudo_esperado: str) -> bool:
    """Compara um documento gerado com o arquivo presente em docs/."""
    caminho = RAIZ_PROJETO / "docs" / caminho_relativo
    if not caminho.is_file():
        return False
    return caminho.read_text(encoding="utf-8") == conteudo_esperado


def test_toda_ala_declarada_tem_dossie_no_disco_nominal() -> None:
    """Cada ala do catálogo precisa ter o próprio dossiê publicado."""
    from graphow.documentacao.setores import DEFINICOES_DE_SETOR

    ausentes = [
        definicao.pacote
        for definicao in DEFINICOES_DE_SETOR
        if not (RAIZ_PROJETO / "docs" / "setores" / f"{definicao.numero:02d}_{definicao.pacote}.md").is_file()
    ]
    assert not ausentes, ausentes


def test_indice_nao_volta_a_ser_um_catalogo_monolitico_edge_case() -> None:
    """Caso de borda: o índice é o mapa, não o acervo. 197 KB indicavam o inverso."""
    tamanho = (RAIZ_PROJETO / "docs" / "INDEX.md").stat().st_size
    assert tamanho < 32_000, f"INDEX.md com {tamanho} bytes: o detalhe pertence aos dossiês"


def test_descricoes_dizem_quando_registrar_evidence_decision_e_aprendizado_nominal() -> None:
    """O agente lê as descrições, não a skill: elas precisam dizer quando, não só o quê."""
    por_nome = {ferramenta["name"]: str(ferramenta["description"]) for ferramenta in DEFINICOES_FERRAMENTAS_MCP}

    assert "Evidence" in por_nome["registrar_evidencia"]
    assert "Decision" in por_nome["registrar_decisao"]
    assert "antes de terminar" in por_nome["registrar_aprendizado"].lower()
    assert "Aprendizados Aplicaveis" in por_nome["ler_vista"]


def test_readme_nao_descreve_o_que_a_fase_4_tirou_edge_case() -> None:
    """Caso de borda: o README cresceu por acréscimo e seguiu descrevendo o que o código apagou."""
    readme = _ler(CAMINHO_README)
    sobras = [termo for termo in TERMOS_QUE_A_FASE_4_TIROU if termo in readme]
    assert not sobras, sobras


def test_a_tabela_de_ferramentas_do_readme_tem_exatamente_as_do_codigo_nominal() -> None:
    """A tabela do README lista as ferramentas do servidor, nem uma a mais nem uma a menos."""
    _, _, resto = _ler(CAMINHO_README).partition(TITULO_DA_TABELA_DE_FERRAMENTAS)
    secao = resto.split("\n## ", 1)[0]
    na_tabela = set(re.findall(r"^\| `(\w+)` \|", secao, flags=re.MULTILINE))
    do_codigo = {str(ferramenta["name"]) for ferramenta in DEFINICOES_FERRAMENTAS_MCP}
    assert na_tabela == do_codigo, sorted(na_tabela ^ do_codigo)


def test_readme_nao_volta_a_crescer_por_acrescimo_edge_case() -> None:
    """Caso de borda: 129 KB em 1.631 linhas. A reescrita da fase 4 ficou abaixo da metade."""
    tamanho = CAMINHO_README.stat().st_size
    assert tamanho < TETO_DO_README_EM_BYTES, f"README.md com {tamanho} bytes: reescreva, não acrescente"


def test_links_do_readme_apontam_para_arquivos_e_ancoras_que_existem_nominal() -> None:
    """Link para arquivo que saiu, ou para âncora que mudou de nome, não leva a lugar nenhum."""
    quebrados: list[str] = []
    for destino, ancora in PADRAO_DE_LINK_RELATIVO.findall(_ler(CAMINHO_README)):
        caminho = RAIZ_PROJETO / destino
        if not caminho.exists():
            quebrados.append(destino)
        elif ancora and caminho.suffix == ".md" and ancora[1:] not in _ancoras_de(caminho):
            quebrados.append(destino + ancora)
    assert not quebrados, quebrados


def test_arquivos_citados_no_readme_existem_nominal() -> None:
    """Todo caminho de arquivo citado em código existe, a partir da raiz ou de `src/graphow`."""
    citados = set(PADRAO_DE_CAMINHO_EM_CODIGO.findall(_ler(CAMINHO_README)))
    ausentes = sorted(
        caminho
        for caminho in citados
        if not (RAIZ_PROJETO / caminho).exists() and not (RAIZ_PROJETO / "src" / "graphow" / caminho).exists()
    )
    assert not ausentes, ausentes


def _linha_do_readme_com(trecho: str) -> str:
    """A linha do README que contém o trecho; falha se ele não está lá."""
    linhas = [linha for linha in _ler(CAMINHO_README).splitlines() if trecho in linha]
    assert linhas, f"README sem '{trecho}'"
    return linhas[0]


def test_readme_diz_todas_as_leituras_que_o_hook_do_git_deixa_passar_nominal() -> None:
    """O README não promete 'só' as leituras listadas se o hook libera mais (`stash show`, `config --list`)."""
    linha = _linha_do_readme_com("`LEITURAS_DO_GIT`")
    cauda = LEITURAS_EM_TEXTO.split(", branch e tag", 1)[1]
    assert f"{len(LEITURAS_DO_GIT)} leituras" in linha
    assert "stash list/show" in linha, cauda
    faltam = sorted(acao for acao in ACOES_QUE_LEEM_CONFIG if acao.lstrip("-") not in linha)
    assert not faltam, f"o README nao cita as leituras de config {faltam}"


def test_mensagem_do_hook_do_git_cita_toda_acao_de_config_que_ele_libera_nominal() -> None:
    """T4n3.3: a recusa diz `config --get-regexp` e `--get-urlmatch`, que `ACOES_QUE_LEEM_CONFIG` libera."""
    faltam = sorted(acao for acao in ACOES_QUE_LEEM_CONFIG if acao != "-l" and acao not in LEITURAS_EM_TEXTO)
    assert not faltam, f"LEITURAS_EM_TEXTO nao cita as acoes de config {faltam}"


def test_readme_diz_as_tres_formas_da_ancora_do_artifact_nominal() -> None:
    """O Artifact fora do git (`sha256` e `caminho`) e o de ação externa também passam pelo kernel."""
    linha = _linha_do_readme_com("`artifact_sem_ancora`")
    assert "`sha256`" in linha and "`caminho`" in linha
    assert "acao_externa" in linha


def test_readme_nao_diz_que_os_tipos_legados_so_leem_edge_case() -> None:
    """Caso de borda: ler, editar uma propriedade e remover seguem aceitos; só criar é recusado."""
    linha = _linha_do_readme_com("Cinco tipos saíram de uso")
    assert "só para leitura" not in linha
    assert "só a criação é recusada" in linha


def _ancoras_de(caminho: Path) -> set[str]:
    """As âncoras que o GitHub gera para os títulos de um documento Markdown."""
    titulos = re.findall(r"^#{1,6} +(.+?) *$", _ler(caminho), flags=re.MULTILINE)
    return {re.sub(r"[^\w\- ]", "", titulo.lower().replace("`", "")).replace(" ", "-") for titulo in titulos}
