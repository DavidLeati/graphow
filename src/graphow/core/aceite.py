"""O vocabulário do aceite no centro: o que o kernel e o orquestrador leem e escrevem do Critério, do Achado e da verificação.

Não são termos da ontologia (o SchemaGate não valida propriedades), mas o
kernel lê estes nomes para recusar o fechamento do Goal sem verificação limpa
no commit atual (kernel/fechamento_do_goal.py), e o orquestrador os escreve
(orquestrador/). Ficam aqui, no núcleo, para o kernel não depender do
orquestrador e as duas pontas não divergirem.
"""

# A Evidence de verificação do Goal: a ação que a identifica, o número dela na
# ordem do Goal, o marco que ela verifica e se é a verificação final, sobre o
# Goal inteiro.
ACAO_DA_VERIFICACAO: str = "verificacao_do_goal"
CAMPO_ACAO: str = "acao"
CAMPO_NUMERO: str = "numero"
CAMPO_MARCO: str = "marco"
CAMPO_FINAL: str = "final"
CAMPO_VEREDITO: str = "veredito"
CAMPO_COMMIT: str = "commit"
# O commit do código: o último commit que mudou algo além do documento do Goal.
# O orquestrador commita as pendências no documento depois de verificar, e esse
# commit não muda o que foi verificado.
CAMPO_COMMIT_DO_CODIGO: str = "commit_do_codigo"
# Os pareceres da verificação, um por critério e por decisão: o código (C1), o
# nó do livro-razão, o veredito e a prova.
CAMPO_PARECERES: str = "pareceres"
CAMPO_NO_DO_PARECER: str = "no"
VEREDITO_LIMPO: str = "aprovado"
VEREDITO_COM_BLOQUEANTE: str = "rejeitado"

# No Goal: a ponta da branch do Goal, como o orquestrador a viu no git, com o
# commit do código dela; e o plano, com o nó de cada critério.
CAMPO_PONTA_DO_RAMO: str = "ponta_do_ramo"
# Na ponta: os commits do código de antes de um rebase que não mudou arquivo
# que um critério cobre. A verificação feita num deles vale para a ponta.
CAMPO_EQUIVALENTE_A: str = "equivalente_a"
CAMPO_PLANO: str = "plano"
CAMPO_CRITERIOS_DO_PLANO: str = "criterios"
CAMPO_CONDUCAO: str = "orquestracao"

# O Critério: o código, o texto, como se prova e o estado que as verificações lhe dão.
CAMPO_CODIGO: str = "codigo"
CAMPO_TEXTO: str = "texto"
CAMPO_VERIFICACAO: str = "verificacao"
CAMPO_ESTADO: str = "estado"
VERIFICACAO_POR_TESTE: str = "teste"
VERIFICACAO_POR_CHECAGEM: str = "checagem"
VERIFICACOES_DE_CRITERIO: tuple[str, ...] = (VERIFICACAO_POR_TESTE, VERIFICACAO_POR_CHECAGEM)
ESTADO_PENDENTE: str = "pendente"
VEREDITO_QUE_ATENDE: str = "atende"
VEREDITO_PARCIAL: str = "parcial"
VEREDITO_NAO_ATENDE: str = "nao_atende"
VEREDITOS_DE_CRITERIO: tuple[str, ...] = (VEREDITO_QUE_ATENDE, VEREDITO_PARCIAL, VEREDITO_NAO_ATENDE)
ESTADOS_DO_CRITERIO: tuple[str, ...] = (ESTADO_PENDENTE, *VEREDITOS_DE_CRITERIO)
# O que o orquestrador escreve no Critério que o gerente gravou: o resto do nó é do humano.
CAMPO_TESTES_DE_ACEITE: str = "testes_de_aceite"
CAMPO_CHECAGEM: str = "checagem"
CAMPO_JA_ATENDIDO: str = "ja_atendido"
CAMPO_COMMIT_DO_ACEITE: str = "commit_do_aceite"
# O Criterio que um replanejamento pedido pelo humano tirou do plano: a
# Decision do humano que o tirou e o motivo. O kernel o deixa fora do fechamento
# só quando a Decision é do humano.
CAMPO_RETIRADO: str = "retirado"
PROPRIEDADES_DERIVADAS_DO_CRITERIO: frozenset[str] = frozenset(
    {CAMPO_ESTADO, CAMPO_TESTES_DE_ACEITE, CAMPO_CHECAGEM, CAMPO_JA_ATENDIDO, CAMPO_COMMIT_DO_ACEITE, CAMPO_RETIRADO}
)

# A Decision: o `tipo` diz se ela é uma decisão ou uma restrição, e a Decision sem
# `tipo` é decisão. A restrição é o papel que era da Constraint: a spec do Goal e
# a vista a leem ao lado da Constraint antiga, que segue legível. O SchemaGate
# não valida propriedade: o `tipo` é convenção, lida por quem monta a spec e a vista.
CAMPO_TIPO_DA_DECISION: str = "tipo"
TIPO_DECISAO: str = "decisao"
TIPO_RESTRICAO: str = "restricao"
TIPOS_DA_DECISION: tuple[str, ...] = (TIPO_DECISAO, TIPO_RESTRICAO)

# O Goal que o `definir_goal` grava: o fora do escopo (lista de textos) e o que ficou em aberto (texto)
# são propriedades dele, lidas pela spec do Goal ao lado da Constraint `fronteira` do gerente antigo.
CAMPO_FORA_DO_ESCOPO: str = "fora_do_escopo"
CAMPO_EM_ABERTO: str = "em_aberto"

# O Achado: a gravidade que o código decide, e o estado. O bloqueante nasce
# aberto, fica corrigido quando a fatia de correção entrega e resolvido quando
# uma conferência o dá por corrigido e a verificação do marco sai limpa (o que
# persistiu, quando o achado que o repete se encerra); o humano pode descartá-lo. O
# acompanhamento nasce pendente e fica como pendência visível do Goal.
CAMPO_GRAVIDADE: str = "gravidade"
GRAVIDADE_BLOQUEANTE: str = "bloqueante"
GRAVIDADE_ACOMPANHAMENTO: str = "acompanhamento"
GRAVIDADES: tuple[str, ...] = (GRAVIDADE_BLOQUEANTE, GRAVIDADE_ACOMPANHAMENTO)
ESTADO_ABERTO: str = "aberto"
ESTADO_CORRIGIDO: str = "corrigido"
ESTADO_RESOLVIDO: str = "resolvido"
ESTADO_DESCARTADO: str = "descartado"
ESTADO_DO_ACOMPANHAMENTO: str = "pendente"
ESTADOS_QUE_ENCERRAM_O_BLOQUEANTE: frozenset[str] = frozenset({ESTADO_RESOLVIDO, ESTADO_DESCARTADO})

# A revisão da fatia de risco: a Evidence de onde derivam os Achados dela.
ACAO_DA_REVISAO_DE_RISCO: str = "revisao_de_risco"
# As transições do Achado que dizem por quê: o commit da correção (do
# orquestrador) e o motivo do descarte (do humano).
CAMPO_COMMIT_DA_CORRECAO: str = "commit_da_correcao"
CAMPO_MOTIVO_DO_DESCARTE: str = "motivo_do_descarte"

# No Goal: o que só o orquestrador escreve (a ponta, a condução, o plano e os
# testes de aceite), e o fechamento. O humano não conclui o Goal do aceite: ele
# o cancela, com o motivo.
CAMPO_ACEITE: str = "aceite"
CAMPO_STATUS: str = "status"
CAMPO_INTEGRADO_EM: str = "integrado_em"
# Os pedidos do humano que o laço já atendeu, e os planos que o humano recusou.
CAMPO_PEDIDOS_ATENDIDOS: str = "pedidos_atendidos"
CAMPO_PLANOS_RECUSADOS: str = "planos_recusados"
# O commit de antes de cada rebase de um commit do aceite, e o que o rebase fez dele (a aprovação e os desacordos seguem).
CAMPO_ACEITE_ANTES_DO_REBASE: str = "aceite_antes_do_rebase"
# A nota de que a base já tinha o trabalho do Goal quando o cancelamento dele foi lido (orquestrador/cancelamento_tardio.py).
CAMPO_CANCELAMENTO_TARDIO: str = "cancelamento_tardio"
PROPRIEDADES_DO_ORQUESTRADOR_NO_GOAL: frozenset[str] = frozenset(
    {CAMPO_PONTA_DO_RAMO, CAMPO_CONDUCAO, CAMPO_PLANO, CAMPO_ACEITE, CAMPO_PEDIDOS_ATENDIDOS, CAMPO_PLANOS_RECUSADOS,
     CAMPO_ACEITE_ANTES_DO_REBASE, CAMPO_CANCELAMENTO_TARDIO}
)
# O pedido do humano ao laço (descartar um Achado, mais ciclos, cancelar,
# recusar o plano, refazer um aceite): uma Decision que só o humano grava.
CAMPO_ACAO_DO_HUMANO: str = "acao_do_humano"
CAMPO_GOAL_DO_PEDIDO: str = "goal"
CAMPO_ALVO_DO_PEDIDO: str = "alvo"
# Os pedidos que tiram um critério da conta do fechamento (kernel/retirada_do_criterio.py).
ACAO_RETIRAR_CRITERIO: str = "retirar_criterio"
ACAO_RECUSAR_PLANO: str = "recusar_plano"
STATUS_CONCLUIDO: str = "concluido"
STATUS_CANCELADO: str = "cancelado"
CAMPO_MOTIVO_DO_CANCELAMENTO: str = "motivo_do_cancelamento"
