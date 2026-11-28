"""Propriedades que a orquestração grava na Task, no Goal, na Evidence de revisão e na Decision de aceite.

Não são termos da ontologia: o SchemaGate não valida propriedades e a assinatura
da ontologia não as cobre. São a convenção que o orquestrador escreve por
`criar_tarefa`, que a fila de trabalho devolve e que a medição lê, declarada num
lugar só para as três pontas não divergirem.
"""

from collections.abc import Mapping
from typing import Any

# Na Task: o modelo que deve executá-la e por quê, os arquivos que ela toca
# (é o que decide o paralelismo) e, na tarefa de correção, a Evidence de
# revisão que a motivou. O critério de aceite é o `criterio_pronto` de sempre.
CAMPO_MODELO: str = "modelo"
CAMPO_ARQUIVOS_ALVO: str = "arquivos_alvo"
CAMPO_CORRIGE: str = "corrige"
CAMPO_CRITERIO_PRONTO: str = "criterio_pronto"

# Na Task: o que ela entrega. O artefato (arquivo, documento, dado) é o caso de
# sempre e vale quando falta. A ação externa é o gesto no mundo que não deixa
# arquivo para trás, como enviar um e-mail, marcar uma reunião ou publicar um
# post: quem a executa é o humano, e a prova vai numa Evidence com `fonte` e
# `resultado`.
CAMPO_ENTREGA: str = "entrega"
ENTREGA_ARTEFATO: str = "artefato"
ENTREGA_ACAO_EXTERNA: str = "acao_externa"

# No Artifact: os arquivos que o executor alterou para entregar a tarefa.
CAMPO_ARQUIVOS: str = "arquivos"

# Na Evidence do revisor: o que ele concluiu contra os critérios da tarefa.
CAMPO_VEREDITO: str = "veredito"
VEREDITO_APROVADO: str = "aprovado"

# Na Task e na Decision: a ação que o nó registra, como as de memória abaixo.
CAMPO_ACAO: str = "acao"

# Na Task que o próprio grafo abre, sem revisor, para manter a memória: condensar
# a sessão e consolidar aprendizados. O kernel as isenta do veredito de revisão
# para fechar, porque ninguém as reviria e a memória travaria.
ACAO_DE_CONDENSAR: str = "condensar_sessao"
ACAO_DE_CONSOLIDAR: str = "consolidar_aprendizados"
ACOES_ABERTAS_PELO_GRAFO: frozenset[str] = frozenset({ACAO_DE_CONDENSAR, ACAO_DE_CONSOLIDAR})

# No Aprendizado que a verificação final propôs: o número da verificação cuja conferência o retirou.
# O retirado não promove nem espera promoção: a leitura da memória não o conta como substituto.
CAMPO_RETIRADO_NA_VERIFICACAO: str = "retirado_na_verificacao"

# No Aprendizado: a marca da promoção global, que é do dono. O laço nunca a grava nem consolida o que a leva.
CAMPO_ALCANCE: str = "alcance"
ALCANCE_GLOBAL: str = "global"


def ler_textos(valor: object) -> tuple[str, ...]:
    """Lista de textos não vazios, sem repetição e na ordem dada; um texto solto vira lista de um."""
    brutos = [valor] if isinstance(valor, str) else valor if isinstance(valor, (list, tuple)) else []
    return tuple(dict.fromkeys(str(item).strip() for item in brutos if str(item).strip()))


def ler_texto(propriedades: Mapping[str, Any], chave: str) -> str:
    """O valor textual da propriedade, sem espaços nas pontas; vazio quando ausente."""
    return str(propriedades.get(chave, "") or "").strip()
