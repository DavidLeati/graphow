"""Testes do vocabulário da ontologia que a interface consulta em vez de copiar."""

from graphow.core.types import StatusQuestion, StatusSessao, StatusTask, TipoAresta, TipoNo
from graphow.kernel.schema_gate import SchemaGate
from graphow.web.ontologia_publica import montar_ontologia_publica


def test_toda_aresta_da_ontologia_e_publicada_nominal() -> None:
    """Um tipo de aresta ausente aqui some do seletor da tela sem aviso."""
    publicada = montar_ontologia_publica()

    assert set(publicada["arestas"]) == {tipo.value for tipo in TipoAresta}


def test_tipos_publicados_sao_so_os_da_escrita_e_os_legados_vem_a_parte_nominal() -> None:
    """T4i2.7: a tela oferece para criar o que a escrita aceita; Setor, Note, Constraint, Run e Governanca vao em `tipos_legados`."""
    publicada = montar_ontologia_publica()

    assert set(publicada["tipos_no"]) == {
        "Projeto", "Goal", "Criterio", "Decision", "Task", "Artifact", "Evidence", "Achado", "Question", "Sessao", "Aprendizado",
    }
    assert set(publicada["tipos_legados"]) == {"Setor", "Note", "Constraint", "Run", "Governanca"}
    assert set(publicada["tipos_no"]) | set(publicada["tipos_legados"]) == {tipo.value for tipo in TipoNo}
    assert not set(publicada["tipos_no"]) & set(publicada["tipos_legados"])


def test_o_que_a_tela_oferece_para_criar_o_portao_aceita_nominal() -> None:
    """T4i2.7: cada tipo oferecido nao e recusado como legado, e cada legado e."""
    from graphow.kernel.composicao import montar_kernel_em_memoria
    from tests.apoio_do_livro import no, submeter

    publicada = montar_ontologia_publica()
    for tipo in publicada["tipos_legados"]:
        recibo = submeter(montar_kernel_em_memoria(), (no("x", tipo),))
        assert recibo.modo_de_falha == "tipo_legado", tipo
    for tipo in publicada["tipos_no"]:
        recibo = submeter(montar_kernel_em_memoria(), (no("x", tipo),))
        assert recibo.modo_de_falha != "tipo_legado", tipo


def test_pares_publicados_sao_os_que_o_portao_aplica_nominal() -> None:
    """A tela sugere exatamente o que o SchemaGate aceita — nem mais, nem menos."""
    publicada = montar_ontologia_publica()["arestas"]

    for tipo, pares in SchemaGate.PARES_ARESTAS_PERMITIDOS.items():
        esperados = {(origem.value, destino.value) for origem, destino in pares}
        assert {tuple(par) for par in publicada[tipo.value]} == esperados, tipo


def test_status_publicados_seguem_os_enums_do_nucleo_edge_case() -> None:
    """Caso de borda: um status novo no núcleo precisa aparecer no seletor do inspetor."""
    status = montar_ontologia_publica()["status"]

    assert status["Task"] == [valor.value for valor in StatusTask]
    assert status["Question"] == [valor.value for valor in StatusQuestion]
    assert status["Sessao"] == [valor.value for valor in StatusSessao]


def test_goal_publica_o_vocabulario_pendente_em_andamento_concluido_nominal() -> None:
    """A tela do Goal oferece só o ciclo que o Goal tem: sem revisão nem bloqueio, que são da Task."""
    status = montar_ontologia_publica()["status"]

    assert status["Goal"] == ["pendente", "em_andamento", "concluido"]
    assert set(status["Goal"]) <= set(status["Task"])
