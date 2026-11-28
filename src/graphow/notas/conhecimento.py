"""O arquivo de conhecimento de um Projeto: os vigentes promovidos a ele, num arquivo só e com limite.

O `notas-gerar` escreve um diretório com tudo que foi promovido, de todos os
alcances. Este arquivo é outro: o que vale para um repositório, versionado com
ele e pequeno o bastante para o agente lê-lo inteiro. Entram os aprendizados
vigentes do Projeto (o promovido a ele, ou ao Setor legado que ele contém), do
mais novo para o mais antigo. Ficam de fora o global, o de outro Projeto, o
substituído por um promovido e o vencido.

O texto é função do grafo e do instante, nunca do relógio: o mesmo grafo dá os
mesmos bytes. Passado o limite, as entradas vão inteiras até onde cabem, depois
só a afirmação, e o resto vira "e mais N".
"""

from datetime import datetime, timezone

from graphow.context.alcance_do_aprendizado import projetos_de_alcance
from graphow.context.memoria import CAMPO_COMO_APLICAR, aprendizados_vigentes, origens_de, substituidos_por
from graphow.context.secoes import em_uma_linha
from graphow.core.models import NoGrafo
from graphow.core.orquestracao import ALCANCE_GLOBAL, CAMPO_ALCANCE
from graphow.core.types import TipoNo
from graphow.projection.graph_view import GrafoView

LIMITE_DO_ARQUIVO_EM_BYTES: int = 8192
CAMINHO_DO_ARQUIVO: str = "docs/conhecimento.md"
AVISO_DE_GERACAO: str = "> Gerado pelo graphow; não edite: regenere com `graphow conhecimento-gerar`."
TITULO_DAS_AFIRMACOES: str = "## Demais aprendizados (só a afirmação)"
SEM_APRENDIZADO: str = "Nenhum aprendizado promovido a este Projeto."
SEM_ORIGEM: str = "(sem origem)"
TAMANHO_DA_DATA: int = 10


def texto_do_conhecimento(
    view: GrafoView, id_projeto: str, *, instante: str | None = None, a_mais: tuple[str, ...] = ()
) -> str:
    """O arquivo do Projeto, com o que o fechamento vai promover (`a_mais`) contado como se já valesse."""
    entradas = vigentes_do_projeto(view, id_projeto, instante=instante, a_mais=a_mais)
    cabecalho = _cabecalho(view, id_projeto)
    if not entradas:
        return f"{cabecalho}\n{SEM_APRENDIZADO}\n"
    inteiro = cabecalho + "".join(_entrada_inteira(no, view) for no in entradas)
    if _bytes(inteiro) <= LIMITE_DO_ARQUIVO_EM_BYTES:
        return inteiro
    return _dentro_do_limite(cabecalho, entradas, view)


def conhecimento_passa_do_limite(
    view: GrafoView, id_projeto: str, *, instante: str | None = None, a_mais: tuple[str, ...] = ()
) -> bool:
    """Diz se o conteúdo inteiro, com todas as entradas por extenso, passa do limite: a consolidação usa."""
    entradas = vigentes_do_projeto(view, id_projeto, instante=instante, a_mais=a_mais)
    inteiro = _cabecalho(view, id_projeto) + "".join(_entrada_inteira(no, view) for no in entradas)
    return _bytes(inteiro) > LIMITE_DO_ARQUIVO_EM_BYTES


def vigentes_do_projeto(
    view: GrafoView, id_projeto: str, *, instante: str | None = None, a_mais: tuple[str, ...] = ()
) -> tuple[NoGrafo, ...]:
    """Os vigentes promovidos ao Projeto e os `a_mais`, do mais novo para o mais antigo.

    O que o dono promoveu ao global fica de fora, ainda que mantenha o
    `vale_para` ao Projeto: a promoção global é dele, e o laço não a consolida.

    Um `a_mais` que substitui um vigente o tira, como a promoção tiraria.
    """
    momento = _agora() if instante is None else instante
    extras = tuple(no for no in (view.obter_no(id_no) for id_no in a_mais) if no is not None and no.tipo == TipoNo.APRENDIZADO)
    absorvidos = {id_no for extra in extras for id_no in substituidos_por(extra.id, view)}
    do_projeto = [
        no
        for no in aprendizados_vigentes(view, momento)
        if id_projeto in projetos_de_alcance(no, view) and no.id not in absorvidos and not _e_global(no)
    ]
    juntos = {no.id: no for no in (*do_projeto, *extras)}
    return tuple(sorted(juntos.values(), key=lambda no: (no.ordem.seq_criacao, no.id), reverse=True))


def _e_global(no: NoGrafo) -> bool:
    """O aprendizado leva a marca global, que é do dono."""
    return no.obter_propriedade(CAMPO_ALCANCE) == ALCANCE_GLOBAL


def _dentro_do_limite(cabecalho: str, entradas: tuple[NoGrafo, ...], view: GrafoView) -> str:
    """Inteiras até onde cabem, depois só a afirmação, e o que sobra dito no fim."""
    orcamento = LIMITE_DO_ARQUIVO_EM_BYTES - _bytes(_rodape(len(entradas)))
    texto = cabecalho
    restantes = list(entradas)
    while restantes and _bytes(texto + _entrada_inteira(restantes[0], view)) <= orcamento:
        texto += _entrada_inteira(restantes.pop(0), view)
    titulo = f"\n{TITULO_DAS_AFIRMACOES}\n\n"
    if restantes and _bytes(texto + titulo + _so_a_afirmacao(restantes[0])) <= orcamento:
        texto += titulo
    while restantes and titulo in texto and _bytes(texto + _so_a_afirmacao(restantes[0])) <= orcamento:
        texto += _so_a_afirmacao(restantes.pop(0))
    return texto + _rodape(len(restantes)) if restantes else texto


def _cabecalho(view: GrafoView, id_projeto: str) -> str:
    """O título com o Projeto e o aviso de que o arquivo é gerado."""
    projeto = view.obter_no(id_projeto)
    nome = em_uma_linha(projeto.rotulo) if projeto is not None else id_projeto
    return f"# Conhecimento do projeto {nome}\n\n{AVISO_DE_GERACAO}\n"


def _entrada_inteira(no: NoGrafo, view: GrafoView) -> str:
    """A afirmação, o como aplicar, a origem (os ids) e a data."""
    como_aplicar = em_uma_linha(no.obter_propriedade(CAMPO_COMO_APLICAR, "")) or "(não declarado)"
    origens = ", ".join(f"`{id_no}`" for id_no in origens_de(no, view)) or SEM_ORIGEM
    data = no.metadados.criado_em[:TAMANHO_DA_DATA]
    return f"\n## {em_uma_linha(no.rotulo)}\n\n- Como aplicar: {como_aplicar}\n- Origem: {origens}\n- Data: {data}\n"


def _so_a_afirmacao(no: NoGrafo) -> str:
    """A linha da entrada que não coube por extenso."""
    return f"- {em_uma_linha(no.rotulo)}\n"


def _rodape(quantos: int) -> str:
    """Quantos aprendizados nem a afirmação coube."""
    palavra = "aprendizado" if quantos == 1 else "aprendizados"
    return f"\ne mais {quantos} {palavra}\n"


def _bytes(texto: str) -> int:
    """O tamanho em bytes, que é o que o limite conta."""
    return len(texto.encode("utf-8"))


def _agora() -> str:
    """O instante em que a validade é lida, no formato que o `valido_ate` do grafo usa."""
    return datetime.now(timezone.utc).isoformat()
