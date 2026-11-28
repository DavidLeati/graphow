"""Como o orquestrador guarda um Goal no livro-razão: ids, propriedades e a configuração do laço.

O estado do laço não fica na memória do processo: está nos nós que o
orquestrador grava (o Goal, as fatias como Task, as dúvidas como Question, os
commits como Artifact, as verificações como Evidence) e no git da área. Rodar
de novo relê tudo daqui e segue de onde parou. Os nomes ficam num lugar só
para a escrita (orquestrador/livro_razao.py) e a leitura
(orquestrador/leitura_do_goal.py) não divergirem.
"""

from collections.abc import Mapping
from dataclasses import asdict, dataclass
from typing import Any

from graphow.core import aceite as a
from graphow.core import modo_do_projeto as modos
from graphow.core import orquestracao as orq
from graphow.core.repositorio import gerar_slug
from graphow.kernel.papel_do_orquestrador import CAMPO_APROVACAO_DO_PLANO as CAMPO_DA_APROVACAO

AUTOR_DO_ORQUESTRADOR: str = "graphow-orquestrar"

# Os modos moram em core/modo_do_projeto.py, onde o Projeto os escreve e o kernel os confere.
MODO_SUPERVISIONADO: str = modos.MODO_SUPERVISIONADO
MODO_AUTONOMO: str = modos.MODO_AUTONOMO
MODOS: tuple[str, ...] = modos.MODOS

# No Goal.
CAMPO_SPEC: str = "spec"
CAMPO_ORQUESTRACAO: str = a.CAMPO_CONDUCAO
CAMPO_PLANO: str = a.CAMPO_PLANO
# A saída do planejador já conferida, gravada antes do commit do documento e do
# plano: a retomada a reaproveita em vez de pagar outra sessão.
CAMPO_PLANO_PROPOSTO: str = "plano_proposto"
CAMPO_CICLOS: str = "ciclos_de_correcao"
# Os testes de aceite: o commit, o comando que roda só eles, os arquivos que o
# executor não toca e o aceite de cada critério. E a saída conferida do autor
# de aceite, gravada antes do commit para a retomada não pagar outra sessão.
CAMPO_ACEITE: str = "aceite"
CAMPO_ACEITE_PROPOSTO: str = "aceite_proposto"
CAMPO_PENDENCIAS: str = "pendencias"
CAMPO_INTEGRADO_EM: str = "integrado_em"
# A ponta da branch do Goal como o orquestrador a viu no git: o commit e o commit
# do código (o último que mudou algo além do documento do Goal). O kernel só
# deixa o Goal fechar com a verificação final feita nesse commit do código.
CAMPO_PONTA_DO_RAMO: str = a.CAMPO_PONTA_DO_RAMO
CAMPO_COMMIT_DO_CODIGO: str = a.CAMPO_COMMIT_DO_CODIGO
# O portão do plano do orquestrador: quem aprovou, com que papel e em que commit
# do documento do Goal. Só o humano o escreve (`--aprovar-plano`); o contrato do
# papel orquestrador o recusa (kernel/papel_do_orquestrador.py).
CAMPO_APROVACAO_DO_PLANO: str = CAMPO_DA_APROVACAO
CAMPO_STATUS: str = "status"

# Na Task de cada fatia.
CAMPO_FATIA: str = "fatia"
CAMPO_OBJETIVO: str = "objetivo"
CAMPO_CRITERIOS: str = "criterios"
CAMPO_ARQUIVOS_ALVO: str = "arquivos_alvo"
# O marco da fatia: as fatias de um marco rodam antes das do seguinte, e o
# verificador olha o marco quando todas elas fecham.
CAMPO_MARCO: str = a.CAMPO_MARCO
CAMPO_MODELO: str = "modelo"
# A fatia de risco: o planejador a marca (julgamento de domínio, mudança que
# atravessa partes), e só nela uma sessão de revisão julga o diff antes do commit.
CAMPO_RISCO: str = "risco"
CAMPO_MOTIVO_DO_RISCO: str = "motivo_do_risco"
CAMPO_ORDEM: str = "ordem"
CAMPO_TENTATIVAS: str = "tentativas"
CAMPO_FALHAS: str = "falhas"
CAMPO_ULTIMO_ERRO: str = "ultimo_erro"
CAMPO_PATCH: str = "patch_da_tentativa"
# Na Task: uma entrada por tentativa que falhou, com o número, o erro e o patch (a Note das fases 1 a 3 virou isto).
CAMPO_TENTATIVAS_QUE_FALHARAM: str = "tentativas_que_falharam"
CAMPO_PENDENCIA: str = "pendencia"
CAMPO_COMMIT: str = a.CAMPO_COMMIT
# Na fatia de correção: a Evidence de verificação de onde ela nasceu. Nome próprio,
# e não o `corrige` do escopo governado: o laço não depende das regras dele.
CAMPO_CORRIGE: str = "corrige_verificacao"
# Na fatia de correção: o Achado bloqueante que ela corrige (a Task deriva dele).
CAMPO_ACHADO: str = "achado"
# A Task do plano recusado continua no grafo, fora do plano: o pedido do humano que a substituiu.
CAMPO_SUBSTITUIDA: str = "substituida_por"
# A entrega pronta do executor que esperava a revisão de risco quando a API recusou a sessão: o .patch e a saída.
CAMPO_ENTREGA_PENDENTE: str = "entrega_pendente"
# A dúvida do executor que diz que um teste de aceite está errado: o critério dele.
CAMPO_CRITERIO_DO_TESTE: str = "criterio_do_teste"
# A fatia de correção junta os bloqueantes do ciclo: os ids de todos eles.
CAMPO_ACHADOS: str = "achados"
# Os ciclos de correção que cada marco tem antes de o laço seguir sem ele (ou, na final, parar).
MAXIMO_DE_CICLOS_DE_CORRECAO: int = 2


def achados_da_correcao(propriedades: Mapping[str, Any]) -> tuple[str, ...]:
    """Os Achados que a fatia de correção corrige: a lista, ou o único da fatia de antes do agrupamento."""
    lista = propriedades.get(CAMPO_ACHADOS)
    if isinstance(lista, list) and lista:
        return tuple(str(item) for item in lista)
    unico = str(propriedades.get(CAMPO_ACHADO) or "")
    return (unico,) if unico else ()


def id_da_revisao(id_task: str, tentativa: int) -> str:
    """O id da Evidence da revisão de risco de uma tentativa da fatia."""
    return f"rev-{id_task}-t{tentativa}"
CAMPO_CRITERIO_PRONTO: str = "criterio_pronto"

# Na Question e na Evidence.
CAMPO_PERGUNTA: str = "pergunta"
CAMPO_RESPOSTA: str = "resposta"
CAMPO_ABERTA_POR: str = "aberta_por"
CAMPO_VEREDITO: str = a.CAMPO_VEREDITO
CAMPO_CICLO: str = "ciclo"
CAMPO_NUMERO: str = a.CAMPO_NUMERO
# O tipo da verificação: a caçada, a do marco ou a conferência (orquestrador/tipo_da_verificacao.py).
CAMPO_TIPO_DA_VERIFICACAO: str = "tipo_da_verificacao"
# Na conferência, o parecer de cada achado conferido (`corrigido` ou `persiste`, com a prova).
CAMPO_CONFERIDOS: str = "conferidos"
CAMPO_FINAL: str = a.CAMPO_FINAL
CAMPO_PARECERES: str = a.CAMPO_PARECERES
ACAO_DA_VERIFICACAO: str = a.ACAO_DA_VERIFICACAO
# A Evidence da sessão de papel que mexeu no settings do hook da trava ou no `.claude/` do clone.
ACAO_DA_TRAVA_MEXIDA: str = "trava_mexida"
# A Evidence da sessão de papel em que o repositório do humano perdeu trabalho, e a da que só o viu avançar
# (orquestrador/conferencia_do_humano.py).
ACAO_DO_HUMANO_MEXIDO: str = "repositorio_do_humano_mexido"
ACAO_DO_HUMANO_QUE_AVANCOU: str = "repositorio_do_humano_avancou"

VEREDITO_LIMPO: str = a.VEREDITO_LIMPO
VEREDITO_COM_BLOQUEANTE: str = a.VEREDITO_COM_BLOQUEANTE

STATUS_PENDENTE: str = "pendente"
STATUS_EM_ANDAMENTO: str = "em_andamento"
STATUS_CONCLUIDO: str = "concluido"
STATUS_BLOQUEADO: str = "bloqueado"


@dataclass(frozen=True)
class ConfiguracaoDoGoal:
    """O que o laço precisa saber de onde e como trabalhar, gravado no Goal na primeira chamada."""

    modo: str
    repositorio: str
    area: str
    ramo: str
    base: str
    slug: str
    orcamento_usd: float
    ciclos_de_correcao: int = MAXIMO_DE_CICLOS_DE_CORRECAO
    origem_do_modo: str = ""

    def em_json(self) -> dict[str, Any]:
        """A configuração como propriedade do Goal."""
        return asdict(self)

    @classmethod
    def de_json(cls, dados: Mapping[str, Any]) -> "ConfiguracaoDoGoal":
        """A configuração lida do Goal."""
        return cls(
            modo=str(dados["modo"]), repositorio=str(dados["repositorio"]), area=str(dados["area"]),
            ramo=str(dados["ramo"]), base=str(dados["base"]), slug=str(dados["slug"]),
            orcamento_usd=float(dados["orcamento_usd"]),
            ciclos_de_correcao=int(dados.get("ciclos_de_correcao", MAXIMO_DE_CICLOS_DE_CORRECAO)),
            origem_do_modo=str(dados.get("origem_do_modo", "")),
        )


def slug_de(texto: str) -> str:
    """Identificador estável, minúsculo, sem acento nem espaço."""
    return gerar_slug(texto)


def id_do_goal(slug: str) -> str:
    """O Goal que o orquestrador cria a partir de uma spec."""
    return f"goal-{slug}"


def id_do_projeto(slug_do_repositorio: str) -> str:
    """O Projeto que as fases 1 a 3 criavam para os Goals de um repositório (hoje só quem o nomeia sem resolver o repositório)."""
    return f"orq-{slug_do_repositorio}"


PREFIXO_DA_SESSAO_DO_GOAL: str = "orq-sessao-"


def id_da_sessao(id_goal: str) -> str:
    """A Sessao que o orquestrador das fases 1 a 3 criava para o Goal; hoje só marca o Goal conduzido de antes da ontologia 2.0."""
    return f"{PREFIXO_DA_SESSAO_DO_GOAL}{id_goal}"


def id_do_criterio(slug: str, codigo: str) -> str:
    """O Criterio de um critério de aceite criado pelo plano (na fase 1, uma Constraint com o mesmo id)."""
    return f"crit-{slug}-{codigo.lower()}"


def id_da_decisao(slug: str, codigo: str) -> str:
    """A Decision de uma decisão registrada pelo plano."""
    return f"dec-{slug}-{codigo.lower()}"


def id_do_aceite(id_goal: str, versao: int = 1) -> str:
    """O que o trailer `Graphow-Task` do commit dos testes de aceite diz, e o sufixo do Artifact dele.

    O plano que o humano recusou leva junto os testes de aceite dele: o do plano
    seguinte é outra versão, com outro id, para a retomada não achar o velho.
    """
    return f"aceite-{id_goal}" if versao <= 1 else f"aceite-{id_goal}-v{versao}"


def versao_do_plano(propriedades: Mapping[str, Any]) -> int:
    """A versão do plano do Goal: um, mais um por plano que o humano recusou."""
    recusados = propriedades.get(a.CAMPO_PLANOS_RECUSADOS)
    return 1 + (len(recusados) if isinstance(recusados, list) else 0)


def slug_da_versao(slug: str, versao: int) -> str:
    """O slug com que as Tasks do plano nascem: o do Goal, e a versão a partir da segunda."""
    return slug if versao <= 1 else f"{slug}-v{versao}"


def id_da_verificacao(id_goal: str, numero: int) -> str:
    """A Evidence da verificação de número dado do Goal."""
    return f"ver-{id_goal}-{numero}"


def id_do_achado(id_goal: str, numero: int, indice: int) -> str:
    """O Achado de índice dado da verificação de número dado."""
    return f"achado-{id_goal}-v{numero}-{indice}"


def id_da_fatia(slug: str, codigo: str) -> str:
    """A Task de uma fatia do plano ou de uma correção."""
    return f"task-{slug}-{codigo.lower().replace('.', '-')}"

# No Aprendizado que a verificação final propõe (orquestrador/gravacao_das_propostas.py): o número da verificação
# que o propôs e, se uma conferência o retirou, o da que o retirou. O fechamento não promove o retirado.
CAMPO_PROPOSTO_NA_VERIFICACAO: str = "proposto_na_verificacao"
CAMPO_RETIRADO_NA_VERIFICACAO: str = orq.CAMPO_RETIRADO_NA_VERIFICACAO
# Na Evidence da verificação: os Aprendizados que ela propôs e, fora do marco final, quantas propostas e retiradas descartou.
CAMPO_APRENDIZADOS_PROPOSTOS: str = "aprendizados_propostos"
CAMPO_PROPOSTAS_DESCARTADAS: str = "propostas_descartadas"
# No Aprendizado que o lote do fechamento promove: a proveniência, no molde da promoção do MCP (kernel/portas_da_memoria.py).
CAMPO_PROMOVIDO_POR: str = "promovido_por"
CAMPO_PROMOVIDO_POR_PAPEL: str = "promovido_por_papel"
CAMPO_PROMOVIDO_NO_GOAL: str = "promovido_no_goal"


def id_do_aprendizado(id_goal: str, numero: int, indice: int) -> str:
    """O Aprendizado de índice dado que a verificação de número dado propôs."""
    return f"apr-{id_goal}-v{numero}-{indice}"
