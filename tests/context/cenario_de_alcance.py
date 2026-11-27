"""O cenário do alcance (T4o1): o aprendizado promovido a um Setor e o Goal pendurado direto no Projeto.

Dois Projetos, cada um com um Goal por `contem`. O primeiro tem também o Setor,
a Sessao e o Aprendizado da forma antiga, promovido ao Setor por `vale_para`. É
o que o banco do dono guarda: a promoção para o Setor, que a forma C lê como
promoção para o Projeto que o contém.
"""

from graphow.kernel.write_kernel import WriteKernel
from tests.apoio_do_livro import gravar_legado
from tests.kernel.lotes_sob_o_projeto import aresta, kernel_com, no

SETOR: str = "setor-a"
PROJETO_A: str = "proj-a"
PROJETO_B: str = "proj-b"
APRENDIZADO: str = "apr-a"


def kernel_do_aprendizado_promovido_ao_setor() -> WriteKernel:
    """Goal e Task sob cada Projeto, e o Setor, a Sessao e o Aprendizado promovido ao Setor gravados como o banco antigo."""
    kernel = kernel_com(
        (
            no(PROJETO_A, "Projeto"),
            no("goal-a", "Goal", descricao="Validar o e-mail"),
            aresta(PROJETO_A, "goal-a", "contem"),
            no("task-a", "Task", status="pendente"),
            aresta("goal-a", "task-a", "contem"),
            no(PROJETO_B, "Projeto"),
            no("goal-b", "Goal", descricao="Validar o telefone"),
            aresta(PROJETO_B, "goal-b", "contem"),
        )
    )
    gravar_legado(
        kernel,
        (
            no(SETOR, "Setor"),
            aresta(PROJETO_A, SETOR, "contem"),
            no("sess-a", "Sessao", status="concluida"),
            aresta(SETOR, "sess-a", "contem"),
            no("ev-a", "Evidence", fonte="chamado 1", trecho="o campo aceita lixo"),
            aresta("sess-a", "ev-a", "produz"),
            no(APRENDIZADO, "Aprendizado", como_aplicar="valide antes de gravar"),
            aresta("sess-a", APRENDIZADO, "produz"),
            aresta(APRENDIZADO, "ev-a", "deriva_de"),
            aresta(APRENDIZADO, SETOR, "vale_para"),
        ),
    )
    return kernel
