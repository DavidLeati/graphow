"""A conferência da saída do verificador: os pareceres que faltam, os repetidos e os achados que tocam o que a verificação não julga.

Roda sobre a saída que já passou no schema (orquestrador/validacao_json.py) e
devolve os problemas à mesma sessão, retomada, antes de qualquer gravação.
Mora apartada de `saida_do_verificador.py`, que guarda a saída tipada.
"""

from collections.abc import Sequence

from graphow.orquestrador.saida_do_verificador import ParecerDaDiferenca, Verificacao


def conferir_verificacao(
    verificacao: Verificacao, criterios: Sequence[str], decisoes: Sequence[str], *, conhecidos: Sequence[str] | None = None,
    diferencas: Sequence[tuple[str, str]] = (), conferidos: Sequence[str] = (), excedentes: Sequence[str] = (),
) -> tuple[str, ...]:
    """Um parecer por critério, por decisão e por diferença de configuração pedidos, e achado que toca só o que pode tocar.

    O que o achado pode tocar é o que a verificação julga, ou, quando dito, os
    critérios já entregues e as decisões (`conhecidos`). Na conferência, um
    parecer por achado conferido, e o `persiste` cita um conferido ou um
    excedente do teto. Os comandos vêm do stream.
    """
    dados = [parecer.id for parecer in verificacao.criterios]
    dadas = [parecer.id for parecer in verificacao.decisoes]
    tocaveis = set(conhecidos) if conhecidos is not None else {*criterios, *decisoes}
    return (
        *(f"falta o parecer do criterio {id_c}" for id_c in criterios if id_c not in dados),
        *(f"falta o parecer da decisao {id_d}" for id_d in decisoes if id_d not in dadas),
        *(f"parecer {id_p} repetido" for id_p in sorted({i for i in dados + dadas if (dados + dadas).count(i) > 1})),
        *(
            f"o achado '{achado.titulo}' toca {id_c}, que nao e criterio nem decisao desta verificacao"
            for achado in verificacao.achados for id_c in achado.toca if id_c not in tocaveis
        ),
        *_conferir_diferencas(verificacao.diferencas, diferencas),
        *_conferir_os_conferidos(verificacao, conferidos, excedentes),
    )


def _conferir_os_conferidos(verificacao: Verificacao, conferidos: Sequence[str], excedentes: Sequence[str]) -> tuple[str, ...]:
    """Um parecer por conferido, sem repetir nem inventar, e o `persiste` só com um conferido que persiste ou um excedente."""
    dados = [parecer.achado for parecer in verificacao.conferidos]
    corrigidos = set(verificacao.confirmados)
    return (
        *(f"falta o parecer do achado conferido {id_a} (corrigido ou persiste)" for id_a in conferidos if id_a not in dados),
        *(f"parecer do achado conferido {id_a} repetido" for id_a in sorted({i for i in dados if dados.count(i) > 1})),
        *(f"o parecer de {id_a} nao corresponde a nenhum achado conferido" for id_a in dados if id_a not in conferidos),
        *(f"o achado '{achado.titulo}' persiste {achado.persiste}, que nao e achado conferido nem excedente do teto"
          for achado in verificacao.achados if achado.persiste and achado.persiste not in (*conferidos, *excedentes)),
        *(f"o achado '{achado.titulo}' persiste {achado.persiste}, e o parecer dele diz corrigido"
          for achado in verificacao.achados if achado.persiste in corrigidos),
    )


def _conferir_diferencas(dados: Sequence[ParecerDaDiferenca], pedidas: Sequence[tuple[str, str]]) -> tuple[str, ...]:
    """Um parecer por diferença pedida, sem repetir e sem parecer de diferença que o pedido não trouxe."""
    chaves = [parecer.chave for parecer in dados]
    return (
        *(f"falta o parecer da diferenca de configuracao do teste {teste} de {criterio or 'todos'}"
          for criterio, teste in pedidas if (criterio, teste) not in chaves),
        *(f"parecer da diferenca do teste {teste} de {criterio or 'todos'} repetido"
          for criterio, teste in sorted({c for c in chaves if chaves.count(c) > 1})),
        *(f"o parecer da diferenca do teste {teste} de {criterio or 'todos'} nao corresponde a nenhuma diferenca do pedido"
          for criterio, teste in chaves if (criterio, teste) not in pedidas),
    )
