"""O hook acha o Projeto pelo repositório (`projeto_do_caminho`) e só lê: a pendência de acompanhamento da T4f2."""

from pathlib import Path

import pytest

from graphow.core.repositorio import localizar_raiz_do_repositorio, texto_da_raiz
from graphow.kernel.composicao import abrir_kernel_sqlite
from graphow.kernel.patch_models import ItemPatch, OperacaoPatch
from tests.harness.ambiente_do_hook import garantir_ambiente_do_hook
from tests.harness.apoio_do_hook import banco_de, contar_eventos, executar_hook, gravar_como_humano
from tests.kernel.lotes_sob_o_projeto import submeter

SESSAO: str = "sess-do-hook"


def _repositorio(raiz: Path) -> Path:
    """Uma pasta com `.git`, que é onde o hook roda."""
    (raiz / ".git").mkdir(parents=True)
    return raiz


def _ambiente_que_o_hook_de_antes_criou_e_o_primeiro_repositorio_adotou(dados: Path, repositorio: Path) -> None:
    """O Projeto `proj-app` do hook de antes, já com a propriedade `repositorio` de quem o adotou."""
    banco_de(dados).parent.mkdir(parents=True, exist_ok=True)
    store, kernel = abrir_kernel_sqlite(banco_de(dados))
    try:
        garantir_ambiente_do_hook(kernel, repositorio)
        adocao = ItemPatch(
            op=OperacaoPatch.REPLACE,
            path="/nos/proj-app/propriedades/repositorio",
            value=texto_da_raiz(localizar_raiz_do_repositorio(repositorio)),
        )
        assert submeter(kernel, (adocao,)).sucesso
    finally:
        store.fechar()


def test_projeto_adotado_por_outro_repositorio_de_mesma_pasta_nao_e_achado_pelo_nome_edge_case(tmp_path: Path) -> None:
    """T4f2 acompanhamento 3: o `app` de outra pasta não recebe a memória do Projeto que o primeiro `app` adotou."""
    primeiro = _repositorio(tmp_path / "a" / "app")
    segundo = _repositorio(tmp_path / "b" / "app")
    _ambiente_que_o_hook_de_antes_criou_e_o_primeiro_repositorio_adotou(tmp_path, primeiro)
    eventos = contar_eventos(tmp_path)

    _, do_primeiro = executar_hook("inicio", tmp_path, {"session_id": SESSAO, "cwd": str(primeiro)})
    _, do_segundo = executar_hook("inicio", tmp_path, {"session_id": "sess-b", "cwd": str(segundo)})

    assert "Projeto app (proj-app)" in do_primeiro
    assert "proj-app" not in do_segundo and "### Goals abertos" not in do_segundo
    assert contar_eventos(tmp_path) == eventos


def test_ambiente_do_hook_ainda_sem_repositorio_e_achado_pela_pasta_sem_gravar_nominal(tmp_path: Path) -> None:
    """O ambiente de antes, sem `repositorio`, é lido pelo nome da pasta; o hook não grava a adoção (a escrita o faz)."""
    repositorio = _repositorio(tmp_path / "app")
    banco_de(tmp_path).parent.mkdir(parents=True, exist_ok=True)
    store, kernel = abrir_kernel_sqlite(banco_de(tmp_path))
    try:
        garantir_ambiente_do_hook(kernel, repositorio)
    finally:
        store.fechar()
    eventos = contar_eventos(tmp_path)

    _, saida = executar_hook("inicio", tmp_path, {"session_id": SESSAO, "cwd": str(repositorio / "src")})

    assert "Projeto app (proj-app)" in saida
    assert contar_eventos(tmp_path) == eventos


def test_variavel_com_projeto_que_nao_existe_avisa_e_nao_derruba_o_hook_edge_case(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Caso de borda: `GRAPHOW_PROJETO` errada não pode derrubar o SessionStart; o aviso sai e vale a vista sem Projeto."""
    repositorio = _repositorio(tmp_path / "app")
    gravar_como_humano(tmp_path, (_no_projeto("proj-qualquer"),))
    monkeypatch.setenv("GRAPHOW_PROJETO", "proj-que-nao-existe")

    codigo, saida = executar_hook("inicio", tmp_path, {"session_id": SESSAO, "cwd": str(repositorio)})

    assert codigo == 0
    assert "AVISO" in saida and "proj-que-nao-existe" in saida
    assert f"Sessao {SESSAO}" in saida and "### Goals abertos" not in saida


def _no_projeto(id_projeto: str) -> ItemPatch:
    """A criação de um Projeto sem propriedades."""
    valor = {"id": id_projeto, "tipo": "Projeto", "rotulo": id_projeto}
    return ItemPatch(op=OperacaoPatch.ADD, path=f"/nos/{id_projeto}", value=valor)
