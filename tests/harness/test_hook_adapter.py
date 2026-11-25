"""Testes unitários para HookHarnessAdapter: as duas escritas que o hook faz, sobre a Sessao que já existe."""

from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.harness.hook_adapter import HookHarnessAdapter
from graphow.kernel.write_kernel import WriteKernel
from tests.kernel.lotes_sob_o_projeto import aresta, no, submeter


def _criar_ambiente_com_sessao(status: str = "ativa") -> tuple[WriteKernel, HookHarnessAdapter]:
    """Kernel com o Projeto e a Sessao que a primeira escrita de memória criou, e o adaptador."""
    kernel = montar_kernel_em_memoria()
    assert submeter(
        kernel, (no("proj-1", "Projeto"), no("sess-100", "Sessao", status=status), aresta("proj-1", "sess-100", "contem"))
    ).sucesso
    return kernel, HookHarnessAdapter(kernel)


def test_fim_conclui_a_sessao_e_grava_o_resumo_declarado_nominal() -> None:
    """O fim passa a Sessao a `concluida`; o resumo vai junto quando alguém o declarou."""
    kernel, adapter = _criar_ambiente_com_sessao()

    assert adapter.registrar_fim_sessao("sess-100", "Concluído com sucesso") is True

    sessao = kernel.obter_view("main").obter_no("sess-100")
    assert sessao is not None
    assert sessao.obter_propriedade("status") == "concluida"
    assert sessao.obter_propriedade("resumo") == "Concluído com sucesso"


def test_fim_de_sessao_que_nao_existe_falha_sem_criar_nada_edge_case() -> None:
    """Caso de borda: o adaptador não cria a Sessao; escrever no status de um nó que não existe é recusado."""
    kernel, adapter = _criar_ambiente_com_sessao()
    antes = len(kernel.repositorio.ler_eventos("main"))

    assert adapter.registrar_fim_sessao("sess-fantasma") is False
    assert not kernel.obter_view("main").contem_no("sess-fantasma")
    assert len(kernel.repositorio.ler_eventos("main")) == antes


def test_reabertura_devolve_a_sessao_a_ativa_nominal() -> None:
    """O ambiente retoma sessões que o fim já encerrou; o adaptador as reabre."""
    kernel, adapter = _criar_ambiente_com_sessao()
    adapter.registrar_fim_sessao("sess-100")

    assert adapter.registrar_reabertura_sessao("sess-100") is True
    assert kernel.obter_view("main").obter_no("sess-100").obter_propriedade("status") == "ativa"


def test_fim_sem_resumo_nao_escreve_resumo_vazio_edge_case() -> None:
    """Caso de borda: sem resumo declarado, a propriedade nem nasce; gravar o vazio apagava o do humano."""
    kernel, adapter = _criar_ambiente_com_sessao()

    adapter.registrar_fim_sessao("sess-100")

    sessao = kernel.obter_view("main").obter_no("sess-100")
    assert sessao.obter_propriedade("status") == "concluida"
    assert sessao.obter_propriedade("resumo") is None
