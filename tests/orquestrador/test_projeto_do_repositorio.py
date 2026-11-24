"""O Projeto do Goal é o repositório: dois repositórios de mesmo nome são dois, e o ambiente do hook vira o do repositório."""

from pathlib import Path

import pytest

from graphow.core.models import NoGrafo
from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.harness.ambiente_padrao import AmbientePadrao, GarantidorDeAmbientePadrao
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.kernel.rastreio_projeto import RastreadorProjetoAncestral
from graphow.kernel.write_kernel import WriteKernel
from graphow.orquestrador.contexto_do_laco import MotivoDaParada, OpcoesDoLaco
from graphow.projection.graph_view import GrafoView
from graphow.projection.projeto_do_repositorio import VARIAVEL_DO_PROJETO

from tests.orquestrador.apoio_git import criar_repositorio
from tests.orquestrador.apoio_laco import Bancada, montar_bancada
from tests.orquestrador.test_retomada import roteiro_farto


def _projetos(view: GrafoView) -> list[NoGrafo]:
    """Os Projetos do grafo, em ordem de id."""
    return sorted(view.listar_nos_por_tipo(TipoNo.PROJETO), key=lambda no: no.id)


def _projeto_do_goal(view: GrafoView, id_goal: str) -> str:
    """O Projeto que contém o Goal, subindo pela contenção."""
    return RastreadorProjetoAncestral().rastrear(id_goal, view.estado) or ""


def _ids_dos_goals(view: GrafoView) -> list[str]:
    """Os ids dos Goals do grafo, em ordem."""
    return sorted(no.id for no in view.listar_nos_por_tipo(TipoNo.GOAL))


def _submeter_como_humano(kernel: WriteKernel, operacoes: list[ItemPatch]) -> None:
    """O que o gerente (o humano) grava antes de o orquestrador conduzir."""
    dados = DadosPropostaPatch(autor="david", papel=PapelAutor.HUMANO, operacoes=tuple(operacoes), justificativa="gerente")
    recibo = kernel.submeter_patch(PropostaPatch.criar(dados))
    assert recibo.sucesso, recibo.mensagem


def _projeto_do_humano(kernel: WriteKernel, id_projeto: str) -> None:
    """Um Projeto que o humano criou, sem `repositorio`."""
    valor = {"id": id_projeto, "tipo": TipoNo.PROJETO.value, "rotulo": id_projeto, "propriedades": {}}
    _submeter_como_humano(kernel, [ItemPatch(OperacaoPatch.ADD, f"/nos/{id_projeto}", valor)])


def _goal_do_gerente_no_setor(kernel: WriteKernel, id_setor: str) -> None:
    """O Goal do gerente: uma Sessao do humano no Setor, e o Goal que ela produz."""
    def no(id_no: str, tipo: TipoNo) -> ItemPatch:
        return ItemPatch(OperacaoPatch.ADD, f"/nos/{id_no}", {"id": id_no, "tipo": tipo.value, "rotulo": id_no, "propriedades": {}})

    def aresta(origem: str, destino: str, tipo: TipoAresta) -> ItemPatch:
        valor = {"id": f"{tipo.value}-{origem}-{destino}", "origem_id": origem, "destino_id": destino, "tipo": tipo.value}
        return ItemPatch(OperacaoPatch.ADD, f"/arestas/{valor['id']}", valor)

    _submeter_como_humano(kernel, [
        no("sessao-gerente", TipoNo.SESSAO), aresta(id_setor, "sessao-gerente", TipoAresta.CONTEM),
        no("goal-gerente", TipoNo.GOAL), aresta("sessao-gerente", "goal-gerente", TipoAresta.PRODUZ),
    ])


def _goal_do_gerente_no_projeto(kernel: WriteKernel, id_projeto: str) -> None:
    """O Goal do gerente na forma nova: o Projeto o contém por `contem`, sem Sessao nem Setor."""
    valor = {"id": "goal-gerente", "tipo": TipoNo.GOAL.value, "rotulo": "goal-gerente", "propriedades": {}}
    contem = {"id": f"contem-{id_projeto}-goal-gerente", "origem_id": id_projeto, "destino_id": "goal-gerente", "tipo": TipoAresta.CONTEM.value}
    _submeter_como_humano(kernel, [ItemPatch(OperacaoPatch.ADD, "/nos/goal-gerente", valor),
                                   ItemPatch(OperacaoPatch.ADD, f"/arestas/{contem['id']}", contem)])


def _criar_goal(bancada: Bancada, repositorio: Path) -> None:
    """Cria o Goal da spec no repositório; o orçamento zero para o laço antes de qualquer sessão."""
    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, repositorio, OpcoesDoLaco(orcamento_usd=0.0))
    assert parada.motivo == MotivoDaParada.ORCAMENTO, parada.mensagem


def test_dois_repositorios_com_o_mesmo_nome_de_pasta_dao_dois_projetos_nominal(tmp_path: Path) -> None:
    """T4f2.1: `a/brinquedo` e `b/brinquedo` são repositórios diferentes, e cada Goal fica no Projeto do seu."""
    bancada = montar_bancada(tmp_path, roteiro_farto())
    outro = criar_repositorio(tmp_path / "outro" / "brinquedo", {"README.md": "# outro\n"})

    _criar_goal(bancada, bancada.repositorio)
    _criar_goal(bancada, outro)

    view = bancada.kernel.obter_view()
    goals = _ids_dos_goals(view)
    assert len(goals) == 2 and len(_projetos(view)) == 2
    assert _projeto_do_goal(view, goals[0]) != _projeto_do_goal(view, goals[1])


def test_o_ambiente_do_hook_vira_o_projeto_do_repositorio_na_primeira_escrita_nominal(tmp_path: Path) -> None:
    """T4f2.6: o Projeto que o hook criou para a pasta recebe o Goal e a propriedade `repositorio`, sem nascer outro."""
    bancada = montar_bancada(tmp_path, roteiro_farto())
    GarantidorDeAmbientePadrao(bancada.kernel).garantir(AmbientePadrao.do_diretorio(str(bancada.repositorio)))
    assert [no.proveniencia.papel for no in _projetos(bancada.kernel.obter_view())] == [PapelAutor.SISTEMA.value]

    _criar_goal(bancada, bancada.repositorio)

    view = bancada.kernel.obter_view()
    projetos = _projetos(view)
    assert [no.id for no in projetos] == ["proj-brinquedo"]
    assert Path(str(projetos[0].obter_propriedade("repositorio"))) == bancada.repositorio.resolve()
    assert _projeto_do_goal(view, "goal-soma") == "proj-brinquedo"


def test_a_variavel_declara_o_projeto_do_goal_novo_nominal(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """T4f2.4: com `GRAPHOW_PROJETO`, o Goal da spec mora no Projeto declarado, e o repositório não ganha outro."""
    bancada = montar_bancada(tmp_path, roteiro_farto())
    _projeto_do_humano(bancada.kernel, "proj-do-humano")
    monkeypatch.setenv(VARIAVEL_DO_PROJETO, "proj-do-humano")

    _criar_goal(bancada, bancada.repositorio)

    view = bancada.kernel.obter_view()
    assert [no.id for no in _projetos(view)] == ["proj-do-humano"]
    assert _projeto_do_goal(view, "goal-soma") == "proj-do-humano"


def test_a_variavel_com_id_que_nao_existe_para_sem_criar_o_goal_edge_case(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Caso de borda: o id declarado que não existe para com a mensagem, antes de criar Goal ou abrir sessão."""
    bancada = montar_bancada(tmp_path, roteiro_farto())
    monkeypatch.setenv(VARIAVEL_DO_PROJETO, "proj-que-nao-existe")

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, OpcoesDoLaco())

    assert parada.motivo == MotivoDaParada.FALHA
    assert VARIAVEL_DO_PROJETO in parada.mensagem and "proj-que-nao-existe" in parada.mensagem
    assert _ids_dos_goals(bancada.kernel.obter_view()) == [] and bancada.chamadas() == []


def test_o_goal_do_gerente_no_projeto_do_hook_adota_o_repositorio_na_primeira_chamada_nominal(tmp_path: Path) -> None:
    """T4f2.6 na adoção (T4f4): o Goal do gerente que o Projeto do hook contém, ao ser adotado, grava `repositorio` no Projeto."""
    bancada = montar_bancada(tmp_path, roteiro_farto())
    GarantidorDeAmbientePadrao(bancada.kernel).garantir(AmbientePadrao.do_diretorio(str(bancada.repositorio)))
    _goal_do_gerente_no_projeto(bancada.kernel, "proj-brinquedo")

    parada = bancada.orquestrador().rodar("goal-gerente", OpcoesDoLaco(orcamento_usd=0.0), bancada.repositorio)

    view = bancada.kernel.obter_view()
    projeto = view.obter_no("proj-brinquedo")
    assert parada.motivo == MotivoDaParada.ORCAMENTO, parada.mensagem
    assert projeto is not None and Path(str(projeto.obter_propriedade("repositorio"))) == bancada.repositorio.resolve()
    assert [no.id for no in _projetos(view)] == ["proj-brinquedo"]


def test_o_goal_do_gerente_de_antes_e_adotado_sem_gravar_o_repositorio_no_projeto_edge_case(tmp_path: Path) -> None:
    """T4f4: o Goal do gerente da forma antiga (Sessao do humano num Setor, `produz`) é adotado sem Sessao nova; o Projeto
    acima não o contém por `contem`, o contrato do orquestrador não o enxerga, e a adoção o deixa sem `repositorio`."""
    bancada = montar_bancada(tmp_path, roteiro_farto())
    setor = GarantidorDeAmbientePadrao(bancada.kernel).garantir(AmbientePadrao.do_diretorio(str(bancada.repositorio)))
    _goal_do_gerente_no_setor(bancada.kernel, setor)

    parada = bancada.orquestrador().rodar("goal-gerente", OpcoesDoLaco(orcamento_usd=0.0), bancada.repositorio)

    view = bancada.kernel.obter_view()
    projeto = view.obter_no("proj-brinquedo")
    assert parada.motivo == MotivoDaParada.ORCAMENTO, parada.mensagem
    assert projeto is not None and not projeto.obter_propriedade("repositorio")
    assert not view.contem_no("orq-sessao-goal-gerente")
