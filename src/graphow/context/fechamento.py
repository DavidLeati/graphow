"""Seção de fechamento: como uma sessão encerrada se apresenta a quem a retoma.

`ler_vista` numa Sessão encerrada devolvia o panorama dos filhos, que conta
tarefas e corta o resto: na maior sessão do banco real, 33 Evidence e 17 Note
ficavam de fora com "use buscar". Quem retoma não quer contar; quer saber o que
ficou decidido, o que ficou aberto e onde o trabalho parou. A seção abre a vista
com isso, tirado do fechamento determinístico do rollup, e com a condensação em
prosa quando alguém já a escreveu: pela ferramenta `condensar_sessao`, que
guarda o corpo na própria Sessao, ou, nas sessões antigas, por uma Note.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from graphow.context.secoes import (
    MARCA_DE_CONTEUDO_NAO_CONFIAVEL,
    GrupoDeLinhas,
    PrioridadeRetencao,
    SecaoContexto,
    anotar_ordem,
    anotar_proveniencia,
    em_uma_linha,
    formatar_no_em_linha,
)
from graphow.core.models import NoGrafo
from graphow.core.types import PapelAutor, StatusSessao, TipoAresta, TipoNo
from graphow.projection.fechamento import FechamentoDeSubarvore
from graphow.projection.graph_view import GrafoView

TITULO_FECHAMENTO: str = "Fechamento da Sessao (encerrada: leia isto antes de descer)"
ORDEM_DE_EXIBICAO_DO_FECHAMENTO: int = 0

# A condensação nova mora na Sessao: o corpo, as origens (nós que a sessão
# produziu) e quem a escreveu. Uma condensação nova da mesma sessão troca estas
# propriedades, e a anterior fica no log. A Note legada se declara por esta
# ação e aponta em `id_alvo` para a sessão que condensa; as 4 do banco do dono
# seguem lidas, e a forma nova vence quando a sessão tem as duas.
ACAO_DE_CONDENSACAO: str = "condensacao_de_sessao"
CAMPO_ACAO: str = "acao"
CAMPO_ALVO: str = "id_alvo"
CAMPO_CORPO: str = "corpo"
CAMPO_RESUMO: str = "resumo"
CAMPO_CONDENSACAO: str = "condensacao"
CAMPO_ORIGENS_DA_CONDENSACAO: str = "condensacao_origens"
CAMPO_CONDENSADA_POR: str = "condensada_por"
CAMPO_CONDENSADA_POR_PAPEL: str = "condensada_por_papel"


@dataclass(frozen=True)
class Condensacao:
    """A prosa que condensa uma sessão, venha da Sessao ou de uma Note legada.

    `id` é o do nó que a guarda: o da própria Sessao na forma nova, o da Note
    na antiga. `anotacao` é o sufixo de ordem e proveniência que a vista cola
    no cabeçalho, e `de_agente` marca a prosa que a vista avisa não ser do humano.
    """

    id: str
    corpo: str
    anotacao: str
    de_agente: bool


def esta_encerrada(no: NoGrafo) -> bool:
    """Uma Sessão encerrada foi fechada pelo humano, pelo harness ou pela interface."""
    if no.tipo != TipoNo.SESSAO:
        return False
    status = str(no.obter_propriedade("status", StatusSessao.ATIVA.value))
    return status == StatusSessao.CONCLUIDA.value


def localizar_condensacao(id_sessao: str, view: GrafoView) -> Condensacao | None:
    """A condensação da sessão: a da Sessao, se ela a tem, senão a Note legada mais recente."""
    sessao = view.obter_no(id_sessao)
    if sessao is not None and sessao.tipo == TipoNo.SESSAO:
        nova = _condensacao_da_sessao(sessao)
        if nova is not None:
            return nova
    nota = _nota_de_condensacao(id_sessao, view)
    return None if nota is None else _condensacao_da_nota(nota)


def _condensacao_da_sessao(sessao: NoGrafo) -> Condensacao | None:
    """O corpo gravado na Sessao por `condensar_sessao`, com quem o escreveu; None se ela não tem."""
    corpo = str(sessao.obter_propriedade(CAMPO_CONDENSACAO, "")).strip()
    if not corpo:
        return None
    autor = str(sessao.obter_propriedade(CAMPO_CONDENSADA_POR, "")).strip()
    papel = str(sessao.obter_propriedade(CAMPO_CONDENSADA_POR_PAPEL, "")).strip()
    assinatura = f"{autor} ({papel})" if autor and papel else autor
    return Condensacao(
        id=sessao.id,
        corpo=corpo,
        anotacao=f" (por {assinatura})" if assinatura else "",
        de_agente=papel not in ("", PapelAutor.HUMANO.value),
    )


def _condensacao_da_nota(nota: NoGrafo) -> Condensacao:
    """A Note legada vista como condensação, com a ordem e a proveniência dela."""
    return Condensacao(
        id=nota.id,
        corpo=str(nota.obter_propriedade(CAMPO_CORPO, "")).strip() or nota.rotulo,
        anotacao=f"{anotar_ordem(nota)}{anotar_proveniencia(nota)}",
        de_agente=nota.proveniencia.eh_de_agente,
    )


def _nota_de_condensacao(id_sessao: str, view: GrafoView) -> NoGrafo | None:
    """A Note de condensação mais recente produzida pela sessão, se um agente a escreveu."""
    produzidos = (
        view.obter_no(aresta.destino_id)
        for aresta in view.obter_arestas_saida(id_sessao, TipoAresta.PRODUZ)
    )
    candidatas = [no for no in produzidos if no is not None and _eh_condensacao_de(no, id_sessao)]
    if not candidatas:
        return None
    return max(candidatas, key=lambda no: (no.ordem.seq_criacao, no.id))


def _eh_condensacao_de(no: NoGrafo, id_sessao: str) -> bool:
    """Reconhece a Note que se declara condensação desta sessão."""
    if no.tipo != TipoNo.NOTE:
        return False
    return no.obter_propriedade(CAMPO_ACAO) == ACAO_DE_CONDENSACAO and no.obter_propriedade(CAMPO_ALVO) == id_sessao


def montar_secao_de_fechamento(sessao: NoGrafo, view: GrafoView) -> SecaoContexto:
    """Abre a vista da sessão encerrada com o que ela deixou em vigor."""
    resumo = view.obter_resumo(sessao.id)
    fechamento = resumo.fechamento if resumo is not None else FechamentoDeSubarvore()
    candidatos = (
        _grupo_de_abertura(sessao, fechamento),
        _grupo_de_condensacao(sessao, view),
        _grupo_de_nos("decisao vigente", fechamento.decisoes_vigentes, view),
        _grupo_de_nos("duvida aberta", fechamento.questoes_abertas, view),
        _grupo_de_nos("restricao", fechamento.restricoes, view),
        _grupo_de_nos("ultimo artefato", _como_tupla(fechamento.ultimo_artefato), view),
    )
    grupos = tuple(grupo for grupo in candidatos if grupo.linhas)
    return SecaoContexto(
        titulo=TITULO_FECHAMENTO,
        linhas=tuple(linha for grupo in grupos for linha in grupo.linhas),
        ordem_exibicao=ORDEM_DE_EXIBICAO_DO_FECHAMENTO,
        prioridade_retencao=PrioridadeRetencao.MEMORIA,
        ids_incluidos=tuple(id_no for grupo in grupos for id_no in grupo.ids),
        grupos=grupos,
    )


def _como_tupla(id_no: str) -> tuple[str, ...]:
    """Um identificador vazio vira tupla vazia, não um item em branco."""
    return (id_no,) if id_no else ()


def _grupo_de_abertura(sessao: NoGrafo, fechamento: FechamentoDeSubarvore) -> GrupoDeLinhas:
    """Uma linha só, para nunca ser cortada ao meio: os números e o resumo declarado."""
    substituidas = (
        f" ({fechamento.decisoes_substituidas} substituidas)" if fechamento.decisoes_substituidas else ""
    )
    partes = [
        f"{len(fechamento.decisoes_vigentes)} decisoes vigentes{substituidas}",
        f"{len(fechamento.questoes_abertas)} duvidas abertas",
        f"{len(fechamento.restricoes)} restricoes",
    ]
    resumo = str(sessao.obter_propriedade(CAMPO_RESUMO, "")).strip()
    if resumo:
        partes.append(f"resumo declarado: {resumo}")
    return GrupoDeLinhas(rotulo="balanco", linhas=("- " + " | ".join(partes),))


def _grupo_de_condensacao(sessao: NoGrafo, view: GrafoView) -> GrupoDeLinhas:
    """A prosa escrita por alguém, marcada como não confiável quando não é do humano."""
    condensacao = localizar_condensacao(sessao.id, view)
    if condensacao is None:
        return GrupoDeLinhas(rotulo="condensacao", linhas=())
    marca = f" {MARCA_DE_CONTEUDO_NAO_CONFIAVEL}" if condensacao.de_agente else ""
    # A prosa segue em várias linhas, mas cada uma citada: com '> ' na frente,
    # nenhuma delas abre seção nem cerca de código na vista.
    texto = "\n".join(f"  > {linha}" for linha in condensacao.corpo.splitlines())
    cabecalho = f"- condensacao [{em_uma_linha(condensacao.id)}]{marca}{condensacao.anotacao}"
    return GrupoDeLinhas(rotulo="condensacao", linhas=(f"{cabecalho}:\n{texto}",), ids=(condensacao.id,))


def _grupo_de_nos(rotulo: str, ids: Sequence[str], view: GrafoView) -> GrupoDeLinhas:
    """Uma linha por nó do fechamento, com a proveniência de cada um."""
    nos = tuple(no for no in (view.obter_no(id_no) for id_no in ids) if no is not None)
    return GrupoDeLinhas(
        rotulo=rotulo,
        linhas=tuple(
            f"- {rotulo}: {formatar_no_em_linha(no).removeprefix('- ')}" for no in nos
        ),
        ids=tuple(no.id for no in nos),
    )
