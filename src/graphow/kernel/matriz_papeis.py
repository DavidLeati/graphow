"""O que só o humano escreve num Projeto e num Aprendizado.

O contrato do orquestrador (kernel/papel_do_orquestrador.py) recusa a escrita
destas propriedades, na criação e depois dela. A matriz de criação, de edição
e de arestas por papel de agente saiu com os papéis: nenhum agente escreve.
"""

from graphow.core.modo_do_projeto import PROPRIEDADE_GOVERNANCA_ANTIGA, PROPRIEDADE_MODO_DO_PROJETO

# O alcance de um Aprendizado é a promoção: quem o escrevesse promoveria o
# próprio aprendizado.
PROPRIEDADES_DE_APRENDIZADO_RESERVADAS_AO_HUMANO: frozenset[str] = frozenset({"alcance"})

# O nível de autonomia amplia o que se cria no projeto, o `modo` diz se o laço
# do orquestrador espera o humano nos portões ou segue sozinho, e a
# `governanca` antiga ainda decide o modo quando o Projeto não tem `modo`
# (a conversão lê o preset dela). Quem as escreve é o humano, sem exceção: é o
# meta-portão.
PROPRIEDADES_DE_PROJETO_RESERVADAS_AO_HUMANO: frozenset[str] = frozenset(
    {"nivel_autonomia", PROPRIEDADE_GOVERNANCA_ANTIGA, PROPRIEDADE_MODO_DO_PROJETO}
)
