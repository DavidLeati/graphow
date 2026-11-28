"""A leitura que já existe acha o Projeto do Aprendizado que pende do Goal (T5b.4, T5b.5 e T5b.6)."""

from datetime import datetime, timezone

from graphow.context.alcance_do_aprendizado import projeto_de_origem, projetos_de_alcance
from graphow.context.memoria import aprendizados_vigentes
from graphow.context.pendencias_de_memoria import aprendizados_por_promover, vigentes_no_alcance
from graphow.core.types import TipoAresta, TipoNo
from graphow.kernel.write_kernel import WriteKernel
from tests.kernel.apoio_da_memoria_do_goal import COMMIT, aprendizado, aresta, contido, kernel_da_memoria_do_goal, propriedade, submeter


def _com_o_aprendizado_do_goal() -> WriteKernel:
    """O Goal autônomo com o aprendizado `apr` pendurado nele, ainda sem promoção."""
    kernel = kernel_da_memoria_do_goal()
    assert submeter(kernel, aprendizado()).sucesso
    return kernel


def _fechar_promovendo(kernel: WriteKernel) -> None:
    """A verificação final limpa e o lote que fecha o Goal e promove o aprendizado ao Projeto."""
    verificacao = {"acao": "verificacao_do_goal", "numero": 2, "final": True, "veredito": "aprovado", "commit_do_codigo": "abc123", "commit": COMMIT,
                   "pareceres": [{"id": "C1", "no": "goal-crit", "veredito": "atende", "prova": "aceite verde"}]}
    prova = [propriedade("goal", "ponta_do_ramo", {"commit": "abc123", "commit_do_codigo": "abc123"}),
             *contido("goal-crit", TipoNo.CRITERIO, {"codigo": "C1", "texto": "c", "verificacao": "teste"}), aresta("goal-crit", "goal", TipoAresta.ESCOPA),
             *contido("ver-final", TipoNo.EVIDENCE, verificacao), aresta("ver-final", "goal", TipoAresta.DERIVA_DE)]
    assert submeter(kernel, prova).sucesso
    fecha = [propriedade("goal", "integrado_em", "f" * 40), propriedade("goal", "status", "concluido"), aresta("apr", "proj", TipoAresta.VALE_PARA)]
    recibo = submeter(kernel, fecha)
    assert recibo.sucesso, recibo.mensagem


def test_o_projeto_de_origem_do_aprendizado_do_goal_e_o_projeto_acima_dele_nominal() -> None:
    """T5b.5: Projeto contem Goal, que contem o Aprendizado: o Projeto de origem é o do Goal."""
    view = _com_o_aprendizado_do_goal().obter_view()

    assert projeto_de_origem("apr", view) == "proj"


def test_antes_da_promocao_o_aprendizado_do_goal_espera_no_projeto_dele_nominal() -> None:
    """T5b.5: o aprendizado do Goal aparece em `aprendizados_por_promover` do Projeto, e não do outro."""
    view = _com_o_aprendizado_do_goal().obter_view()

    assert "apr" in {no.id for no in aprendizados_por_promover("proj", view)}
    assert "apr" not in {no.id for no in aprendizados_por_promover("outro", view)}
    assert "apr" not in {no.id for no in aprendizados_vigentes(view, datetime.now(timezone.utc).isoformat())}


def test_depois_do_lote_que_fecha_o_aprendizado_e_vigente_so_no_projeto_do_goal_nominal() -> None:
    """T5b.4 (F5.3 no kernel): vigente no Projeto do Goal, não alcança outro Projeto e deixa de esperar promoção."""
    kernel = _com_o_aprendizado_do_goal()

    _fechar_promovendo(kernel)

    view = kernel.obter_view()
    assert "apr" in vigentes_no_alcance("proj", view)
    assert "apr" not in vigentes_no_alcance("outro", view)
    assert projetos_de_alcance(view.obter_no("apr"), view) == ("proj",)
    assert "apr" not in {no.id for no in aprendizados_por_promover("proj", view)}
