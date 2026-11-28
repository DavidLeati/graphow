"""As propostas de aprendizado no lote da verificação (T5c): o Aprendizado de cada uma e a marca da retirada.

No marco final, cada proposta vira um `Aprendizado` que o Goal contém
(`contem`), derivado (`deriva_de`) da origem que ela cita, com o `como_aplicar`
e o número da verificação. Cada id de `retirados` ganha o número da verificação
que o retirou, e o fechamento não o promove. Tudo vai no mesmo lote da
verificação (orquestrador/gravacao_da_verificacao.py): como cada verificação
grava um lote só, a retomada de uma sessão que falhou no schema não duplica
nada. Nunca se grava `alcance` nem `vale_para`: promover é do fechamento
(autônomo) ou do dono.

Fora do marco final o laço descarta as propostas e as retiradas, e a Evidence
da verificação guarda quantas foram.
"""

from collections.abc import Mapping
from typing import Any

from graphow.core.types import TipoAresta, TipoNo
from graphow.kernel.patch_models import ItemPatch
from graphow.orquestrador import modelo_do_goal as m
from graphow.orquestrador.livro_razao import LivroRazaoDoGoal, aresta, propriedade
from graphow.orquestrador.propostas_de_aprendizado import PropostaDeAprendizado
from graphow.orquestrador.saida_do_verificador import Verificacao


def ids_dos_aprendizados(id_goal: str, numero: int, verificacao: Verificacao, *, propoe: bool) -> list[str]:
    """Os ids dos Aprendizados que a verificação cria: nenhum fora do marco final."""
    return [m.id_do_aprendizado(id_goal, numero, indice) for indice, _ in enumerate(verificacao.propostas if propoe else (), start=1)]


def contagem_descartada(verificacao: Verificacao, *, propoe: bool) -> dict[str, Any]:
    """O que a Evidence guarda das propostas e retiradas descartadas fora do marco final; vazio quando nada se descartou."""
    descartadas = {} if propoe else {"propostas": len(verificacao.propostas), "retiradas": len(verificacao.retirados)}
    return {m.CAMPO_PROPOSTAS_DESCARTADAS: descartadas} if any(descartadas.values()) else {}


def operacoes_das_propostas(livro: LivroRazaoDoGoal, verificacao: Verificacao, numero: int, *, propoe: bool) -> list[ItemPatch]:
    """Os Aprendizados e as retiradas do lote, só no marco final."""
    if not propoe:
        return []
    ids = ids_dos_aprendizados(livro.id_goal, numero, verificacao, propoe=propoe)
    criados = [item for id_, proposta in zip(ids, verificacao.propostas, strict=True) for item in _aprendizado(livro, id_, proposta, numero=numero)]
    return [*criados, *(propriedade(id_, m.CAMPO_RETIRADO_NA_VERIFICACAO, numero) for id_ in verificacao.retirados)]


def _aprendizado(livro: LivroRazaoDoGoal, id_no: str, proposta: PropostaDeAprendizado, *, numero: int) -> list[ItemPatch]:
    """O Aprendizado da proposta, pendurado no Goal e derivado da origem que ela cita."""
    propriedades: Mapping[str, Any] = {
        "afirmacao": proposta.afirmacao, "como_aplicar": proposta.como_aplicar, m.CAMPO_PROPOSTO_NA_VERIFICACAO: numero,
    }
    return [*livro.contido(id_no, TipoNo.APRENDIZADO, proposta.afirmacao, propriedades=propriedades),
            aresta(id_no, proposta.origem, TipoAresta.DERIVA_DE)]
