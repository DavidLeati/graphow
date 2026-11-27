"""Versão declarada do vocabulário da ontologia e a impressão digital que a checa.

Cada evento do log carregava autor, papel e origem, e nenhuma indicação de qual
vocabulário estava em vigor quando ele foi escrito. Um log de anos atrás, relido
depois que um tipo mudou de nome, projeta silenciosamente errado. A versão viaja
no evento; a assinatura existe para que ela não possa mentir.
"""

import hashlib
from collections.abc import Mapping

from graphow.core.types import (
    NivelAutonomiaProjeto,
    OrigemEvento,
    PapelAutor,
    StatusQuestion,
    StatusSessao,
    StatusTask,
    TipoAresta,
    TipoNo,
)

# 1.1.0: a Sessao ganha ciclo de vida declarado (`StatusSessao`), o tipo
# `Aprendizado` e a aresta `vale_para` entram como memória de longo prazo, e
# `deriva_de` passa a admitir Evidence e Artifact como origem de uma Note.
# 1.2.0: a aresta `orienta` liga a Decision à Task ou ao Goal em que ela vale,
# `deriva_de` passa a admitir a Evidence que avalia um Artifact ou uma Task, o
# planejador registra Evidence de leitura de código, e a Evidence que declara
# localização (`arquivo`, `linhas`, `trecho`) precisa declará-la inteira.
# 1.3.0: entram o tipo `Governanca`, raiz como o Projeto e exclusiva do humano,
# em que nenhuma aresta toca, e o papel `arbitro`, a quem a política de
# governança entrega os gestos que tira do humano.
# 1.4.0: a localização de uma Evidence ganha a forma de fonte genérica
# (`fonte`, `local`, `trecho`), para o fato que não mora num arquivo com linhas.
# 1.5.0: entra o escopo governado. As arestas `motivada_por`, `acompanha`,
# `integra` e `desfaz` dizem de onde cada Task nasceu, o plano aprovado vira
# propriedade do Goal (`planos`), e a política ganha os gestos `aprovar_plano` e
# `responder_desvio` e as leituras `limiar_desvio_por_raiz`,
# `limiar_desvio_por_goal` e `teto_expansao`. Os portões de escopo valem só
# para eventos desta versão em diante.
# 1.6.0: entra o papel `orquestrador`, o laço em código do `graphow orquestrar`
# que grava o livro-razão do Goal no lugar dos agentes, e `deriva_de` passa a
# admitir a Evidence que verifica um Goal inteiro.
# 1.7.0: entra o aceite no centro. Os tipos `Criterio` (o critério de aceite,
# que escopa o Goal, com o tipo de verificação e o estado que as verificações
# lhe dão) e `Achado` (o problema que uma verificação achou, com a gravidade que
# o código decide), e a aresta `fere`, do achado ao critério ou à decisão que
# ele toca. `deriva_de` passa a admitir o achado que deriva da verificação, a
# fatia de correção que deriva do achado e o commit dos testes de aceite que
# deriva do critério. A Constraint `criterio_aceite` dos Goals antigos segue legível.
# 2.0.0: a ontologia da escrita é o livro-razão (Projeto, Goal, Criterio,
# Decision, Task, Artifact, Evidence, Achado e Question) e a memória (Sessao e
# Aprendizado). Constraint, Note, Setor, Run e Governanca viram legado: o
# SchemaGate recusa criá-los, e ler, editar e remover o que já existe segue. A
# Sessao pende do Projeto por `contem` e só produz Aprendizado, Evidence e
# Decision; `vale_para` só chega ao Projeto; saem da tabela de pares o
# `contem` por Setor, o `ocorreu_em`, o `produz` para o resto, as quatro
# arestas do escopo e as ligações da Note. Nenhum termo saiu dos enums, e por
# isso a assinatura declarada não muda.
VERSAO_ONTOLOGIA: str = "2.0.0"

# Os tipos que a escrita aceita criar: os nove do livro-razão e os dois da
# memória (`Sessao` e `Aprendizado`). Os cinco que saíram de uso seguem no enum
# `TipoNo`, porque o replay converte o texto gravado no enum, e saem só daqui:
# o SchemaGate recusa criá-los, e ler, editar e remover o que já existe segue.
TIPOS_DA_ESCRITA: frozenset[TipoNo] = frozenset(
    {
        TipoNo.PROJETO, TipoNo.GOAL, TipoNo.CRITERIO, TipoNo.DECISION, TipoNo.TASK,
        TipoNo.ARTIFACT, TipoNo.EVIDENCE, TipoNo.ACHADO, TipoNo.QUESTION,
        TipoNo.SESSAO, TipoNo.APRENDIZADO,
    }
)
TIPOS_LEGADOS: frozenset[TipoNo] = frozenset(TipoNo) - TIPOS_DA_ESCRITA

# O que usar no lugar de cada tipo legado, dito na recusa.
USO_NO_LUGAR_DO_LEGADO: Mapping[TipoNo, str] = {
    TipoNo.SETOR: "o Projeto do repositorio, e a Sessao pende dele por 'contem'",
    TipoNo.NOTE: "Evidence para o fato, Decision para a escolha e condensar_sessao para o resumo da sessao",
    TipoNo.CONSTRAINT: "um Criterio sob o Goal, para o que o aceite confere, ou uma Decision, para a regra de negocio",
    TipoNo.RUN: "a telemetria da sessao, que nao e no do grafo; o que a execucao entregou vai num Artifact e numa Evidence",
    TipoNo.GOVERNANCA: "a propriedade 'modo' do Projeto",
}

# As arestas pelas quais um nó contém outro. Existem três recortes divergentes
# de "hierarquia" espalhados pelo código — `politicas` usa {decompoe, produz},
# `mapeamento_escopo` usa {contem, produz}, `fila_trabalho` usa {produz,
# decompoe} — e nenhum deles é o fecho completo. Esta é a definição canônica,
# usada pelo rollup de subárvore. Migrar os três recortes é mudança de
# comportamento e pede commit próprio, com teste fixando o atual antes.
ARESTAS_DE_CONTENCAO: frozenset[TipoAresta] = frozenset(
    {TipoAresta.CONTEM, TipoAresta.PRODUZ, TipoAresta.DECOMPOE}
)

# Eventos gravados antes de a ontologia ser versionada. Marcá-los com a versão
# corrente seria afirmar o que ninguém verificou.
VERSAO_ONTOLOGIA_DESCONHECIDA: str = "0"

TAMANHO_DA_ASSINATURA: int = 12


def calcular_assinatura_da_ontologia() -> str:
    """Impressão digital do vocabulário: muda quando um termo entra, sai ou muda."""
    termos = (
        *(f"no:{tipo.value}" for tipo in TipoNo),
        *(f"aresta:{tipo.value}" for tipo in TipoAresta),
        *(f"papel:{papel.value}" for papel in PapelAutor),
        *(f"origem:{origem.value}" for origem in OrigemEvento),
        *(f"task:{status.value}" for status in StatusTask),
        *(f"question:{status.value}" for status in StatusQuestion),
        *(f"sessao:{status.value}" for status in StatusSessao),
        *(f"autonomia:{nivel.value}" for nivel in NivelAutonomiaProjeto),
    )
    digestao = hashlib.sha256("|".join(sorted(termos)).encode("utf-8")).hexdigest()
    return digestao[:TAMANHO_DA_ASSINATURA]


# Fixada à mão de propósito: alterar o vocabulário sem tocar aqui derruba o teste
# de qualidade, e a decisão de subir a versão volta a ser de quem mexeu.
ASSINATURA_DECLARADA: str = "2ab238f00215"
