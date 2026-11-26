"""O modo de um Projeto e a conversão da governança antiga para ele.

O modo é `supervisionado` ou `autonomo`. O humano o escreve no Projeto (a
propriedade `modo`), e o `graphow orquestrar` o usa quando a chamada não diz
`--modo`. A ordem é: o `--modo` do pedido, o `modo` do Projeto, a conversão da
governança antiga e, sem nenhum dos três, `supervisionado`.

A conversão lê só propriedades, sem gravar e sem importar a política de
governança (`core/governanca.py`), que sai na fase 4: o preset de arbitragem
vira `autonomo`, e qualquer outro, `supervisionado`. O preset da `governanca`
do Projeto vence o do nó global `governanca-global`; `herdar` (ou ausente)
deixa valer o global. O `nivel_autonomia` do Projeto não decide o modo.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

MODO_SUPERVISIONADO: str = "supervisionado"
MODO_AUTONOMO: str = "autonomo"
MODOS: tuple[str, ...] = (MODO_SUPERVISIONADO, MODO_AUTONOMO)

PROPRIEDADE_MODO_DO_PROJETO: str = "modo"
# Os nomes da forma antiga, lidos só para converter (a política que os definia sai na fase 4).
ID_DO_NO_GLOBAL_ANTIGO: str = "governanca-global"
PROPRIEDADE_GOVERNANCA_ANTIGA: str = "governanca"
CHAVE_DO_PRESET: str = "preset"
PRESET_QUE_VIRA_AUTONOMO: str = "arbitragem_maxima"
PRESET_QUE_HERDA: str = "herdar"

ORIGEM_DO_PEDIDO: str = "--modo"
ORIGEM_PADRAO: str = "padrao"
PREFIXO_DA_CONVERSAO: str = "convertido de "


@dataclass(frozen=True)
class ModoEscolhido:
    """O modo que o laço usa e de onde ele veio, como fica gravado no Goal."""

    modo: str
    origem: str


def validar_modo_do_projeto(valor: Any) -> list[str]:
    """Os problemas de um `modo` de Projeto; vazio quando é um dos dois."""
    if isinstance(valor, str) and valor in MODOS:
        return []
    return [f"o valor {valor!r} não é um modo: use um de {', '.join(MODOS)}"]


def escolher_modo(
    pedido: str | None, projeto: Mapping[str, Any] | None, no_global: Mapping[str, Any] | None, *, id_projeto: str = ""
) -> ModoEscolhido:
    """O modo do Goal novo: o `--modo` do pedido, o `modo` do Projeto, a conversão ou o padrão, nesta ordem."""
    if pedido:
        return ModoEscolhido(pedido, ORIGEM_DO_PEDIDO)
    declarado = (projeto or {}).get(PROPRIEDADE_MODO_DO_PROJETO)
    if not validar_modo_do_projeto(declarado):
        return ModoEscolhido(str(declarado), f"modo do Projeto {id_projeto}".rstrip())
    return converter_governanca(no_global, projeto, id_projeto=id_projeto)


def converter_governanca(
    no_global: Mapping[str, Any] | None, projeto: Mapping[str, Any] | None, *, id_projeto: str = ""
) -> ModoEscolhido:
    """O modo equivalente à governança antiga, com a origem dita; `supervisionado` e `padrao` quando ela não diz preset.

    Recebe as propriedades do nó `governanca-global` e as do Projeto, e não
    mexe em nenhuma. O preset do Projeto vence o global.
    """
    do_projeto = _preset((projeto or {}).get(PROPRIEDADE_GOVERNANCA_ANTIGA))
    if do_projeto and do_projeto != PRESET_QUE_HERDA:
        return _convertido(do_projeto, f"governanca do Projeto {id_projeto}".rstrip())
    global_ = _preset(no_global)
    if global_:
        return _convertido(global_, ID_DO_NO_GLOBAL_ANTIGO)
    return ModoEscolhido(MODO_SUPERVISIONADO, ORIGEM_PADRAO)


def _preset(propriedades: Any) -> str:
    """O `preset` de um mapa de propriedades, vazio quando não há."""
    valor = propriedades.get(CHAVE_DO_PRESET) if isinstance(propriedades, Mapping) else None
    return valor.strip() if isinstance(valor, str) else ""


def _convertido(preset: str, de: str) -> ModoEscolhido:
    """O modo do preset: arbitragem é `autonomo`, o resto `supervisionado`; a origem diz de onde veio."""
    modo = MODO_AUTONOMO if preset == PRESET_QUE_VIRA_AUTONOMO else MODO_SUPERVISIONADO
    return ModoEscolhido(modo, f"{PREFIXO_DA_CONVERSAO}{de}: {preset}")
