"""O apoio de montagem da forma nova monta pelo kernel e grava o legado direto no log."""

from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.kernel.composicao import montar_kernel_em_memoria
from tests.apoio_do_livro import (
    aresta,
    gravar_legado,
    kernel_com_goal,
    kernel_com_goal_conduzido,
    kernel_com_sessao,
    legado_produzido_pela_sessao,
    lote_da_memoria,
    lote_do_goal,
    lote_do_projeto,
    lote_legado_projeto_setor_sessao,
    lote_sob_o_goal,
    propriedades_do_no,
    submeter,
    submeter_como_orquestrador,
)

TIPOS_DO_LIVRO = ("Criterio", "Decision", "Task", "Artifact", "Evidence", "Achado", "Question")


def test_goal_sob_o_projeto_com_o_livro_razao_do_humano_nominal() -> None:
    """Projeto, Goal e os sete tipos do livro-razão pendem pelo kernel, assinados pelo humano."""
    kernel = kernel_com_goal()
    propriedades = {
        "Criterio": {"codigo": "C1", "texto": "t", "verificacao": "teste"},
        "Artifact": {"commit": "c0ffee0000000000000000000000000000000000"},
        "Evidence": {"fonte": "chamado 1", "trecho": "x"},
        "Question": {"status": "aberta"},
        "Achado": {"gravidade": "bloqueante", "estado": "aberto"},
    }

    recibo = submeter(kernel, tuple(
        item for tipo in TIPOS_DO_LIVRO if tipo != "Achado"
        for item in lote_sob_o_goal(f"{tipo.lower()}-1", tipo, **propriedades.get(tipo, {}))
    ))

    assert recibo.sucesso, recibo.mensagem
    estado = kernel.obter_estado()
    assert estado.nos["task-1"].proveniencia.papel == "humano"
    assert estado.nos["task-1"].proveniencia.autor == "david"
    assert {f"contem-goal-{tipo.lower()}-1" for tipo in TIPOS_DO_LIVRO if tipo != "Achado"} <= set(estado.arestas)


def test_orquestrador_grava_no_goal_que_conduz_nominal() -> None:
    """O lote do orquestrador leva o Goal conduzido e fica assinado por ele."""
    kernel = kernel_com_goal_conduzido()

    recibo = submeter_como_orquestrador(kernel, lote_sob_o_goal("task-1", "Task", status="pendente"))

    assert recibo.sucesso, recibo.mensagem
    assert kernel.obter_estado().nos["task-1"].proveniencia.papel == "orquestrador"


def test_sessao_pende_do_projeto_e_produz_so_a_memoria_nominal() -> None:
    """A Sessao sob o Projeto produz Evidence, Decision e Aprendizado, e a Task fica de fora."""
    kernel = kernel_com_sessao(status="concluida")

    memoria = submeter(kernel, (
        *lote_da_memoria("ev", "Evidence", fonte="chamado 1", trecho="x"),
        *lote_da_memoria("dec", "Decision", motivo="m"),
        *lote_da_memoria("apr", "Aprendizado", afirmacao="a", como_aplicar="b"),
        aresta("apr", "ev", "deriva_de"),
    ))
    com_task = submeter(kernel, lote_sob_o_goal("t", "Task"))

    assert memoria.sucesso, memoria.mensagem
    assert not com_task.sucesso
    assert propriedades_do_no(kernel, "sess")["status"] == "concluida"
    assert {"produz-sess-ev", "produz-sess-dec", "produz-sess-apr"} <= set(kernel.obter_estado().arestas)


def test_legado_entra_no_log_sem_portao_edge_case() -> None:
    """Caso de borda: Setor, `produz` de Sessao para Task e papel de agente entram como evento e são lidos."""
    kernel = montar_kernel_em_memoria()
    gravar_legado(kernel, lote_legado_projeto_setor_sessao())

    seq = gravar_legado(kernel, legado_produzido_pela_sessao("sess", "t", "Task", status="pendente"), PapelAutor.EXECUTOR, autor="executor-1")

    estado = kernel.obter_estado()
    assert estado.nos["setor"].tipo == TipoNo.SETOR
    assert estado.arestas["produz-sess-t"].tipo == TipoAresta.PRODUZ
    assert estado.nos["t"].proveniencia.papel == "executor"
    assert estado.versao_log == seq


def test_lotes_nao_tocam_o_kernel_nominal() -> None:
    """As funções de lote só montam operações: o kernel segue vazio até alguém submeter."""
    kernel = montar_kernel_em_memoria()

    lote = (*lote_do_projeto(), *lote_do_goal())

    assert len(lote) == 3
    assert kernel.obter_estado().nos == {}
