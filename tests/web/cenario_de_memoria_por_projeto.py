"""O cenário da tela de Memória por Projeto (T4o4): dois Projetos, sessões com trabalho e sessões só com telemetria.

O Projeto A tem uma sessão encerrada com trabalho (uma Evidence, um Aprendizado
sem alcance e um promovido), uma sessão que só tem um Run e o Aprendizado antigo
promovido a um Setor (o dado antigo, gravado como legado, sem portão). O Projeto B tem uma sessão com trabalho e um Aprendizado
sem alcance. O Run nasce como nasce no banco do dono: pelo evento de execução.
"""

from graphow.core.events import DadosCriacaoEvento, EventoLog, TipoEvento
from graphow.core.types import OrigemEvento, PapelAutor
from graphow.kernel.patch_models import ItemPatch
from graphow.kernel.write_kernel import WriteKernel
from tests.apoio_do_livro import aresta, gravar_legado, kernel_com, no

PROJETO_A: str = "proj-a"
PROJETO_B: str = "proj-b"
SETOR_A: str = "setor-a"
SESSAO_COM_TRABALHO_A: str = "sess-trab-a"
SESSAO_SO_RUN_A: str = "sess-run-a"
SESSAO_ANTIGA_A: str = "sess-antiga-a"
SESSAO_B: str = "sess-b"
SEM_PROMOCAO_A: str = "apr-sem-a"
PROMOVIDO_A: str = "apr-prom-a"
PROMOVIDO_AO_SETOR_A: str = "apr-setor-a"
SEM_PROMOCAO_B: str = "apr-sem-b"
LIMITE_DE_VIGENTES: int = 12


def _sessao_com_trabalho(sessao: str, evidencia: str, status: str = "concluida") -> tuple[ItemPatch, ...]:
    """A sessão, a Evidence que ela produz e a aresta de produção."""
    return (
        no(sessao, "Sessao", status=status),
        no(evidencia, "Evidence", fonte="chamado 1", trecho="o campo aceita lixo"),
        aresta(sessao, evidencia, "produz"),
    )


def _aprendizado(id_apr: str, sessao: str, evidencia: str) -> tuple[ItemPatch, ...]:
    """O Aprendizado produzido pela sessão e derivado da evidência."""
    return (
        no(id_apr, "Aprendizado", como_aplicar="valide antes de gravar"),
        aresta(sessao, id_apr, "produz"),
        aresta(id_apr, evidencia, "deriva_de"),
    )


def kernel_de_dois_projetos() -> WriteKernel:
    """Os dois Projetos, com as sessões e os aprendizados descritos no módulo, mais o Run da sessão só com telemetria."""
    operacoes = (
        no(PROJETO_A, "Projeto"),
        no(PROJETO_B, "Projeto"),
        *_sessao_com_trabalho(SESSAO_COM_TRABALHO_A, "ev-a"),
        aresta(PROJETO_A, SESSAO_COM_TRABALHO_A, "contem"),
        *_aprendizado(SEM_PROMOCAO_A, SESSAO_COM_TRABALHO_A, "ev-a"),
        *_aprendizado(PROMOVIDO_A, SESSAO_COM_TRABALHO_A, "ev-a"),
        aresta(PROMOVIDO_A, PROJETO_A, "vale_para"),
        no(SESSAO_SO_RUN_A, "Sessao", status="ativa"),
        aresta(PROJETO_A, SESSAO_SO_RUN_A, "contem"),
        *_sessao_com_trabalho(SESSAO_B, "ev-b", status="ativa"),
        aresta(PROJETO_B, SESSAO_B, "contem"),
        *_aprendizado(SEM_PROMOCAO_B, SESSAO_B, "ev-b"),
    )
    kernel = kernel_com(operacoes)
    gravar_legado(kernel, _setor_e_sessao_antiga())
    adicionar_run(kernel, "run-1", SESSAO_SO_RUN_A)
    return kernel


def _setor_e_sessao_antiga() -> tuple[ItemPatch, ...]:
    """O Setor do Projeto A, a Sessao pendurada nele e o Aprendizado promovido ao Setor: o que só o banco antigo tem."""
    return (
        no(SETOR_A, "Setor"),
        aresta(PROJETO_A, SETOR_A, "contem"),
        *_sessao_com_trabalho(SESSAO_ANTIGA_A, "ev-antiga", status="concluida"),
        aresta(SETOR_A, SESSAO_ANTIGA_A, "contem"),
        *_aprendizado(PROMOVIDO_AO_SETOR_A, SESSAO_ANTIGA_A, "ev-antiga"),
        aresta(PROMOVIDO_AO_SETOR_A, SETOR_A, "vale_para"),
    )


def kernel_do_alcance_lotado() -> WriteKernel:
    """Um Projeto com mais de 12 aprendizados vigentes, todos promovidos a ele."""
    operacoes = [no(PROJETO_A, "Projeto"), *_sessao_com_trabalho(SESSAO_COM_TRABALHO_A, "ev-a", "ativa")]
    operacoes.append(aresta(PROJETO_A, SESSAO_COM_TRABALHO_A, "contem"))
    for numero in range(LIMITE_DE_VIGENTES + 1):
        id_apr = f"apr-vig-{numero}"
        operacoes.extend(_aprendizado(id_apr, SESSAO_COM_TRABALHO_A, "ev-a"))
        operacoes.append(aresta(id_apr, PROJETO_A, "vale_para"))
    return kernel_com(tuple(operacoes))


def adicionar_run(kernel: WriteKernel, id_run: str, id_sessao: str) -> None:
    """Grava o evento de execução que cria o Run e o pendura na sessão, como o harness faz."""
    seq = kernel.repositorio.obter_ultimo_seq() + 1
    dados = DadosCriacaoEvento(
        seq=seq,
        autor="harness",
        papel=PapelAutor.SISTEMA,
        tipo_evento=TipoEvento.EXECUCAO_SOLICITADA,
        payload={"id": id_run, "id_sessao": id_sessao},
        origem=OrigemEvento.HARNESS,
    )
    kernel.repositorio.append_evento(EventoLog.criar(dados))
