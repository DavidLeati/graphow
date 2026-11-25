"""O acervo diz, do aprendizado promovido a um Setor, o Setor gravado e o Projeto para o qual ele vale (T4o1.5)."""

from graphow.notas import extrair_notas
from graphow.notas.renderizador import renderizar_nota
from tests.context.cenario_de_alcance import APRENDIZADO, PROJETO_A, SETOR, kernel_do_aprendizado_promovido_ao_setor


def test_nota_do_aprendizado_antigo_traz_o_setor_gravado_e_o_projeto_nominal() -> None:
    """A nota guarda o alcance gravado e, ao lado, o Projeto que o contém."""
    notas = {nota.id: nota for nota in extrair_notas(kernel_do_aprendizado_promovido_ao_setor().obter_view())}

    nota = notas[APRENDIZADO]

    assert nota.alcances == (SETOR,)
    assert nota.projetos == (PROJETO_A,)


def test_texto_da_nota_diz_o_alcance_gravado_e_o_projeto_nominal() -> None:
    """O Markdown do acervo mostra as duas coisas, cada uma na sua linha."""
    notas = {nota.id: nota for nota in extrair_notas(kernel_do_aprendizado_promovido_ao_setor().obter_view())}

    texto = renderizar_nota(notas[APRENDIZADO])

    assert f"- Alcance: {SETOR}" in texto
    assert f"- Vale para o Projeto: {PROJETO_A}" in texto
