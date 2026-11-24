"""A que Projeto um caminho pertence: a raiz do repositório, a configuração explícita e o ambiente do hook adotado."""

import os
from pathlib import Path
import unicodedata

import pytest

from graphow.core.repositorio import chave_do_caminho
from graphow.core.types import PapelAutor, TipoNo
from graphow.harness.ambiente_padrao import AmbientePadrao, GarantidorDeAmbientePadrao
from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.kernel.write_kernel import WriteKernel
from graphow.orquestrador import modelo_do_goal as m
from graphow.orquestrador.livro_razao import GoalNovo, LivroRazaoDoGoal
from graphow.projection.projeto_do_repositorio import (
    VARIAVEL_DO_PROJETO,
    ProjetoDoRepositorio,
    ProjetoInexistente,
    projeto_do_caminho,
)

from tests.orquestrador.apoio_git import criar_repositorio, git

SEM_AMBIENTE: dict[str, str] = {}


def _consultar(kernel: WriteKernel, caminho: Path, ambiente: dict[str, str] | None = None) -> ProjetoDoRepositorio:
    """A consulta do Projeto do caminho, que só lê."""
    return projeto_do_caminho(caminho, kernel.obter_view(), SEM_AMBIENTE if ambiente is None else ambiente)


def _escrever(kernel: WriteKernel, caminho: Path, id_goal: str = "goal-um") -> ProjetoDoRepositorio:
    """A primeira escrita no repositório: o Goal nasce no Projeto que a consulta deu."""
    projeto = _consultar(kernel, caminho)
    configuracao = m.ConfiguracaoDoGoal(
        modo=m.MODO_AUTONOMO, repositorio=projeto.repositorio, area="area", ramo="graphow/x", base="main", slug="x", orcamento_usd=1.0
    )
    LivroRazaoDoGoal(kernel, id_goal).criar_goal(GoalNovo(id_goal, "x", "# spec", configuracao, caminho.name, projeto))
    return projeto


def _projeto_do_humano(kernel: WriteKernel, id_projeto: str, rotulo: str, propriedades: dict[str, str] | None = None) -> None:
    """Um Projeto que o humano criou, com as propriedades dadas."""
    valor = {"id": id_projeto, "tipo": TipoNo.PROJETO.value, "rotulo": rotulo, "propriedades": propriedades or {}}
    dados = DadosPropostaPatch(
        autor="david", papel=PapelAutor.HUMANO, operacoes=(ItemPatch(OperacaoPatch.ADD, f"/nos/{id_projeto}", valor),), justificativa="humano"
    )
    assert kernel.submeter_patch(PropostaPatch.criar(dados)).sucesso


def _eventos(kernel: WriteKernel) -> int:
    """Quantos eventos o log do ramo principal tem."""
    return kernel.repositorio.obter_ultimo_seq("main")


def test_subpasta_e_worktree_caem_no_projeto_da_raiz_nominal(tmp_path: Path) -> None:
    """T4f2.2: a subpasta e o worktree do mesmo repositório são o Projeto que a raiz criou."""
    raiz = criar_repositorio(tmp_path / "app", {"src/a.py": "x = 1\n"})
    worktree = tmp_path / "app-wt"
    git(raiz, "worktree", "add", "-q", "-b", "outra", str(worktree))
    kernel = montar_kernel_em_memoria()
    criado = _escrever(kernel, raiz)

    for caminho in (raiz / "src", worktree, worktree / "src"):
        achado = _consultar(kernel, caminho)
        assert (achado.id, achado.existe) == (criado.id, True), caminho


def test_repositorios_de_mesmo_nome_em_pais_diferentes_sao_dois_projetos_nominal(tmp_path: Path) -> None:
    """Dois `app` em pastas diferentes: cada um com o seu Projeto, e o segundo ganha o sufixo livre."""
    primeiro = criar_repositorio(tmp_path / "a" / "app")
    segundo = criar_repositorio(tmp_path / "b" / "app")
    kernel = montar_kernel_em_memoria()
    do_primeiro = _escrever(kernel, primeiro, "goal-a")
    do_segundo = _escrever(kernel, segundo, "goal-b")

    assert (do_primeiro.id, do_segundo.id) == ("proj-app", "proj-app-2")
    assert _consultar(kernel, primeiro / "sub").id == "proj-app" and _consultar(kernel, segundo).id == "proj-app-2"


def test_fora_de_git_o_projeto_e_o_da_pasta_nominal(tmp_path: Path) -> None:
    """T4f2.4: sem git, a própria pasta é o repositório, e o Projeto dela é achado de novo."""
    solta = tmp_path / "anotacoes"
    solta.mkdir()
    kernel = montar_kernel_em_memoria()

    antes = _consultar(kernel, solta)
    criado = _escrever(kernel, solta)
    depois = _consultar(kernel, solta)

    assert (antes.id, antes.rotulo, antes.existe) == ("proj-anotacoes", "anotacoes", False)
    assert (depois.id, depois.existe, depois.gravar_repositorio) == (criado.id, True, False)


def test_a_variavel_declara_o_projeto_e_vence_a_busca_nominal(tmp_path: Path) -> None:
    """T4f2.4: `GRAPHOW_PROJETO` com o id de um Projeto que existe vale, mesmo com outro achado pela propriedade."""
    raiz = criar_repositorio(tmp_path / "app")
    kernel = montar_kernel_em_memoria()
    _escrever(kernel, raiz)
    _projeto_do_humano(kernel, "proj-do-humano", "Do humano")

    declarado = _consultar(kernel, raiz, {VARIAVEL_DO_PROJETO: "proj-do-humano"})

    assert (declarado.id, declarado.existe, declarado.gravar_repositorio) == ("proj-do-humano", True, False)


@pytest.mark.parametrize("declarado", ["proj-que-nao-existe", "goal-um"])
def test_a_variavel_com_id_que_nao_e_de_projeto_para_com_mensagem_clara_edge_case(tmp_path: Path, declarado: str) -> None:
    """Caso de borda: um id que não existe, ou que é de outro tipo de nó, para dizendo o que fazer."""
    raiz = criar_repositorio(tmp_path / "app")
    kernel = montar_kernel_em_memoria()
    _escrever(kernel, raiz)

    with pytest.raises(ProjetoInexistente) as erro:
        _consultar(kernel, raiz, {VARIAVEL_DO_PROJETO: declarado})

    assert VARIAVEL_DO_PROJETO in erro.value.formatar_para_llm() and declarado in erro.value.formatar_para_llm()


def test_caminho_com_acento_resolve_para_o_mesmo_projeto_nominal(tmp_path: Path) -> None:
    """T4f2.5: o acento composto ou decomposto, na propriedade gravada, é o mesmo repositório."""
    raiz = criar_repositorio(tmp_path / "repositório-ação")
    kernel = montar_kernel_em_memoria()
    _projeto_do_humano(kernel, "proj-gravado", "x", {"repositorio": unicodedata.normalize("NFD", raiz.as_posix())})

    assert _consultar(kernel, raiz).id == "proj-gravado"
    assert chave_do_caminho(unicodedata.normalize("NFD", str(raiz))) == chave_do_caminho(unicodedata.normalize("NFC", str(raiz)))


def test_a_caixa_so_conta_onde_o_sistema_de_arquivos_a_distingue_edge_case(tmp_path: Path) -> None:
    """Caso de borda: a chave sem caixa iguala `C:/Repo` e `c:/repo`, e a com caixa os mantém diferentes."""
    caminho = tmp_path / "Repo"

    assert chave_do_caminho(caminho, diferenciar_maiusculas=False) == chave_do_caminho(str(caminho).swapcase(), diferenciar_maiusculas=False)
    assert chave_do_caminho(caminho, diferenciar_maiusculas=True) != chave_do_caminho(str(caminho).swapcase(), diferenciar_maiusculas=True)


@pytest.mark.skipif(os.name != "nt", reason="a letra da unidade so existe no Windows")
def test_letra_da_unidade_em_minuscula_resolve_para_o_mesmo_projeto_nominal(tmp_path: Path) -> None:
    """T4f2.5: `c:/...` e `C:/...` são o mesmo repositório."""
    raiz = criar_repositorio(tmp_path / "app")
    kernel = montar_kernel_em_memoria()
    criado = _escrever(kernel, raiz)
    texto = str(raiz)
    minuscula = Path(texto[0].lower() + texto[1:])
    maiuscula = Path(texto[0].upper() + texto[1:])

    assert _consultar(kernel, minuscula).id == _consultar(kernel, maiuscula).id == criado.id


def test_ambiente_do_hook_e_achado_sem_gravar_e_adotado_na_primeira_escrita_nominal(tmp_path: Path) -> None:
    """T4f2.6: o ambiente que o hook montou para a pasta é o Projeto da raiz; a consulta não grava, a escrita o adota."""
    raiz = criar_repositorio(tmp_path / "app")
    kernel = montar_kernel_em_memoria()
    GarantidorDeAmbientePadrao(kernel).garantir(AmbientePadrao.do_diretorio(str(raiz / "sub")))
    antes = _eventos(kernel)

    consulta = _consultar(kernel, raiz)

    assert (consulta.id, consulta.existe, consulta.gravar_repositorio) == ("proj-app", True, True)
    assert _eventos(kernel) == antes
    _escrever(kernel, raiz)
    projeto = kernel.obter_view().obter_no("proj-app")
    assert projeto is not None and Path(str(projeto.obter_propriedade("repositorio"))) == raiz.resolve()
    depois = _consultar(kernel, raiz)
    assert (depois.id, depois.gravar_repositorio) == ("proj-app", False)


def test_ambiente_do_hook_adotado_por_um_repositorio_nao_serve_a_outro_de_mesmo_nome_edge_case(tmp_path: Path) -> None:
    """Caso de borda: o `app` de outra pasta não herda o ambiente que o primeiro `app` já adotou."""
    primeiro = criar_repositorio(tmp_path / "a" / "app")
    segundo = criar_repositorio(tmp_path / "b" / "app")
    kernel = montar_kernel_em_memoria()
    GarantidorDeAmbientePadrao(kernel).garantir(AmbientePadrao.do_diretorio(str(primeiro)))
    _escrever(kernel, primeiro, "goal-a")

    do_segundo = _consultar(kernel, segundo)

    assert (do_segundo.id, do_segundo.existe) == ("proj-app-2", False)


def test_projeto_do_humano_com_o_rotulo_da_pasta_e_sem_repositorio_nao_e_adotado_nominal(tmp_path: Path) -> None:
    """T4f2.7: o Projeto que o humano criou, sem `repositorio`, fica como está, e o repositório ganha outro."""
    raiz = criar_repositorio(tmp_path / "app")
    kernel = montar_kernel_em_memoria()
    _projeto_do_humano(kernel, "proj-app", "app")

    criado = _escrever(kernel, raiz)

    assert (criado.id, criado.existe) == ("proj-app-2", False)
    humano = kernel.obter_view().obter_no("proj-app")
    assert humano is not None and "repositorio" not in humano.propriedades
    assert _consultar(kernel, raiz).id == "proj-app-2"


def test_projeto_com_a_propriedade_vence_o_ambiente_do_hook_do_mesmo_repositorio_edge_case(tmp_path: Path) -> None:
    """Caso de borda (limite anotado): o `orq-<slug>` com `repositorio` vale, e o ambiente do hook fica à parte."""
    raiz = criar_repositorio(tmp_path / "app")
    kernel = montar_kernel_em_memoria()
    GarantidorDeAmbientePadrao(kernel).garantir(AmbientePadrao.do_diretorio(str(raiz)))
    _projeto_do_humano(kernel, "orq-app", "app", {"repositorio": raiz.as_posix()})

    achado = _consultar(kernel, raiz)

    assert (achado.id, achado.gravar_repositorio) == ("orq-app", False)
