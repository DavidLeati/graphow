"""O comando `conhecimento-gerar`: grava docs/conhecimento.md e confere sem gravar (T5h)."""

from pathlib import Path

from graphow.api.cli_execucao import CODIGO_SUCESSO, ExecutorLinhaDeComando
from graphow.api.cli_parser import construir_parser
from graphow.api.console import EscritorConsoleEmMemoria
from graphow.core.repositorio import texto_da_raiz
from graphow.core.types import PapelAutor
from graphow.kernel.patch_models import DadosPropostaPatch, PropostaPatch
from graphow.kernel.write_kernel import WriteKernel
from graphow.storage.localizador_banco import AmbienteEmMemoria, LocalizadorBancoEventos
from graphow.storage.sqlite_store import SQLiteEventStore
from tests.compat.test_banco_real import _contar_eventos_sql
from tests.kernel.lotes_sob_o_projeto import aresta, no
from tests.notas.cenario_de_conhecimento import aprendizado, promovido_a

CODIGO_FALHA_DOMINIO: int = 1
PROJETO: str = "proj-repo"
ARQUIVO: tuple[str, str] = ("docs", "conhecimento.md")


def _repositorio(tmp_path: Path) -> Path:
    """Um repositorio de mentira: so a pasta .git basta para achar a raiz."""
    raiz = tmp_path / "repo"
    (raiz / ".git").mkdir(parents=True)
    return raiz


def _banco(tmp_path: Path, raiz: Path) -> Path:
    """O banco descartavel com o Projeto do repositorio e dois aprendizados promovidos a ele."""
    banco = tmp_path / "graphow" / "graphow.db"
    operacoes = (
        no(PROJETO, "Projeto", repositorio=texto_da_raiz(raiz)),
        no("sess-a", "Sessao", status="concluida"),
        aresta(PROJETO, "sess-a", "contem"),
        no("dec-1", "Decision", motivo="m"),
        aresta("sess-a", "dec-1", "produz"),
        *aprendizado("apr-1"),
        *promovido_a("apr-1", PROJETO),
        *aprendizado("apr-2"),
        *promovido_a("apr-2", PROJETO),
    )
    banco.parent.mkdir(parents=True)
    with SQLiteEventStore(str(banco)) as store:
        recibo = WriteKernel(store).submeter_patch(PropostaPatch.criar(DadosPropostaPatch("david", PapelAutor.HUMANO, operacoes)))
    assert recibo.sucesso, recibo.mensagem
    return banco


def _executar(argumentos: list[str], diretorio_dados: Path) -> tuple[int, EscritorConsoleEmMemoria]:
    """Roda o subcomando com o diretorio de dados apontado para a pasta descartavel."""
    console = EscritorConsoleEmMemoria()
    ambiente = AmbienteEmMemoria({"LOCALAPPDATA": str(diretorio_dados)}, diretorio_dados)
    executor = ExecutorLinhaDeComando(console, LocalizadorBancoEventos(ambiente))
    return executor.executar(construir_parser().parse_args(argumentos)), console


def test_gera_o_arquivo_sob_a_raiz_e_nao_grava_evento(tmp_path: Path) -> None:
    """T5h.6: gerar escreve docs/conhecimento.md do Projeto do repositorio, e o banco fica com os mesmos eventos."""
    raiz = _repositorio(tmp_path)
    banco = _banco(tmp_path, raiz)
    antes = _contar_eventos_sql(banco)

    codigo, _ = _executar(["conhecimento-gerar", "--repo", str(raiz)], tmp_path)

    texto = (raiz / Path(*ARQUIVO)).read_text(encoding="utf-8")
    assert codigo == CODIGO_SUCESSO
    assert "## apr-2" in texto and "## apr-1" in texto
    assert _contar_eventos_sql(banco) == antes


def test_conferir_da_rc_0_com_o_arquivo_igual_e_nao_grava(tmp_path: Path) -> None:
    """T5h.3: o arquivo em dia passa, e o --conferir nao mexe nele nem no banco."""
    raiz = _repositorio(tmp_path)
    banco = _banco(tmp_path, raiz)
    _executar(["conhecimento-gerar", "--repo", str(raiz)], tmp_path)
    arquivo = raiz / Path(*ARQUIVO)
    bytes_antes, eventos = arquivo.read_bytes(), _contar_eventos_sql(banco)

    codigo, console = _executar(["conhecimento-gerar", "--repo", str(raiz), "--conferir"], tmp_path)

    assert codigo == CODIGO_SUCESSO
    assert arquivo.read_bytes() == bytes_antes
    assert _contar_eventos_sql(banco) == eventos
    assert any("em dia" in linha for linha in console.linhas)


def test_conferir_falha_com_a_diferenca_quando_uma_linha_foi_editada_a_mao(tmp_path: Path) -> None:
    """T5h.3: a edicao a mao e deriva; o comando diz a linha e nao regrava o arquivo."""
    raiz = _repositorio(tmp_path)
    _banco(tmp_path, raiz)
    _executar(["conhecimento-gerar", "--repo", str(raiz)], tmp_path)
    arquivo = raiz / Path(*ARQUIVO)
    arquivo.write_text(arquivo.read_text(encoding="utf-8").replace("aplique apr-1", "APLIQUE a mao"), encoding="utf-8")
    editado = arquivo.read_bytes()

    codigo, console = _executar(["conhecimento-gerar", "--repo", str(raiz), "--conferir"], tmp_path)

    assert codigo == CODIGO_FALHA_DOMINIO
    assert arquivo.read_bytes() == editado
    saida = "\n".join(console.linhas)
    assert "-- Como aplicar: APLIQUE a mao" in saida
    assert "+- Como aplicar: aplique apr-1" in saida


def test_conferir_falha_quando_o_arquivo_nao_existe_e_nao_o_cria(tmp_path: Path) -> None:
    """T5h.3: arquivo ausente e arquivo velho; conferir nao grava."""
    raiz = _repositorio(tmp_path)
    _banco(tmp_path, raiz)

    codigo, _ = _executar(["conhecimento-gerar", "--repo", str(raiz), "--conferir"], tmp_path)

    assert codigo == CODIGO_FALHA_DOMINIO
    assert not (raiz / Path(*ARQUIVO)).exists()


def test_repositorio_sem_projeto_falha_e_nao_escreve(tmp_path: Path) -> None:
    """Sem Projeto para o repositorio nao ha o que gerar, e o comando nao inventa um."""
    raiz = _repositorio(tmp_path)
    _banco(tmp_path, _repositorio(tmp_path / "outro"))

    codigo, console = _executar(["conhecimento-gerar", "--repo", str(raiz)], tmp_path)

    assert codigo == CODIGO_FALHA_DOMINIO
    assert not (raiz / Path(*ARQUIVO)).exists()
    assert any("Projeto" in linha for linha in console.linhas)
