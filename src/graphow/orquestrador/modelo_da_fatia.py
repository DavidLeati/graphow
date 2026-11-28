"""O modelo da sessão do executor numa fatia: o da execução, o da correção e o que o plano sugeriu."""

from graphow.orquestrador import modelo_do_goal as m
from graphow.orquestrador.contexto_do_laco import ContextoDoGoal
from graphow.orquestrador.esquemas import PAPEL_EXECUTOR
from graphow.orquestrador.leitura_do_goal import FatiaRegistrada

# A correção de um bloqueante é o trabalho que já falhou uma vez: o padrão é o modelo mais forte (o
# `modelo_padrao` de uma chave sem papel é Opus), e `--modelo-correcao` o muda. Não é um papel (PAPEIS
# monta prompts e schemas): é só uma chave a mais dos modelos configurados.
CHAVE_DO_MODELO_DA_CORRECAO: str = "correcao"


def modelo_da_fatia(contexto: ContextoDoGoal, fatia: FatiaRegistrada) -> str:
    """O modelo do executor: o configurado, ou o que o plano sugeriu quando a configuração pede; a correção, o da chave `correcao` (Opus)."""
    if fatia.texto(m.CAMPO_CORRIGE):
        return contexto.sessoes.modelo_do_papel(CHAVE_DO_MODELO_DA_CORRECAO)
    configurado = contexto.sessoes.modelo_do_papel(PAPEL_EXECUTOR)
    return fatia.texto(m.CAMPO_MODELO) or "opus" if configurado == "sugerido" else configurado
