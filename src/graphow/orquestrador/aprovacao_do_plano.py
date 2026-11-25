"""O portão do plano: o humano aprova junto o plano e os testes de aceite, no commit deles.

Um caminho só para quem aprova, a linha de comando (`graphow orquestrar
--aprovar-plano`, por `Orquestrador.aprovar_plano`) e a ferramenta MCP
`aprovar_plano`: as duas gravam a mesma `aprovacao_do_plano`.
"""

from graphow.core.types import PapelAutor
from graphow.kernel.patch_models import DadosPropostaPatch, PropostaPatch
from graphow.kernel.write_kernel import WriteKernel
from graphow.orquestrador import modelo_do_goal as m
from graphow.orquestrador.entrada_do_goal import PedidoInvalido
from graphow.orquestrador.leitura_do_goal import ler_estado
from graphow.orquestrador.livro_razao import propriedade
from graphow.orquestrador.nos_do_goal import e_de_antes_da_ontologia, mensagem_do_goal_de_antes

TAMANHO_DO_COMMIT_NA_MENSAGEM: int = 12


def aprovar_o_plano(kernel: WriteKernel, id_goal: str, autor: str) -> str:
    """Grava a aprovação do plano do Goal, com o commit dos testes de aceite; devolve a linha que a descreve.

    É do orquestrador, e não o gesto `aprovar_plano` do escopo governado: o laço
    não depende das regras que a fase 4 apaga. A aprovação guarda o commit dos
    testes de aceite, e só vale para ele.
    """
    view = kernel.obter_view()
    if e_de_antes_da_ontologia(view, id_goal):
        raise PedidoInvalido(mensagem_do_goal_de_antes(id_goal), {"id_goal": id_goal})
    estado = ler_estado(view, id_goal)
    if estado is None or estado.plano is None or estado.aceite is None:
        raise PedidoInvalido("o Goal ainda nao tem o plano e os testes de aceite para aprovar", {"id_goal": id_goal})
    aprovacao = {"papel": PapelAutor.HUMANO.value, "por": autor, "documento": str(estado.aceite.get("commit", ""))}
    dados = DadosPropostaPatch(
        autor=autor, papel=PapelAutor.HUMANO, justificativa=f"Aprovacao do plano do Goal {id_goal}",
        operacoes=(propriedade(id_goal, m.CAMPO_APROVACAO_DO_PLANO, aprovacao),),
    )
    recibo = kernel.submeter_patch(PropostaPatch.criar(dados))
    if not recibo.sucesso:
        raise PedidoInvalido("a aprovacao do plano foi recusada", {"id_goal": id_goal, "motivo": recibo.mensagem})
    documento = str(aprovacao["documento"])[:TAMANHO_DO_COMMIT_NA_MENSAGEM]
    return f"Plano e testes de aceite do Goal {id_goal} aprovados por {autor} (em {documento})."
