"""T4l1.2: as skills ensinam so o que o servidor tem. O que saiu (JSON Patch, posse, Setor) nao volta a ser ensinado."""

import re
from pathlib import Path

from graphow.context.protocolo import montar_protocolo
from graphow.core.ontologia import TIPOS_DA_ESCRITA, TIPOS_LEGADOS
from graphow.core.types import PapelAutor, StatusSessao, TipoAresta
from graphow.mcp.tool_definitions import DEFINICOES_FERRAMENTAS_MCP

RAIZ_PROJETO: Path = Path(__file__).parent.parent.parent
PASTA_DAS_SKILLS: Path = RAIZ_PROJETO / ".agents" / "skills"
REFERENCIA_DAS_FERRAMENTAS: Path = PASTA_DAS_SKILLS / "graphow-mcp" / "references" / "ferramentas.md"
SCRIPT_DE_TESTE: Path = PASTA_DAS_SKILLS / "graphow-mcp" / "scripts" / "test_mcp_client.py"
TITULO_DOS_LEGADOS: str = "## Legados"
# O que a skill pode citar entre crases sem ser ferramenta nem campo: campos da resposta, o nome do servidor,
# o transporte e os termos do hook e da instalacao.
OUTROS_NOMES_PERMITIDOS: frozenset[str] = frozenset(
    {"vizinhos_expansiveis", "truncado", "total", "graphow", "instructions", "session_id", "src", "stdio"}
)
FERRAMENTAS_QUE_SAIRAM: tuple[str, ...] = (
    "propor_patch",
    "criar_tarefa",
    "assumir_tarefa",
    "liberar_tarefa",
    "concluir_tarefa",
    "proximas_tarefas",
    "abrir_questao",
    "aguardar_resposta",
    "minhas_questoes",
)


def _arquivos_das_skills() -> tuple[Path, ...]:
    """Os arquivos de texto e de script das duas skills, em ordem estavel."""
    return tuple(sorted(c for c in PASTA_DAS_SKILLS.rglob("*") if c.is_file() and c.suffix in {".md", ".py"}))


def _sem_a_secao_dos_legados(texto: str) -> str:
    """O texto sem o trecho que vai do titulo dos legados ate o proximo titulo de mesmo nivel."""
    if TITULO_DOS_LEGADOS not in texto:
        return texto
    antes, _, depois = texto.partition(TITULO_DOS_LEGADOS)
    _, achou, resto = depois.partition("\n## ")
    return antes + (achou[1:] + resto if achou else "")


def _textos() -> dict[str, str]:
    """Cada arquivo das skills, por caminho relativo, sem a secao dos legados (a unica que os nomeia)."""
    return {
        caminho.relative_to(PASTA_DAS_SKILLS).as_posix(): _sem_a_secao_dos_legados(caminho.read_text(encoding="utf-8"))
        for caminho in _arquivos_das_skills()
    }


def _nomes_do_schema(valor: object) -> set[str]:
    """Os nomes de propriedade e os valores de enum de um schema, de qualquer profundidade."""
    if isinstance(valor, dict):
        propriedades = valor.get("properties", {})
        nomes = set(propriedades) if isinstance(propriedades, dict) else set()
        nomes |= {item for item in valor.get("enum", []) if isinstance(item, str)}
        return nomes.union(*(_nomes_do_schema(filho) for filho in valor.values()))
    if isinstance(valor, list):
        return set().union(*(_nomes_do_schema(filho) for filho in valor))
    return set()


def _nomes_das_ferramentas() -> set[str]:
    """Os doze nomes de ferramenta que o servidor lista."""
    return {str(ferramenta["name"]) for ferramenta in DEFINICOES_FERRAMENTAS_MCP}


def _vocabulario_do_servidor() -> set[str]:
    """Ferramentas, campos, valores de enum, arestas, papeis e status da Sessao: o que um nome entre crases pode ser."""
    esquemas = [ferramenta["inputSchema"] for ferramenta in DEFINICOES_FERRAMENTAS_MCP]
    arestas = {aresta.value for aresta in TipoAresta}
    papeis = {papel.value for papel in PapelAutor}
    status = {estado.value for estado in StatusSessao}
    return _nomes_das_ferramentas() | _nomes_do_schema(esquemas) | arestas | papeis | status | set(OUTROS_NOMES_PERMITIDOS)


def _nomes_entre_crases(texto: str) -> set[str]:
    """Os trechos entre crases que tem forma de identificador: nome de ferramenta, campo ou valor."""
    return {nome for nome in re.findall(r"`([^`\s]+)`", texto) if re.fullmatch(r"[a-z]+(?:_[a-z]+)*", nome)}


def test_todo_nome_entre_crases_nas_skills_existe_no_servidor_nominal() -> None:
    """T4l1.2: ferramenta, campo ou valor que a skill cita e do servidor; o que saiu nao e citado."""
    vocabulario = _vocabulario_do_servidor()
    sobras = {nome: sorted(_nomes_entre_crases(texto) - vocabulario) for nome, texto in _textos().items()}

    assert not {nome: sobra for nome, sobra in sobras.items() if sobra}, sobras


def test_nenhuma_skill_nem_o_protocolo_cita_ferramenta_que_saiu_edge_case() -> None:
    """Caso de borda: `propor_patch` e as ferramentas de posse e de tarefa sairam; citar uma delas e defeito."""
    textos = {**_textos(), "protocolo": "\n".join(montar_protocolo())}

    citadas = {nome: [saiu for saiu in FERRAMENTAS_QUE_SAIRAM if saiu in texto] for nome, texto in textos.items()}

    assert not {nome: saidas for nome, saidas in citadas.items() if saidas}, citadas
    assert not [nome for nome, texto in textos.items() if re.search(r"JSON Patch|PatchBoard|RFC 6902", texto)]


def test_nenhuma_skill_ensina_a_criar_tipo_legado_edge_case() -> None:
    """T4l1.2: Setor, Constraint, Note, Run e Governanca so aparecem na secao dos legados, que diz que nao se criam."""
    legados = sorted(tipo.value for tipo in TIPOS_LEGADOS)
    padrao = re.compile(r"\b(" + "|".join(legados) + r")\b")

    fora_da_secao = {nome: sorted(set(padrao.findall(texto))) for nome, texto in _textos().items() if padrao.search(texto)}

    assert not fora_da_secao, fora_da_secao
    secao = REFERENCIA_DAS_FERRAMENTAS.read_text(encoding="utf-8").partition(TITULO_DOS_LEGADOS)[2]
    assert "recusa criá-los" in secao


def test_a_referencia_lista_as_doze_ferramentas_e_os_onze_tipos_nominal() -> None:
    """A referencia cita cada ferramenta do servidor e cada tipo da escrita."""
    referencia = REFERENCIA_DAS_FERRAMENTAS.read_text(encoding="utf-8")

    assert len(_nomes_das_ferramentas()) == 12 and len(TIPOS_DA_ESCRITA) == 11
    assert not [nome for nome in sorted(_nomes_das_ferramentas()) if f"`{nome}`" not in referencia]
    assert not [tipo.value for tipo in TIPOS_DA_ESCRITA if f"`{tipo.value}`" not in referencia]


def test_o_script_de_teste_espera_as_doze_ferramentas_nominal() -> None:
    """O script que confere o servidor espera as ferramentas de hoje, nao as que sairam."""
    script = SCRIPT_DE_TESTE.read_text(encoding="utf-8")

    assert not [nome for nome in sorted(_nomes_das_ferramentas()) if f'"{nome}"' not in script]
