"""O passo do aceite: uma sessão do autor de aceite, os testes conferidos vermelhos, o commit e o registro.

Depois do plano e antes de qualquer implementação, uma sessão nova do autor de
aceite, que não é o executor, recebe a spec, os critérios e o código e escreve
os testes de aceite em `aceite/` (orquestrador/saida_do_aceite.py). O
orquestrador confere a forma e roda cada teste: todos falham agora, salvo o do
critério que o código já atendia, com a justificativa. Conferido, o
orquestrador commita os testes com a seção "Testes de aceite" do documento do
Goal e grava no livro-razão a ligação de cada critério aos seus testes. No
modo supervisionado o portão do plano vem depois deste passo: o humano aprova
junto o plano e os testes, "isto é o que vai provar que está pronto".

O commit leva só `aceite/` e o documento, pelo caminho, como o do refazer, e
o trailer `Graphow-Aceite: vermelho`: é a exceção legítima à suíte verde em
cada commit, e a medida `historico` da bancada o conta como esperado. O
que os testes escrevem ao rodar na conferência sai da área depois dela, como
o que a suíte escreve (orquestrador/suite_sem_rastro.py). Antes, o commit era
`git add -A` depois do vermelho: o código da base que, importado pelo teste,
gerava um conftest.py com hook o levava à branch, e a fatia seguinte, que
compara com o HEAD, não o recusava.

O aceite pago não se paga de novo: a saída conferida vai ao Goal
(`aceite_proposto`) antes do commit. A retomada reconhece o commit dos testes
pelo trailer `Graphow-Task: aceite-<goal>`, ou commita os arquivos que a
sessão deixou, e só abre outra sessão quando eles se perderam.
"""

from collections.abc import Mapping
from typing import Any

from graphow.core import aceite as a
from graphow.orquestrador import modelo_do_goal as m
from graphow.orquestrador.aceite_intocado import forcar_o_aceite_no_indice
from graphow.orquestrador.briefing import briefing_do_autor_de_aceite
from graphow.orquestrador.contexto_do_laco import ContextoDoGoal, MotivoDaParada, Parada
from graphow.orquestrador.documento_do_goal import caminho_do_documento, com_aceite, gravar_se_mudou
from graphow.orquestrador.esquemas import ESQUEMA_DO_ACEITE, PAPEL_AUTOR_DE_ACEITE
from graphow.orquestrador.git_do_goal import arquivos_do_commit, commit_da_fatia, descartar_mudancas, mensagem_do_orquestrador
from graphow.orquestrador.gravacao_do_aceite import AceiteParaGravar, gravar_aceite, gravar_aceite_proposto
from graphow.orquestrador.leitura_do_goal import EstadoDoGoal
from graphow.orquestrador.pedidos_do_humano import PEDIDO_REFAZER_ACEITE
from graphow.orquestrador.saida_do_aceite import (
    PASTA_DO_ACEITE,
    Rodar,
    SaidaDoAceite,
    conferir_forma,
    conferir_vermelho,
    dentro_do_aceite,
    e_cache,
    limite_de_um_teste,
)
from graphow.orquestrador.recuperacao_das_sessoes import Conferencia
from graphow.orquestrador.sessoes_de_papel import PedidoDePapel
from graphow.orquestrador.suite import ResultadoDaSuite, rodar_suite
from graphow.orquestrador.suite_sem_rastro import sem_o_que_a_suite_escreve
from graphow.orquestrador.validacao_json import validar_contra_esquema
from graphow.orquestrador.verificacao_do_marco import nos_do_plano


# O autor volta à mesma sessão duas vezes com o que não conferiu: na bancada, a
# única retomada foi gasta num problema de forma, e a contradição seguinte parou o Goal.
RETOMADAS_DO_AUTOR: int = 2


def escrever_aceite(contexto: ContextoDoGoal, estado: EstadoDoGoal) -> Parada | None:
    """Os testes de aceite já pagos, ou uma sessão do autor; commita e grava, ou diz por que não deu."""
    proposto = _aceite_ja_pago(estado)
    if proposto is None:
        descartar_mudancas(contexto.area, contexto.patch("aceite-interrompido"))
        sem_orcamento = contexto.sem_orcamento()
        if sem_orcamento is not None:
            return sem_orcamento
        proposto, problemas = _sessao_do_autor(contexto, estado)
        if proposto is None:
            return Parada(contexto.id_goal, MotivoDaParada.FALHA, _sem_aceite(contexto, problemas))
        gravar_aceite_proposto(contexto.livro, proposto)
    saida = SaidaDoAceite.de_json(proposto["saida"])
    id_do_aceite = m.id_do_aceite(contexto.id_goal, m.versao_do_plano(estado.propriedades))
    commit = _commit_do_aceite(contexto, saida, id_do_aceite=id_do_aceite)
    if commit is None:
        gravar_aceite_proposto(contexto.livro, None)
        return None
    declarados = tuple(dict.fromkeys(teste.arquivo for _, teste in saida.testes()))
    do_commit = arquivos_do_commit(contexto.area, commit)
    arquivos = tuple(dict.fromkeys([*declarados, *(a for a in do_commit if dentro_do_aceite(a) and not e_cache(a))]))
    execucoes = [dict(item) for item in proposto.get("execucoes", []) if isinstance(item, Mapping)]
    pedidos = [pedido.id for pedido in estado.pedidos_pendentes(PEDIDO_REFAZER_ACEITE)]
    atendidos = tuple(dict.fromkeys([*(str(x) for x in estado.propriedades.get(a.CAMPO_PEDIDOS_ATENDIDOS) or []), *pedidos]))
    gravar_aceite(contexto.livro, AceiteParaGravar(saida, commit, arquivos, execucoes, nos_do_plano(estado.plano or {}),
                                                   id_do_aceite=id_do_aceite, atendidos=atendidos if pedidos else (),
                                                   do_commit=do_commit, declarados=declarados))
    return None


def _sem_aceite(contexto: ContextoDoGoal, problemas: tuple[str, ...]) -> str:
    """A parada do autor que esgotou as retomadas, com as saídas do humano."""
    return (
        f"Os testes de aceite nao conferiram depois de {RETOMADAS_DO_AUTOR + 1} tentativas da sessao: " + "; ".join(problemas)
        + f". Para tentar de novo com uma orientacao: `graphow orquestrar --goal {contexto.id_goal} --refazer-aceite <criterio> "
        "--motivo \"...\"` (o autor le o motivo), ou recuse o plano com `--recusar-plano --motivo \"...\"`."
    )


def _aceite_ja_pago(estado: EstadoDoGoal) -> Mapping[str, Any] | None:
    """A saída do autor que já foi conferida e gravada no Goal, quando há."""
    proposto = estado.propriedades.get(m.CAMPO_ACEITE_PROPOSTO)
    saida = proposto.get("saida") if isinstance(proposto, Mapping) else None
    valida = isinstance(saida, Mapping) and not validar_contra_esquema(dict(saida), ESQUEMA_DO_ACEITE)
    return proposto if valida else None


def _sessao_do_autor(contexto: ContextoDoGoal, estado: EstadoDoGoal) -> tuple[dict[str, Any] | None, tuple[str, ...]]:
    """Uma sessão do autor na área; a saída conferida com as execuções vermelhas, ou os problemas."""
    guarda: dict[str, Any] = {}
    resposta = contexto.sessoes.rodar(
        PedidoDePapel(
            papel=PAPEL_AUTOR_DE_ACEITE, id_goal=contexto.id_goal, pasta=contexto.area,
            briefing=briefing_do_autor_de_aceite(estado) + _orientacao_do_humano(estado), conferir=_conferencia(contexto, estado, guarda),
            orcamento_restante_usd=contexto.restante(), retomadas=RETOMADAS_DO_AUTOR,
        )
    )
    if resposta.dados is None:
        descartar_mudancas(contexto.area, contexto.patch("aceite-recusado"))
        return None, resposta.problemas
    return {"saida": dict(resposta.dados), "execucoes": guarda.get("execucoes", [])}, ()


def _orientacao_do_humano(estado: EstadoDoGoal) -> str:
    """O que o humano pediu sobre os testes (o `--refazer-aceite` de antes de haver aceite), para o autor levar em conta."""
    pedidos = [f"- {pedido.alvo}: {pedido.motivo}" for pedido in estado.pedidos_pendentes(PEDIDO_REFAZER_ACEITE)]
    return ("\n\n## O que o humano pediu sobre os testes\n" + "\n".join(pedidos)) if pedidos else ""


def _conferencia(contexto: ContextoDoGoal, estado: EstadoDoGoal, guarda: dict[str, Any]) -> Conferencia:
    """A conferência da saída do autor: a forma, o lugar dos arquivos e o vermelho, guardando as execuções.

    O que os testes escrevem ao rodar vai a um .patch e sai da área: nem o
    commit do aceite o leva, nem a conferência seguinte o cobra do autor. Cada
    teste roda sozinho com o limite de um teste, e o comando de todos com o
    da suíte.
    """
    criterios = {str(c["id"]): str(c["verificacao"]) for c in (estado.plano or {}).get("criterios", [])}
    da_suite = contexto.opcoes.tempo_limite_da_suite_s
    rodar, rodar_um = _rodador(contexto, da_suite), _rodador(contexto, limite_de_um_teste(da_suite))

    def conferir(dados: Mapping[str, Any]) -> tuple[str, ...]:
        saida = SaidaDoAceite.de_json(dados)
        mudados = [caminho for caminho in contexto.git.caminhos_mudados() if not e_cache(caminho)]
        problemas = conferir_forma(saida, criterios, contexto.area, mudados=mudados)
        if problemas:
            return problemas
        guarda["rodadas"] = int(guarda.get("rodadas", 0)) + 1
        contexto.janela.marcar("os testes de aceite que o orquestrador rodou para conferir o vermelho deles")
        with sem_o_que_a_suite_escreve(contexto.area, contexto.patch(f"aceite-vermelho-{guarda['rodadas']}")):
            problemas, execucoes = conferir_vermelho(saida, rodar, rodar_um=rodar_um)
        guarda["execucoes"] = [execucao.em_json() for execucao in execucoes]
        return problemas

    return conferir


def _rodador(contexto: ContextoDoGoal, tempo_limite_s: float) -> Rodar:
    """O que roda um comando de aceite na área do Goal, com o limite dado e sem o `PYTHONPATH` herdado."""

    def rodar(comando: str) -> ResultadoDaSuite:
        return rodar_suite(contexto.area, comando, contexto.banco_descartavel, tempo_limite_s=tempo_limite_s, do_aceite=True)

    return rodar


def _commit_do_aceite(contexto: ContextoDoGoal, saida: SaidaDoAceite, *, id_do_aceite: str) -> str | None:
    """O commit dos testes: o que já está na branch (pelo trailer), ou o dos arquivos que a sessão deixou; None sem eles.

    Só `aceite/` e o documento do Goal entram nele; o resto da área fica fora.
    O teste que já estava na base, igual, não muda nada no git, e o commit sai
    mesmo assim, com a seção do documento (ou vazio): é ele que marca o aceite.
    """
    feito = commit_da_fatia(contexto.area, id_do_aceite, contexto.configuracao.base)
    if feito is not None:
        return feito.hash
    if not all((contexto.area / teste.arquivo).is_file() for _, teste in saida.testes()):
        return None
    documento = caminho_do_documento(contexto.configuracao.slug)
    caminho = contexto.area / documento
    if caminho.is_file():
        gravar_se_mudou(caminho, com_aceite(caminho.read_text(encoding="utf-8"), linhas_do_aceite(saida)))
    provados = ", ".join(criterio.id for criterio in saida.criterios)
    assunto = f"Escreve os testes de aceite do Goal {contexto.configuracao.slug} ({provados})"
    mensagem = mensagem_do_orquestrador(assunto, saida.resumo, id_goal=contexto.id_goal, id_task=id_do_aceite, aceite_vermelho=True)
    forcar_o_aceite_no_indice(contexto.area)
    return contexto.commitar(mensagem, vazio_permitido=True, caminhos=(PASTA_DO_ACEITE, documento))


def linhas_do_aceite(saida: SaidaDoAceite) -> list[str]:
    """A seção dos testes de aceite no documento do Goal: o comando e o que prova cada critério."""
    linhas = [f"Comando de aceite: `{saida.comando_aceite}`. O executor nao altera estes arquivos.", ""]
    for criterio in saida.criterios:
        provas = [f"`{teste.arquivo}::{teste.nome}`" for teste in criterio.testes]
        provas += [f"checagem {n}: {passo}" for n, passo in enumerate(criterio.checagem, start=1)]
        atendido = f" (o codigo ja atendia: {criterio.ja_atendido})" if criterio.ja_atendido else ""
        linhas.append(f"- **{criterio.id}**{atendido}: " + "; ".join(provas))
    return linhas
