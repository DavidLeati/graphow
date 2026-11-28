"""T5f: o Goal fechado abre a vista pelo fechamento, e o Projeto o resume numa linha recuada."""

from graphow.context.fechamento_do_goal import goal_fechado
from graphow.context.materializer import MaterializadorContexto, RequisicaoVista
from graphow.core.models import NoGrafo
from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.kernel.write_kernel import WriteKernel
from tests.kernel.apoio_da_memoria_do_goal import COMMIT, aprendizado, aresta, contido, kernel_da_memoria_do_goal, propriedade, submeter

TITULO: str = "Fechamento do Goal"
INTEGRADO: str = "f" * 40
ORCAMENTO: int = 1500
SECAO_SEGUINTE: str = "\n## "


def _vista(kernel: WriteKernel, id_alvo: str = "goal", orcamento: int = ORCAMENTO) -> str:
    """O texto da vista do planejador sobre o alvo."""
    requisicao = RequisicaoVista(id_alvo=id_alvo, papel=PapelAutor.PLANEJADOR, orcamento_tokens=orcamento)
    return MaterializadorContexto().materializar(requisicao, kernel.obter_view()).conteudo_formatado


def _titulos(conteudo: str) -> list[str]:
    """Os títulos de seção da vista, na ordem em que aparecem."""
    return [linha[3:] for linha in conteudo.splitlines() if linha.startswith("## ")]


def _trabalho_do_goal(decisoes: int = 1, duvidas: int = 1, restricoes: int = 1, achados: int = 1) -> WriteKernel:
    """O Goal autônomo com o trabalho do humano e do laço, ainda aberto."""
    kernel = kernel_da_memoria_do_goal()
    humano = [
        *(item for i in range(decisoes) for item in contido(f"dec-{i}", TipoNo.DECISION, {"motivo": f"motivo {i}"}) ),
        *(item for i in range(duvidas) for item in contido(f"q-{i}", TipoNo.QUESTION, {"pergunta": f"duvida {i}?", "status": "aberta"})),
        *(item for i in range(restricoes) for item in contido(f"res-{i}", TipoNo.DECISION, {"motivo": "dono", "tipo": "restricao"})),
    ]
    assert submeter(kernel, humano, PapelAutor.HUMANO).sucesso
    ocupado = [item for i in range(2, 2 + achados) for item in (*contido(f"achado-{i}", TipoNo.ACHADO, {"gravidade": "acompanhamento", "estado": "pendente"}),
                                                              aresta(f"achado-{i}", "goal-ev", TipoAresta.DERIVA_DE))]
    assert submeter(kernel, ocupado).sucesso
    return kernel


def _fechar(kernel: WriteKernel, promovendo: tuple[str, ...] = ()) -> WriteKernel:
    """A verificação final limpa e o lote que fecha o Goal, promovendo os aprendizados dados."""
    verificacao = {"acao": "verificacao_do_goal", "numero": 2, "final": True, "veredito": "aprovado", "commit_do_codigo": "abc123", "commit": COMMIT,
                   "pareceres": [{"id": "C1", "no": "goal-crit", "veredito": "atende", "prova": "aceite verde"}]}
    prova = [propriedade("goal", "ponta_do_ramo", {"commit": "abc123", "commit_do_codigo": "abc123"}),
             *contido("goal-crit", TipoNo.CRITERIO, {"codigo": "C1", "texto": "c", "verificacao": "teste"}), aresta("goal-crit", "goal", TipoAresta.ESCOPA),
             *contido("ver-final", TipoNo.EVIDENCE, verificacao), aresta("ver-final", "goal", TipoAresta.DERIVA_DE)]
    assert submeter(kernel, prova).sucesso
    fecha = [propriedade("goal", "integrado_em", INTEGRADO), propriedade("goal", "status", "concluido")]
    for id_aprendizado in promovendo:
        fecha += [aresta(id_aprendizado, "proj", TipoAresta.VALE_PARA), propriedade(id_aprendizado, "promovido_por", "graphow-orquestrar"),
                  propriedade(id_aprendizado, "promovido_por_papel", "orquestrador"), propriedade(id_aprendizado, "promovido_no_goal", "goal")]
    recibo = submeter(kernel, fecha)
    assert recibo.sucesso, recibo.mensagem
    return kernel


def _goal_fechado() -> WriteKernel:
    """O Goal fechado com um aprendizado promovido e outro à espera (o do outro modo: a promoção nunca veio)."""
    kernel = _trabalho_do_goal()
    assert submeter(kernel, [*aprendizado("apr-p"), *aprendizado("apr-e")]).sucesso
    return _fechar(kernel, ("apr-p",))


def test_goal_fechado_abre_pelo_fechamento_com_os_seis_itens_nominal() -> None:
    """T5f.1: a primeira seção é o fechamento, com decisao, duvida, restricao, commit, verificacao final e aprendizados."""
    conteudo = _vista(_goal_fechado())

    assert _titulos(conteudo)[0].startswith(TITULO)
    fechamento = conteudo.split(f"## {TITULO}", 1)[1].split(SECAO_SEGUINTE, 1)[0]
    assert "decisao vigente: [dec-0]" in fechamento
    assert "duvida aberta" in fechamento and "[q-0]" in fechamento
    assert "restricao" in fechamento and "[res-0]" in fechamento
    assert f"ultimo commit: {INTEGRADO}" in fechamento
    assert "verificacao final" in fechamento and "[ver-final]" in fechamento
    assert "[apr-p]" in fechamento and "promovido a proj" in fechamento
    assert "[apr-e]" in fechamento and "espera promocao" in fechamento


def test_goal_aberto_nao_abre_pelo_fechamento_nominal() -> None:
    """T5f.2: o Goal que ainda não fechou não ganha a seção, e a vista fica como era."""
    kernel = _trabalho_do_goal()
    assert submeter(kernel, aprendizado("apr-p")).sucesso

    assert TITULO not in _vista(kernel)


def test_so_o_goal_concluido_com_integrado_em_conta_como_fechado_limite() -> None:
    """O fechamento é do Goal que o laço integrou: `concluido` sozinho, ou `integrado_em` sozinho, segue com a vista de hoje."""
    def goal(**propriedades: str) -> NoGrafo:
        return NoGrafo(id="g", tipo=TipoNo.GOAL, rotulo="g", propriedades=propriedades)

    assert goal_fechado(goal(status="concluido", integrado_em=INTEGRADO))
    assert not goal_fechado(goal(status="concluido"))
    assert not goal_fechado(goal(status="em_andamento", integrado_em=INTEGRADO))
    assert not goal_fechado(NoGrafo(id="s", tipo=TipoNo.SESSAO, rotulo="s", propriedades={"status": "concluido", "integrado_em": INTEGRADO}))


def test_fechamento_do_goal_cabe_inteiro_em_1500_tokens_nominal() -> None:
    """T5f.3: 5 decisões, 3 dúvidas, 2 restrições, 6 achados e 3 aprendizados: a seção vem sem corte."""
    kernel = _trabalho_do_goal(decisoes=5, duvidas=3, restricoes=2, achados=6)
    assert submeter(kernel, [*aprendizado("apr-1"), *aprendizado("apr-2"), *aprendizado("apr-3")]).sucesso
    conteudo = _vista(_fechar(kernel, ("apr-1", "apr-2")))

    fechamento = conteudo.split(f"## {TITULO}", 1)[1].split(SECAO_SEGUINTE, 1)[0]
    esperados = [f"[dec-{i}]" for i in range(5)] + [f"[q-{i}]" for i in range(3)] + [f"[res-{i}]" for i in range(2)] + [f"[apr-{i}]" for i in (1, 2, 3)]
    assert [item for item in esperados if item not in fechamento] == []
    assert "[ver-final]" in fechamento and INTEGRADO in fechamento
    assert "omitid" not in fechamento and "mais " not in fechamento


def test_vista_do_projeto_da_a_linha_recuada_ao_goal_fechado_nominal() -> None:
    """T5f.4: o Goal fechado traz data, commit, verificação e número de aprendizados embaixo; o aberto fica numa linha."""
    kernel = _goal_fechado()
    conteudo = _vista(kernel, "proj", 4000)

    goals = conteudo.split("## Goals do Projeto", 1)[1].split(SECAO_SEGUINTE, 1)[0].splitlines()
    fechado = goals[goals.index(next(linha for linha in goals if linha.startswith("- [goal] "))) + 1]
    assert fechado.startswith("  ")
    assert INTEGRADO[:10] in fechado and "verificacao" in fechado and "2 aprendizados" in fechado
    aberto = goals.index(next(linha for linha in goals if linha.startswith("- [goal-b] ")))
    assert not goals[aberto + 1 :] or not goals[aberto + 1].startswith("  ")


def test_o_aprendizado_retirado_aparece_como_retirado_e_nao_como_a_espera_edge_case() -> None:
    """T5o1.3: a proposta que a conferencia retirou sai como retirada, com a verificacao, e nao como `espera promocao`."""
    kernel = _trabalho_do_goal()
    assert submeter(kernel, [*aprendizado("apr-r"), *aprendizado("apr-e"), propriedade("apr-r", "retirado_na_verificacao", 2)]).sucesso
    _fechar(kernel)

    fechamento = _vista(kernel).split(f"## {TITULO}", 1)[1].split(SECAO_SEGUINTE, 1)[0]

    retirado = next(linha for linha in fechamento.splitlines() if "[apr-r]" in linha)
    assert "retirado na verificacao 2" in retirado and "espera promocao" not in retirado
    assert "espera promocao" in next(linha for linha in fechamento.splitlines() if "[apr-e]" in linha)
