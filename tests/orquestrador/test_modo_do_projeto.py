"""T4j1.1 a T4j1.3: o `orquestrar` sem `--modo` usa o modo do Projeto, a conversão da governança antiga ou o padrão, e diz qual."""

from pathlib import Path
from typing import Any

from graphow.core.types import PapelAutor, TipoNo
from graphow.kernel.composicao import abrir_kernel_sqlite
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.orquestrador import modelo_do_goal as m
from graphow.orquestrador.contexto_do_laco import MotivoDaParada, OpcoesDoLaco
from graphow.orquestrador.leitura_do_goal import ler_estado
from graphow.orquestrador.modo_do_laco import linha_do_modo

from tests.compat.test_goals_conduzidos import _contar_eventos_sql, _rodar_cli
from tests.orquestrador.apoio_laco import Bancada, montar_bancada, roteiro_completo

PROJETO: str = "proj-brinquedo"
DO_PROJETO: str = f"modo do Projeto {PROJETO}"
ARBITRAGEM_DO_PROJETO: str = f"convertido de governanca do Projeto {PROJETO}: arbitragem_maxima"


def _projeto_do_humano(bancada: Bancada, **propriedades: Any) -> None:
    """O Projeto do repositório de brinquedo, criado pelo humano com o `modo` (ou a `governanca`) que o teste dá."""
    valor = {"id": PROJETO, "tipo": TipoNo.PROJETO.value, "rotulo": PROJETO,
             "propriedades": {"repositorio": str(bancada.repositorio.resolve()), **propriedades}}
    dados = DadosPropostaPatch(autor="david", papel=PapelAutor.HUMANO, justificativa="modo do projeto",
                               operacoes=(ItemPatch(OperacaoPatch.ADD, f"/nos/{PROJETO}", valor),))
    recibo = bancada.kernel.submeter_patch(PropostaPatch.criar(dados))
    assert recibo.sucesso, recibo.mensagem


def _modo_e_origem(bancada: Bancada) -> tuple[str, str]:
    """O modo e a origem que o Goal da spec guardou."""
    estado = ler_estado(bancada.kernel.obter_view(), "goal-soma")
    assert estado is not None and estado.configuracao is not None
    return estado.configuracao.modo, estado.configuracao.origem_do_modo


def test_projeto_em_autonomo_conduz_o_goal_no_autonomo_sem_o_modo_do_pedido_nominal(tmp_path: Path) -> None:
    """T4j1.1: `modo: autonomo` no Projeto e nenhum `--modo`: o laço aprova o plano, integra e fecha; o Goal guarda a origem."""
    bancada = montar_bancada(tmp_path, roteiro_completo())
    _projeto_do_humano(bancada, modo="autonomo")

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, OpcoesDoLaco())

    assert parada.fechou, parada.mensagem
    assert _modo_e_origem(bancada) == ("autonomo", DO_PROJETO)


def test_o_modo_do_pedido_vence_o_do_projeto_nominal(tmp_path: Path) -> None:
    """T4j1.1: com `--modo supervisionado`, o Projeto em autônomo conduz o Goal no supervisionado: para no portão do plano."""
    bancada = montar_bancada(tmp_path, roteiro_completo())
    _projeto_do_humano(bancada, modo="autonomo")

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, OpcoesDoLaco(modo="supervisionado"))

    assert parada.motivo == MotivoDaParada.AGUARDANDO_APROVACAO, parada.mensagem
    assert _modo_e_origem(bancada) == ("supervisionado", "--modo")


def test_sem_modo_no_pedido_nem_no_projeto_vale_o_supervisionado_nominal(tmp_path: Path) -> None:
    """A ordem acaba em `supervisionado`: sem os três, o laço para no plano e a origem é o padrão."""
    bancada = montar_bancada(tmp_path, roteiro_completo())
    _projeto_do_humano(bancada)

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, OpcoesDoLaco())

    assert parada.motivo == MotivoDaParada.AGUARDANDO_APROVACAO, parada.mensagem
    assert _modo_e_origem(bancada) == ("supervisionado", "padrao")


def test_governanca_antiga_do_projeto_converte_e_a_primeira_linha_diz_o_modo_e_a_origem_nominal(tmp_path: Path) -> None:
    """T4j1.2: o Projeto com preset de arbitragem converte para autônomo, e a primeira linha da execução diz o modo e de onde veio."""
    bancada = montar_bancada(tmp_path, roteiro_completo())
    _projeto_do_humano(bancada, governanca={"preset": "arbitragem_maxima"})
    linhas: list[str] = []

    parada = bancada.orquestrador(escrever_linha=linhas.append).iniciar_da_spec(bancada.spec, bancada.repositorio, OpcoesDoLaco())

    assert parada.fechou, parada.mensagem
    assert linhas[0] == f"Modo autonomo (origem: {ARBITRAGEM_DO_PROJETO})"
    assert _modo_e_origem(bancada) == ("autonomo", ARBITRAGEM_DO_PROJETO)


def test_o_resto_dos_presets_converte_para_supervisionado_nominal(tmp_path: Path) -> None:
    """T4j1.2: qualquer preset que não seja arbitragem é supervisionado, com a origem dita."""
    bancada = montar_bancada(tmp_path, roteiro_completo())
    _projeto_do_humano(bancada, governanca={"preset": "governanca_maxima"})
    linhas: list[str] = []

    parada = bancada.orquestrador(escrever_linha=linhas.append).iniciar_da_spec(bancada.spec, bancada.repositorio, OpcoesDoLaco())

    assert parada.motivo == MotivoDaParada.AGUARDANDO_APROVACAO, parada.mensagem
    assert linhas[0] == f"Modo supervisionado (origem: convertido de governanca do Projeto {PROJETO}: governanca_maxima)"


def test_a_retomada_diz_o_modo_gravado_e_o_pedido_novo_troca_a_origem_edge_case(tmp_path: Path) -> None:
    """Caso de borda: retomar sem `--modo` mantém o modo e a origem gravados; um `--modo` novo troca os dois."""
    bancada = montar_bancada(tmp_path, roteiro_completo())
    _projeto_do_humano(bancada, modo="autonomo")
    bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, OpcoesDoLaco(orcamento_usd=0.0))
    linhas: list[str] = []

    bancada.orquestrador(escrever_linha=linhas.append).rodar("goal-soma", OpcoesDoLaco(orcamento_usd=0.0))
    bancada.orquestrador(escrever_linha=linhas.append).rodar("goal-soma", OpcoesDoLaco(modo="supervisionado", orcamento_usd=0.0))

    assert linhas == [f"Modo autonomo (origem: {DO_PROJETO})", "Modo supervisionado (origem: --modo)"]
    assert _modo_e_origem(bancada) == ("supervisionado", "--modo")


def test_o_goal_do_gerente_adotado_usa_o_modo_do_projeto_nominal(tmp_path: Path) -> None:
    """T4j1.1 na adoção: o Goal do gerente, sem `--modo`, é adotado no modo do Projeto do repositório."""
    from tests.orquestrador.test_projeto_do_repositorio import _goal_do_gerente_no_projeto

    bancada = montar_bancada(tmp_path, roteiro_completo())
    _projeto_do_humano(bancada, modo="autonomo")
    _goal_do_gerente_no_projeto(bancada.kernel, PROJETO)

    bancada.orquestrador().rodar("goal-gerente", OpcoesDoLaco(orcamento_usd=0.0), bancada.repositorio)

    estado = ler_estado(bancada.kernel.obter_view(), "goal-gerente")
    assert estado is not None and estado.configuracao is not None
    assert (estado.configuracao.modo, estado.configuracao.origem_do_modo) == ("autonomo", DO_PROJETO)


def test_o_status_diz_o_modo_convertido_e_nao_grava_evento_nominal(tmp_path: Path) -> None:
    """T4j1.3: no banco aberto de novo, o `--status` mostra o modo e a origem da conversão, e o número de eventos não muda."""
    caminho = tmp_path / "dados" / "graphow.db"
    caminho.parent.mkdir()
    store, kernel = abrir_kernel_sqlite(caminho)
    bancada = montar_bancada(tmp_path, roteiro_completo())
    bancada.kernel = kernel
    _projeto_do_humano(bancada, governanca={"preset": "arbitragem_maxima"})
    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, OpcoesDoLaco(orcamento_usd=0.0))
    assert parada.motivo == MotivoDaParada.ORCAMENTO, parada.mensagem
    store.fechar()
    antes = _contar_eventos_sql(caminho)

    codigo, saida = _rodar_cli(caminho, caminho.parent, ["orquestrar", "--goal", "goal-soma", "--status"])

    assert codigo == 0 and f"Modo autonomo (origem: {ARBITRAGEM_DO_PROJETO}) | base " in saida, saida
    assert _contar_eventos_sql(caminho) == antes


def test_goal_de_antes_sem_origem_segue_com_a_linha_de_modo_de_antes_edge_case() -> None:
    """Caso de borda: a configuração gravada sem `origem_do_modo` (a de antes) lê com origem vazia e a linha não leva parêntese."""
    antiga = {"modo": "autonomo", "repositorio": "r", "area": "a", "ramo": "b", "base": "main", "slug": "soma", "orcamento_usd": 3.0}

    configuracao = m.ConfiguracaoDoGoal.de_json(antiga)

    assert configuracao.origem_do_modo == "" and linha_do_modo(configuracao) == "Modo autonomo"
    assert "origem_do_modo" in configuracao.em_json()
