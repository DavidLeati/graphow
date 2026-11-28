"""O cenario do arquivo de conhecimento: Projetos, vigentes, substituido, vencido, de fora e global (T5h)."""

from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.kernel.patch_models import ItemPatch
from graphow.kernel.write_kernel import WriteKernel
from tests.kernel.lotes_sob_o_projeto import aresta, no, submeter

PROJETO: str = "proj-a"
OUTRO_PROJETO: str = "proj-b"
VENCIDO_EM: str = "2000-01-01T00:00:00+00:00"


def _base() -> tuple[ItemPatch, ...]:
    """Dois Projetos, uma Sessao em cada e a Decision de onde os aprendizados derivam."""
    return (
        no(PROJETO, "Projeto"),
        no(OUTRO_PROJETO, "Projeto"),
        no("sess-a", "Sessao", status="concluida"),
        aresta(PROJETO, "sess-a", "contem"),
        no("sess-b", "Sessao", status="concluida"),
        aresta(OUTRO_PROJETO, "sess-b", "contem"),
        no("dec-1", "Decision", motivo="m"),
        aresta("sess-a", "dec-1", "produz"),
    )


def aprendizado(id_no: str, sessao: str = "sess-a", **propriedades: str) -> tuple[ItemPatch, ...]:
    """Um Aprendizado produzido pela sessao, derivado da Decision, com como_aplicar."""
    props = {"como_aplicar": f"aplique {id_no}", **propriedades}
    return (
        no(id_no, "Aprendizado", **props),
        aresta(sessao, id_no, "produz"),
        aresta(id_no, "dec-1", "deriva_de"),
    )


def promovido_a(id_no: str, projeto: str = PROJETO) -> tuple[ItemPatch, ...]:
    """A promocao ao Projeto."""
    return (aresta(id_no, projeto, "vale_para"),)


def substitui(novo: str, antigo: str) -> tuple[ItemPatch, ...]:
    """O novo substitui o antigo."""
    return (aresta(novo, antigo, "substitui"),)


def kernel_do_cenario() -> WriteKernel:
    """3 vigentes do Projeto, 1 substituido, 1 vencido, 1 de outro Projeto e 1 global."""
    kernel = montar_kernel_em_memoria()
    operacoes = (
        *_base(),
        *aprendizado("apr-velho"),
        *promovido_a("apr-velho"),
        *aprendizado("apr-vencido", valido_ate=VENCIDO_EM),
        *promovido_a("apr-vencido"),
        *aprendizado("apr-1"),
        *promovido_a("apr-1"),
        *aprendizado("apr-fora", sessao="sess-b"),
        *promovido_a("apr-fora", OUTRO_PROJETO),
        *aprendizado("apr-global", alcance="global"),
        *aprendizado("apr-2"),
        *promovido_a("apr-2"),
        *aprendizado("apr-3"),
        *promovido_a("apr-3"),
        *aprendizado("apr-novo", alcance="global"),
        *substitui("apr-novo", "apr-velho"),
    )
    recibo = submeter(kernel, operacoes)
    assert recibo.sucesso, recibo.mensagem
    return kernel


def kernel_com_vigentes_longos(quantos: int) -> WriteKernel:
    """O Projeto com `quantos` vigentes de como_aplicar longo."""
    kernel = montar_kernel_em_memoria()
    operacoes = list(_base())
    for numero in range(quantos):
        id_no = f"apr-{numero:02d}"
        operacoes += aprendizado(id_no, como_aplicar="regra " + "longa " * 40 + id_no)
        operacoes += promovido_a(id_no)
    recibo = submeter(kernel, tuple(operacoes))
    assert recibo.sucesso, recibo.mensagem
    return kernel
