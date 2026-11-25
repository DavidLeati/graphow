"""Testes do serviço do hook: a telemetria da sessão do humano e as duas escritas sobre a Sessao que já existe."""

from pathlib import Path
import sqlite3

from graphow.core.repositorio import texto_da_raiz
from graphow.core.types import PapelAutor, TipoNo
from graphow.harness.servico_harness import FaseDoHarness, PedidoDeCicloDeVida, ServicoHarness
from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.kernel.write_kernel import WriteKernel
from graphow.storage.telemetria_de_sessoes import RepositorioTelemetria
from tests.kernel.lotes_sob_o_projeto import aresta, no, submeter


def _servico(kernel: WriteKernel) -> tuple[ServicoHarness, RepositorioTelemetria]:
    """O serviço sobre o kernel e uma telemetria em memória."""
    telemetria = RepositorioTelemetria(sqlite3.connect(":memory:"))
    return ServicoHarness(kernel, telemetria), telemetria


def _kernel_com_sessao(status: str = "ativa") -> WriteKernel:
    """O Projeto e a Sessao que a primeira escrita de memória da sessão criou."""
    kernel = montar_kernel_em_memoria()
    operacoes = (no("proj-1", "Projeto"), no("sess-hook", "Sessao", status=status), aresta("proj-1", "sess-hook", "contem"))
    assert submeter(kernel, operacoes).sucesso
    return kernel


def _eventos(kernel: WriteKernel) -> int:
    """Quantos eventos o log do ramo principal tem."""
    return len(kernel.repositorio.ler_eventos("main"))


def _repositorio_de_teste(tmp_path: Path, nome: str) -> str:
    """Uma pasta com `.git`, como o repositório em que o hook roda."""
    (tmp_path / nome / ".git").mkdir(parents=True)
    return str(tmp_path / nome)


def test_fim_conclui_a_sessao_que_existe_e_grava_o_resumo_declarado_nominal() -> None:
    """O fim do hook deixa o status da Sessao coerente no canvas, com o resumo de quem o declarou."""
    kernel = _kernel_com_sessao()
    servico, _ = _servico(kernel)

    recibo = servico.registrar(PedidoDeCicloDeVida(fase=FaseDoHarness.FIM, id_sessao="sess-hook", resumo="3 tarefas"))

    assert recibo.sucesso is True and recibo.sessao_no_grafo is True
    sessao = kernel.obter_view().obter_no("sess-hook")
    assert sessao.obter_propriedade("status") == "concluida"
    assert sessao.obter_propriedade("resumo") == "3 tarefas"


def test_inicio_reabre_a_sessao_que_o_fim_ja_encerrou_nominal() -> None:
    """O ambiente retoma sessões encerradas; a Sessao volta a `ativa` em vez de mentir `concluida`."""
    kernel = _kernel_com_sessao("concluida")
    servico, _ = _servico(kernel)
    antes = _eventos(kernel)

    servico.registrar(PedidoDeCicloDeVida(fase=FaseDoHarness.INICIO, id_sessao="sess-hook"))

    assert kernel.obter_view().obter_no("sess-hook").obter_propriedade("status") == "ativa"
    assert _eventos(kernel) == antes + 1


def test_inicio_de_sessao_ativa_nao_escreve_nada_edge_case() -> None:
    """Caso de borda: o ambiente reenvia o início de uma sessão que segue ativa; nenhum evento nasce."""
    kernel = _kernel_com_sessao("ativa")
    servico, _ = _servico(kernel)
    antes = _eventos(kernel)

    recibo = servico.registrar(PedidoDeCicloDeVida(fase=FaseDoHarness.INICIO, id_sessao="sess-hook"))

    assert recibo.sucesso is True
    assert _eventos(kernel) == antes


def test_sem_sessao_no_grafo_so_a_telemetria_registra_edge_case() -> None:
    """Caso de borda: sem Sessao no grafo, o hook não cria nó nem evento; a linha da telemetria diz que a sessão houve."""
    kernel = montar_kernel_em_memoria()
    servico, telemetria = _servico(kernel)

    servico.registrar(PedidoDeCicloDeVida(fase=FaseDoHarness.INICIO, id_sessao="sess-solta"))
    recibo = servico.registrar(PedidoDeCicloDeVida(fase=FaseDoHarness.FIM, id_sessao="sess-solta"))

    assert recibo.sucesso is True and recibo.sessao_no_grafo is False
    assert _eventos(kernel) == 0
    assert kernel.obter_view().total_nos == 0
    assert telemetria.da_sessao_do_humano("sess-solta") is not None


def test_fim_sem_resumo_preserva_o_resumo_ja_declarado_edge_case() -> None:
    """Caso de borda: o humano escreveu o resumo no painel; o hook de fim não o apaga."""
    kernel = _kernel_com_sessao()
    servico, _ = _servico(kernel)
    declaracao = ItemPatch(op=OperacaoPatch.REPLACE, path="/nos/sess-hook/propriedades/resumo", value="Resumo do humano")
    dados = DadosPropostaPatch(autor="david", papel=PapelAutor.HUMANO, operacoes=(declaracao,), justificativa="resumo")
    assert kernel.submeter_patch(PropostaPatch.criar(dados)).sucesso

    servico.registrar(PedidoDeCicloDeVida(fase=FaseDoHarness.FIM, id_sessao="sess-hook"))

    assert kernel.obter_view().obter_no("sess-hook").obter_propriedade("resumo") == "Resumo do humano"


def test_fim_de_sessao_ja_concluida_nao_escreve_de_novo_edge_case() -> None:
    """Caso de borda: o fim de uma Sessao que já está `concluida`, sem resumo declarado, não grava evento."""
    kernel = _kernel_com_sessao("concluida")
    servico, _ = _servico(kernel)
    antes = _eventos(kernel)

    servico.registrar(PedidoDeCicloDeVida(fase=FaseDoHarness.FIM, id_sessao="sess-hook"))

    assert _eventos(kernel) == antes


def test_a_linha_da_telemetria_leva_a_raiz_do_repositorio_nominal(tmp_path: Path) -> None:
    """Da subpasta onde o hook rodou, a linha guarda a raiz do repositório, como o Projeto a guarda."""
    kernel = montar_kernel_em_memoria()
    servico, telemetria = _servico(kernel)
    raiz = Path(_repositorio_de_teste(tmp_path, "meu-repo"))
    (raiz / "src").mkdir()

    recibo = servico.registrar(
        PedidoDeCicloDeVida(fase=FaseDoHarness.INICIO, id_sessao="sess-hook", diretorio_de_trabalho=str(raiz / "src"))
    )

    assert recibo.repositorio == texto_da_raiz(raiz)
    assert telemetria.da_sessao_do_humano("sess-hook").repositorio == texto_da_raiz(raiz)


def test_o_servico_nao_cria_projeto_setor_sessao_nem_run_nominal(tmp_path: Path) -> None:
    """O grafo fica como estava depois de um ciclo inteiro numa pasta de repositório."""
    kernel = montar_kernel_em_memoria()
    servico, _ = _servico(kernel)
    diretorio = _repositorio_de_teste(tmp_path, "meu-repo")

    for fase in (FaseDoHarness.INICIO, FaseDoHarness.FIM):
        servico.registrar(PedidoDeCicloDeVida(fase=fase, id_sessao="sess-hook", diretorio_de_trabalho=diretorio))

    view = kernel.obter_view()
    assert view.total_nos == 0 and _eventos(kernel) == 0
    assert all(view.listar_nos_por_tipo(tipo) == [] for tipo in (TipoNo.PROJETO, TipoNo.SETOR, TipoNo.SESSAO, TipoNo.RUN))
