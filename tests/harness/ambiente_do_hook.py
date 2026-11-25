"""O ambiente que os hooks de antes deixavam no grafo, montado à mão para os testes que o leem.

Até a T4f5 o SessionStart criava o Projeto com o nome da pasta, o Setor `Memoria` dentro dele, a Sessao e o Run.
O hook não cria mais nada disso, mas o banco do dono guarda tudo (o ambiente é lido por `projeto_do_caminho`, pelo
âmbito do canvas e pela retomada), e os testes dessas leituras precisam do mesmo formato. Aqui está ele, sob a
identidade `sistema` que o hook usava: não é código do produto.
"""

from pathlib import Path

from graphow.core.repositorio import gerar_slug, localizar_raiz_do_repositorio, nome_da_raiz
from graphow.core.types import TipoAresta, TipoNo
from graphow.harness.identidade_harness import IdentidadeHarness
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.kernel.write_kernel import WriteKernel
from graphow.projection.projeto_do_repositorio import PREFIXO_DE_PROJETO, localizar_ambiente_do_hook, primeiro_id_livre

ROTULO_DO_SETOR_DE_MEMORIA: str = "Memoria"
DESCRICAO_DO_SETOR_DE_MEMORIA: str = (
    "Ambiente padrao da memoria: as sessoes do harness, seus fechamentos, "
    "condensacoes e aprendizados deste repositorio."
)


def _no(id_no: str, tipo: TipoNo, rotulo: str, propriedades: dict[str, str] | None = None) -> ItemPatch:
    """A criação de um nó."""
    valor = {"id": id_no, "tipo": tipo.value, "rotulo": rotulo, "propriedades": dict(propriedades or {})}
    return ItemPatch(op=OperacaoPatch.ADD, path=f"/nos/{id_no}", value=valor)


def _aresta(origem: str, destino: str, tipo: TipoAresta) -> ItemPatch:
    """A criação de uma aresta com id derivado das pontas."""
    id_aresta = f"{tipo.value}-{origem}-{destino}"
    valor = {"id": id_aresta, "origem_id": origem, "destino_id": destino, "tipo": tipo.value}
    return ItemPatch(op=OperacaoPatch.ADD, path=f"/arestas/{id_aresta}", value=valor)


def _submeter_como_harness(kernel: WriteKernel, operacoes: list[ItemPatch]) -> None:
    """Submete o lote com a identidade `sistema` do hook de antes, exigindo aceitação."""
    identidade = IdentidadeHarness()
    dados = DadosPropostaPatch(
        autor=identidade.autor, papel=identidade.papel, operacoes=tuple(operacoes), justificativa="ambiente do hook"
    )
    recibo = kernel.submeter_patch(PropostaPatch.criar(dados))
    assert recibo.sucesso, recibo.mensagem


def garantir_ambiente_do_hook(kernel: WriteKernel, diretorio: Path | str = "", *, nome: str = "") -> str:
    """Devolve o id do Setor `Memoria` do ambiente da pasta (ou do `nome`), criando o Projeto e o Setor que faltam."""
    nome_da_pasta = nome or nome_da_raiz(localizar_raiz_do_repositorio(Path(diretorio) if diretorio else Path.cwd()))
    slug = gerar_slug(nome_da_pasta)
    view = kernel.obter_view()
    projeto = localizar_ambiente_do_hook(f"{PREFIXO_DE_PROJETO}-{slug}", nome_da_pasta, view)
    if projeto is not None:
        existentes = [no for no in view.obter_filhos_por_contencao(projeto.id) if no.tipo == TipoNo.SETOR]
        if existentes:
            return existentes[0].id
    id_projeto = projeto.id if projeto is not None else primeiro_id_livre(f"{PREFIXO_DE_PROJETO}-{slug}", view)
    id_setor = primeiro_id_livre(f"setor-{slug}-memoria", view)
    operacoes = [] if projeto is not None else [_no(id_projeto, TipoNo.PROJETO, nome_da_pasta)]
    operacoes += [
        _no(id_setor, TipoNo.SETOR, ROTULO_DO_SETOR_DE_MEMORIA, {"descricao": DESCRICAO_DO_SETOR_DE_MEMORIA}),
        _aresta(id_projeto, id_setor, TipoAresta.CONTEM),
    ]
    _submeter_como_harness(kernel, operacoes)
    return id_setor


def abrir_sessao_do_hook_de_antes(kernel: WriteKernel, id_sessao: str, id_setor: str) -> None:
    """A Sessao pendurada no Setor, com o Run que o SessionStart de antes lhe dava."""
    id_run = f"run-{id_sessao}"
    _submeter_como_harness(
        kernel,
        [
            _no(id_sessao, TipoNo.SESSAO, f"Sessao {id_sessao}", {"status": "ativa"}),
            _aresta(id_setor, id_sessao, TipoAresta.CONTEM),
            _no(id_run, TipoNo.RUN, f"Execucao {id_run}"),
            _aresta(id_sessao, id_run, TipoAresta.PRODUZ),
            _aresta(id_run, id_sessao, TipoAresta.OCORREU_EM),
        ],
    )
