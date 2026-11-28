"""T5c: o schema do marco intermediario nao tem os campos da proposta de aprendizado; os da cacada e da conferencia tem."""

from graphow.orquestrador.esquemas import ESQUEMA_DA_CONFERENCIA, ESQUEMA_DA_VERIFICACAO, ESQUEMA_DO_MARCO, ESQUEMA_POR_PAPEL
from graphow.orquestrador.saida_do_verificador import Verificacao
from graphow.orquestrador.validacao_json import validar_contra_esquema

from tests.orquestrador.apoio_laco import verificacao


def _proposta() -> dict[str, str]:
    """Uma proposta como o verificador a devolve."""
    return {"afirmacao": "Use o venv do repositorio", "como_aplicar": "ative antes de rodar", "origem": "art-task-soma-f1-t1"}


def test_o_schema_do_marco_nao_tem_os_campos_e_os_da_cacada_e_da_conferencia_tem_nominal() -> None:
    """T5c.3: `aprendizados` e `retirados` so existem na caçada e na conferencia, e sao opcionais."""
    assert "aprendizados" not in ESQUEMA_DO_MARCO["properties"] and "retirados" not in ESQUEMA_DO_MARCO["properties"]
    assert ESQUEMA_POR_PAPEL["marco"] is ESQUEMA_DO_MARCO
    assert "aprendizados" in ESQUEMA_DA_VERIFICACAO["properties"] and "retirados" not in ESQUEMA_DA_VERIFICACAO["properties"]
    assert {"aprendizados", "retirados"} <= set(ESQUEMA_DA_CONFERENCIA["properties"])
    assert not {"aprendizados", "retirados"} & set(ESQUEMA_DA_CONFERENCIA["required"])
    saida = {**verificacao()["saida"], "aprendizados": [_proposta()]}
    assert validar_contra_esquema(saida, ESQUEMA_DA_VERIFICACAO) == ()
    assert validar_contra_esquema(saida, ESQUEMA_DO_MARCO)


def test_a_saida_com_propostas_vira_objeto_tipado_nominal() -> None:
    """T5c.3: `Verificacao.de_json` le as propostas e os retirados; sem os campos, ficam vazios."""
    saida = {**verificacao()["saida"], "aprendizados": [_proposta()], "retirados": ["apr-x"]}

    lida, sem = Verificacao.de_json(saida), Verificacao.de_json(verificacao()["saida"])

    assert [(p.afirmacao, p.origem) for p in lida.propostas] == [("Use o venv do repositorio", "art-task-soma-f1-t1")]
    assert lida.retirados == ("apr-x",) and sem.propostas == () and sem.retirados == ()


def test_a_proposta_que_consolida_traz_substitui_opcional_e_a_comum_segue_valida_nominal() -> None:
    """T5g.2: `substitui` e uma lista de ids que so a consolidacao traz; sem ele a proposta e a de antes, e o que nao e lista e recusado."""
    consolida = {**_proposta(), "substitui": ["apr-a", "apr-b"]}
    saida = {**verificacao()["saida"], "aprendizados": [consolida, _proposta()]}

    lida = Verificacao.de_json(saida)

    assert validar_contra_esquema(saida, ESQUEMA_DA_VERIFICACAO) == ()
    assert "substitui" in ESQUEMA_DA_CONFERENCIA["properties"]["aprendizados"]["items"]["properties"]
    assert [p.substitui for p in lida.propostas] == [("apr-a", "apr-b"), ()]
    assert validar_contra_esquema({**saida, "aprendizados": [{**_proposta(), "substitui": "apr-a"}]}, ESQUEMA_DA_VERIFICACAO)

