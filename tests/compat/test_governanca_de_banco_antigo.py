"""T4j2.5: o banco da governança antiga abre e a aba de configurações mostra o modo convertido.

O banco antigo guarda o nó `governanca-global` e, em Projetos, a propriedade
`governanca` (com o gesto `integracao`, que saiu na fase 3), mais `ramo_base`
e `caminhos_de_colisao`, que também saíram. A política que os lia sai na fase
4: o que fica é a conversão do preset em modo (`core/modo_do_projeto.py`), que
a aba lê. Os eventos daqui são os que o kernel de antes escrevia; entram crus
num SQLite, sem passar pelos portões de hoje, que os recusariam.
"""

from http import HTTPStatus
from pathlib import Path
from typing import Any

from graphow.core.events import DadosCriacaoEvento, EventoLog, TipoEvento
from graphow.core.types import PapelAutor
from graphow.kernel.composicao import abrir_kernel_sqlite
from graphow.kernel.write_kernel import WriteKernel
from graphow.storage.sqlite_store import SQLiteEventStore
from graphow.web.dto import RequisicaoModo
from graphow.web.rest_modo_controller import ModoWebController
from tests.compat.test_banco_real import _contar_eventos_sql

GESTO_QUE_SAIU: str = "integracao"

EVENTOS_ANTIGOS: tuple[tuple[str, dict[str, Any]], ...] = (
    ("no_criado", {"id": "proj-antigo", "propriedades": {}, "rotulo": "Projeto antigo", "tipo": "Projeto"}),
    ("no_criado", {"id": "setor-antigo", "propriedades": {}, "rotulo": "Setor antigo", "tipo": "Setor"}),
    ("aresta_criada", {"destino_id": "setor-antigo", "id": "cont-setor-antigo", "origem_id": "proj-antigo", "tipo": "contem"}),
    ("no_criado", {"id": "sess-antiga", "propriedades": {}, "rotulo": "Sessao antiga", "tipo": "Sessao"}),
    ("aresta_criada", {"destino_id": "sess-antiga", "id": "cont-sess-antiga", "origem_id": "setor-antigo", "tipo": "contem"}),
    ("no_criado", {"id": "goal-antigo", "propriedades": {}, "rotulo": "Goal antigo", "tipo": "Goal"}),
    ("aresta_criada", {"destino_id": "goal-antigo", "id": "prod-goal-antigo", "origem_id": "sess-antiga", "tipo": "produz"}),
    (
        "no_criado",
        {
            "id": "governanca-global",
            "propriedades": {"personalizada": {"excluir": "arbitro", GESTO_QUE_SAIU: "arbitro"}, "preset": "personalizada"},
            "rotulo": "Governanca global",
            "tipo": "Governanca",
        },
    ),
    (
        "no_atualizado",
        {
            "id": "proj-antigo",
            "propriedades": {
                "governanca": {"personalizada": {"fechar_goal": "arbitro", GESTO_QUE_SAIU: "humano"}, "preset": "personalizada"}
            },
        },
    ),
    ("no_atualizado", {"id": "proj-antigo", "propriedades": {"ramo_base": "origin/stage"}}),
    ("no_atualizado", {"id": "proj-antigo", "propriedades": {"caminhos_de_colisao": ["**/migrations/*.py"]}}),
    ("no_atualizado", {"id": "proj-antigo", "propriedades": {"gravacao_do_gerente": "durante_alinhamento"}}),
    ("no_criado", {"id": "proj-arbitro", "propriedades": {}, "rotulo": "Projeto com arbitragem", "tipo": "Projeto"}),
    ("no_atualizado", {"id": "proj-arbitro", "propriedades": {"governanca": {"preset": "arbitragem_maxima"}}}),
    ("no_criado", {"id": "proj-herda", "propriedades": {}, "rotulo": "Projeto que herda", "tipo": "Projeto"}),
    ("no_atualizado", {"id": "proj-herda", "propriedades": {"governanca": {"preset": "herdar"}}}),
    ("no_atualizado", {"id": "goal-antigo", "propriedades": {"ramo_base": "main"}}),
    ("no_atualizado", {"id": "setor-antigo", "propriedades": {"caminhos_de_colisao": ["db/*.sql"]}}),
)


def _gravar_banco_antigo(caminho: Path) -> None:
    """Escreve os eventos antigos direto no SQLite, como o kernel de antes os deixou."""
    store = SQLiteEventStore(caminho)
    eventos = [
        EventoLog.criar(
            DadosCriacaoEvento(
                seq=seq,
                autor="humano-antigo",
                papel=PapelAutor.HUMANO,
                tipo_evento=TipoEvento(tipo),
                payload=payload,
            )
        )
        for seq, (tipo, payload) in enumerate(EVENTOS_ANTIGOS, start=1)
    ]
    store.append_eventos(eventos)
    store.fechar()


def _abrir(caminho: Path) -> tuple[SQLiteEventStore, WriteKernel, ModoWebController]:
    """O banco antigo reaberto pelo código de hoje, com o kernel e o controlador da aba."""
    store, kernel = abrir_kernel_sqlite(caminho)
    return store, kernel, ModoWebController(kernel)


def _modos(controlador: ModoWebController) -> dict[str, tuple[str, str]]:
    """O modo e a origem que a aba mostra para cada Projeto."""
    projetos = controlador.obter().corpo["projetos"]
    return {item["id_projeto"]: (item["modo"], item["origem"]) for item in projetos}


def test_a_aba_abre_o_banco_antigo_e_mostra_o_modo_convertido_nominal(tmp_path: Path) -> None:
    """T4j2.5: o preset do Projeto vence o global (`herdar` deixa valer o global); abrir não grava evento."""
    caminho = tmp_path / "antigo.db"
    _gravar_banco_antigo(caminho)
    antes = _contar_eventos_sql(caminho)
    store, kernel, controlador = _abrir(caminho)
    try:
        resposta = controlador.obter()
        modos = _modos(controlador)
        no_log = kernel.obter_estado().nos
    finally:
        store.fechar()

    assert resposta.status == HTTPStatus.OK and resposta.corpo["versao_log"] == len(EVENTOS_ANTIGOS)
    assert modos == {
        "proj-antigo": ("supervisionado", "convertido de governanca do Projeto proj-antigo: personalizada"),
        "proj-arbitro": ("autonomo", "convertido de governanca do Projeto proj-arbitro: arbitragem_maxima"),
        "proj-herda": ("supervisionado", "convertido de governanca-global: personalizada"),
    }
    assert no_log["proj-antigo"].propriedades["governanca"]["personalizada"][GESTO_QUE_SAIU] == "humano"
    assert _contar_eventos_sql(caminho) == antes


def test_gravar_o_modo_por_cima_da_governanca_antiga_nao_apaga_o_que_ficou_edge_case(tmp_path: Path) -> None:
    """Caso de borda: o modo gravado vence a conversão, e a governança e as propriedades que saíram ficam no nó."""
    caminho = tmp_path / "antigo.db"
    _gravar_banco_antigo(caminho)
    store, kernel, controlador = _abrir(caminho)
    try:
        gravada = controlador.gravar("proj-antigo", RequisicaoModo(modo="autonomo"))
        modos = _modos(controlador)
        propriedades = dict(kernel.obter_estado().nos["proj-antigo"].propriedades)
    finally:
        store.fechar()

    assert gravada.status == HTTPStatus.OK, gravada.corpo
    assert modos["proj-antigo"] == ("autonomo", "modo do Projeto proj-antigo")
    assert propriedades["governanca"]["preset"] == "personalizada"
    assert (propriedades["ramo_base"], propriedades["caminhos_de_colisao"]) == ("origin/stage", ["**/migrations/*.py"])
    assert propriedades["gravacao_do_gerente"] == "durante_alinhamento"
