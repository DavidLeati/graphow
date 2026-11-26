"""As oito ferramentas do gerente e do humano, com o schema completo: tipo e descrição em cada propriedade.

Todo objeto é fechado (`additionalProperties: false`), também o de dentro das
listas, e o servidor confere os argumentos contra o `inputSchema` antes de
chamar o manipulador (mcp/validacao_dos_argumentos.py): o campo a mais volta
recusado com o nome dele e a lista dos aceitos. O papel e o ramo não são
argumentos: o papel vem da sessão e o ramo é o principal.
"""

from collections.abc import Mapping
from typing import Any

from graphow.core import aceite as a

Definicao = dict[str, Any]


def _texto(descricao: str) -> dict[str, Any]:
    return {"type": "string", "description": descricao}


def _texto_cheio(descricao: str) -> dict[str, Any]:
    """Texto que nao pode ser vazio nem so espacos (o validador confere o `minLength` sem as pontas)."""
    return {"type": "string", "minLength": 1, "description": descricao}


def _inteiro(descricao: str) -> dict[str, Any]:
    return {"type": "integer", "description": descricao}


def _escolha(valores: tuple[str, ...], descricao: str) -> dict[str, Any]:
    return {"type": "string", "enum": list(valores), "description": descricao}


def _lista(item: Mapping[str, Any], descricao: str) -> dict[str, Any]:
    return {"type": "array", "items": dict(item), "description": descricao}


def _objeto(propriedades: Mapping[str, Any], obrigatorias: tuple[str, ...] = ()) -> dict[str, Any]:
    return {"type": "object", "additionalProperties": False, "required": list(obrigatorias), "properties": dict(propriedades)}


def _ferramenta(nome: str, descricao: str, propriedades: Mapping[str, Any], *, obrigatorias: tuple[str, ...] = ()) -> Definicao:
    return {"name": nome, "description": descricao, "inputSchema": _objeto(propriedades, obrigatorias)}


STATUS_DA_QUESTAO: tuple[str, ...] = ("aberta", "respondida", "descartada")
CRITERIO = _objeto(
    {
        "codigo": _texto("Codigo do criterio: C1, C2..."),
        "texto": _texto_cheio("O criterio por extenso, verificavel."),
        "verificacao": _escolha(a.VERIFICACOES_DE_CRITERIO, "Como se prova: por teste ou por checagem."),
    },
    ("codigo", "texto", "verificacao"),
)
DECISAO = _objeto(
    {
        "texto": _texto_cheio("A decisao ou a restricao, por extenso."),
        "motivo": _texto_cheio("Por que."),
        "tipo": _escolha(a.TIPOS_DA_DECISION, "decisao (padrao) ou restricao."),
    },
    ("texto", "motivo"),
)

DEFINICOES_DO_GERENTE_E_DO_HUMANO: list[Definicao] = [
    _ferramenta(
        "ler_vista",
        "Le o contexto de um no (Projeto, Goal, Task, Sessao) sob um orcamento de tokens. Numa Sessao traz os 'Aprendizados Aplicaveis'.",
        {
            "id_alvo": _texto("ID do no a ler."),
            "orcamento_tokens": _inteiro("Limite de tokens da vista; padrao 1500."),
            "escopo": _escolha(("tudo", "ativo"), "'ativo' poda para o que esta perto de trabalho aberto; padrao 'tudo'."),
            "raio_do_escopo": _inteiro("Saltos a partir do trabalho aberto com escopo 'ativo'; padrao 1."),
        },
        obrigatorias=("id_alvo",),
    ),
    _ferramenta("expandir_no", "Devolve a ficha completa de um no e as arestas que chegam e saem dele.", {"id_no": _texto("ID do no.")}, obrigatorias=("id_no",)),
    _ferramenta(
        "buscar",
        "Busca textual ranqueada em rotulos e propriedades; devolve 'total' e 'truncado'.",
        {
            "termo": _texto("Texto a buscar."),
            "tipos_no": _lista({"type": "string"}, "Tipos de no a considerar, como Goal ou Decision."),
            "limite": _inteiro("Quantos resultados, no maximo 50; padrao 5."),
            "escopo": _escolha(("tudo", "ativo"), "'ativo' busca perto de trabalho aberto; padrao 'tudo'."),
            "raio_do_escopo": _inteiro("Saltos a partir do trabalho aberto com escopo 'ativo'; padrao 1."),
        },
        obrigatorias=("termo",),
    ),
    _ferramenta(
        "responder_questao",
        "Responde uma Question e destrava a Task que ela bloqueia. E do humano.",
        {"id_questao": _texto("ID da Question."), "resposta": _texto("A resposta, por extenso.")},
        obrigatorias=("id_questao", "resposta"),
    ),
    _ferramenta(
        "definir_goal",
        "Cria ou atualiza um Goal num lote so, sob o Projeto do repositorio: criterios, decisoes e restricoes pendem do Goal. "
        "Criar exige repositorio, titulo e criterios e recusa titulo ja usado no Projeto (use id_goal). "
        "Atualizar exige id_goal; o Goal adotado pelo orquestrador tem a spec fixada e recusa.",
        {
            "repositorio": _texto("Pasta dentro do repositorio; acha ou cria o Projeto. So para criar."),
            "id_goal": _texto("Goal a atualizar. Omitido, cria um Goal novo."),
            "titulo": _texto_cheio("Titulo do Goal."),
            "descricao": _texto("O que o Goal pede."),
            "criterios": _lista(CRITERIO, "Criterios de aceite; ao criar, ao menos um."),
            "decisoes": _lista(DECISAO, "Decisoes e restricoes do Goal."),
            "fora_do_escopo": _lista({"type": "string"}, "O que ficou de fora, item a item, com o motivo."),
            "em_aberto": _texto("O que segue em aberto."),
        },
    ),
    _ferramenta(
        "registrar_decisao",
        "Grava uma Decision (ou restricao) num Goal que ja existe.",
        {
            "id_goal": _texto("ID do Goal."),
            "texto": _texto_cheio("A decisao, por extenso."),
            "motivo": _texto_cheio("Por que."),
            "tipo": _escolha(a.TIPOS_DA_DECISION, "decisao (padrao) ou restricao."),
            "substitui": _texto("ID da Decision que esta substitui."),
        },
        obrigatorias=("id_goal", "texto", "motivo"),
    ),
    _ferramenta(
        "questoes",
        "Lista as duvidas de um Goal ou de um repositorio. Com aguardar_segundos, volta quando houver uma aberta ou o prazo acabar. "
        "Exige id_goal ou repositorio.",
        {
            "id_goal": _texto("Goal cujas duvidas listar."),
            "repositorio": _texto("Pasta dentro do repositorio: lista as duvidas dos Goals do Projeto dele."),
            "status": _escolha(STATUS_DA_QUESTAO, "So as duvidas neste status."),
            "aguardar_segundos": {"type": "number", "description": "Espera ate esse prazo, no maximo 300, por uma duvida aberta."},
        },
    ),
    _ferramenta(
        "aprovar_plano",
        "Aprova o plano e os testes de aceite do Goal, no commit deles: o portao do graphow orquestrar. E do humano.",
        {"id_goal": _texto("ID do Goal parado no portao do plano.")},
        obrigatorias=("id_goal",),
    ),
]

NOMES_DAS_OITO: frozenset[str] = frozenset(definicao["name"] for definicao in DEFINICOES_DO_GERENTE_E_DO_HUMANO)
