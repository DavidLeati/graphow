"""O commit do arquivo de conhecimento na branch do Goal (T5i).

O `docs/conhecimento.md` é a projeção dos aprendizados vigentes do Projeto, e
o Goal que fecha acrescenta os dele. O laço o gera antes da integração, com os
vigentes e mais o que o fechamento vai promover (a mesma função que escolhe as
operações do lote que fecha o Goal, `aprendizados_a_promover`), e o commita
sozinho na branch do Goal, com o trailer `Graphow-Conhecimento`. Depois da
integração não dá para commitar: a área já saiu, e o commit ficaria fora da
base.

O commit só sai quando o conteúdo mudou. O arquivo só é regravado quando o texto
difere do gravado com a quebra de linha do checkout desfeita (`ler_arquivo`): com
`core.autocrlf=true` ele vem em CRLF, e regravá-lo com LF faria o `status` listar
uma mudança que o commit recusa. Ele vem sempre por último na branch e não muda o
commit do código (orquestrador/fora_do_codigo.py), e por isso a verificação final
segue valendo. A base que andou ganha o rebase, e antes dele os
commits do arquivo saem do topo (`tirar_da_ponta`, todos os empilhados): o rebase
leva só os commits do Goal, e o arquivo é gerado de novo sobre a base nova. O arquivo nunca vai à
fatia de conflito, que é de um modelo.

O repositório que ignora o caminho (`.gitignore`) não recebe o commit: a
mensagem da parada ou do fechamento diz isso (`aviso_do_arquivo_ignorado`).
"""

from dataclasses import dataclass

from graphow.kernel.rastreio_projeto import RastreadorProjetoAncestral
from graphow.notas.arquivo_de_conhecimento import gravar_arquivo, ler_arquivo
from graphow.notas.conhecimento import AVISO_DE_GERACAO, CAMINHO_DO_ARQUIVO, texto_do_conhecimento, vigentes_do_projeto
from graphow.orquestrador.contexto_do_laco import ContextoDoGoal
from graphow.orquestrador.git_do_goal import commits_entre, mensagem_do_orquestrador
from graphow.orquestrador.promocao_do_goal import aprendizados_a_promover
from graphow.orquestrador.rebase_no_clone import mover_as_refs
from graphow.orquestrador.refs_do_humano import recusar_se_aberta
from graphow.projection.graph_view import GrafoView

TRAILER_DO_CONHECIMENTO: str = "Graphow-Conhecimento"
ASSUNTO: str = "Atualiza o arquivo de conhecimento do Goal"


@dataclass(frozen=True)
class ConhecimentoDoFechamento:
    """O arquivo que o fechamento do Goal deixa: o texto, e quantas entradas inteiras ou só de afirmação ele cobre."""

    texto: str
    entradas: int


def conhecimento_do_fechamento(view: GrafoView, id_goal: str, modo: str) -> ConhecimentoDoFechamento | None:
    """O arquivo do Projeto do Goal com os vigentes e o que o fechamento promove (`aprendizados_a_promover`, a função da T5d).

    No autônomo, o que o fechamento promove entra como se já valesse, e o que as
    propostas absorvem pelo `substitui` sai; no supervisionado, nada entra a mais.
    None quando o Goal não tem Projeto acima dele.
    """
    projeto = RastreadorProjetoAncestral().rastrear(id_goal, view.estado)
    if projeto is None:
        return None
    a_mais = tuple(no.id for no in aprendizados_a_promover(view, id_goal, modo))
    return ConhecimentoDoFechamento(texto_do_conhecimento(view, projeto, a_mais=a_mais), len(vigentes_do_projeto(view, projeto, a_mais=a_mais)))


def commitar_o_conhecimento(contexto: ContextoDoGoal) -> bool:
    """Gera o arquivo com os vigentes e o que o fechamento promove e o commita, se o conteúdo mudou; diz se commitou.

    Sem Projeto acima do Goal não há arquivo a gerar, e sem aprendizado nem
    arquivo no repositório o laço não cria um arquivo que só diz que não há
    nada. O caminho que o repositório ignora não se commita (o aviso é de
    `aviso_do_arquivo_ignorado`), e o arquivo que já existe sem o cabeçalho de
    geração não é do graphow: não se regrava (`aviso_do_arquivo_alheio`). O
    gerado que alguém editou à mão segue sendo regenerado, que é projeção.
    """
    conhecimento = conhecimento_do_fechamento(contexto.livro.view(), contexto.id_goal, contexto.configuracao.modo)
    if conhecimento is None or _ignorado(contexto) or _alheio(contexto):
        return False
    if not conhecimento.entradas and ler_arquivo(contexto.area) is None:
        return False
    if ler_arquivo(contexto.area) != conhecimento.texto:
        gravar_arquivo(contexto.area, conhecimento.texto)
    if not contexto.git.mudancas(CAMINHO_DO_ARQUIVO):
        return False
    corpo = f"O arquivo e a projecao dos aprendizados vigentes do Projeto, com os que o Goal {contexto.id_goal} promove."
    mensagem = mensagem_do_orquestrador(ASSUNTO, corpo, id_goal=contexto.id_goal)
    contexto.commitar(f"{mensagem}\n{TRAILER_DO_CONHECIMENTO}: {CAMINHO_DO_ARQUIVO}", caminhos=(CAMINHO_DO_ARQUIVO,))
    return True


def aviso_do_arquivo_ignorado(contexto: ContextoDoGoal) -> str:
    """O aviso da parada ou do fechamento quando o repositório ignora o arquivo de conhecimento; vazio quando não."""
    if not contexto.area.is_dir():
        return ""
    return _aviso(contexto) if _ignorado(contexto) else ""


def aviso_do_arquivo_alheio(contexto: ContextoDoGoal) -> str:
    """O aviso da parada ou do fechamento quando o arquivo de conhecimento existe sem o cabeçalho de geração; vazio quando não."""
    if not contexto.area.is_dir() or _ignorado(contexto) or not _alheio(contexto):
        return ""
    return (f" O {CAMINHO_DO_ARQUIVO} nao e do graphow (falta o cabecalho de geracao): o orquestrador nao o regravou, e o "
            f"conhecimento que o Goal {contexto.id_goal} promove nao vai nele.")


def tirar_da_ponta(contexto: ContextoDoGoal) -> bool:
    """Antes do rebase, os commits do arquivo de conhecimento do topo da branch saem: a branch volta ao pai do mais antigo.

    O supervisionado empilha um commit do arquivo a cada rodada em que o dono
    promove algo; saem todos, não só o da ponta. As refs andam juntas (a do
    clone e a do repositório do humano, cada uma só se ainda está no commit de
    antes), e a ponta do livro-razão acompanha. O rebase leva então só os
    commits do Goal, um para um. Diz se tirou.

    A branch aberta no checkout do humano (ou em worktree ligado dele) recusa
    antes de qualquer ref andar: a ref do clone que andasse sozinha deixaria o
    Goal preso, sem registro de rebase a retomar, e a chamada seguinte pararia
    em `preparar_area` com uma mensagem que engana. Fica um limite conhecido: a
    queda entre os dois `update-ref` de `mover_as_refs` deixa o clone adiante.
    """
    head = contexto.git.head()
    quantos = _quantos_no_topo(contexto, head)
    if not quantos:
        return False
    pai = contexto.git.rodar("rev-parse", f"{head}~{quantos}").strip()
    recusar_se_aberta(contexto.area_do_goal.repositorio, contexto.area_do_goal.ramo, antes=head, depois=pai)
    mover_as_refs(contexto.area_do_goal, head, pai)
    contexto.registrar_ponta()
    return True


def _quantos_no_topo(contexto: ContextoDoGoal, head: str) -> int:
    """Quantos commits seguidos do arquivo de conhecimento há do `head` para baixo."""
    quantos = 0
    while True:
        commit = commits_entre(contexto.area, f"{head}~{quantos + 1}", f"{head}~{quantos}")
        if not commit or not commit[0].tem_trailer(TRAILER_DO_CONHECIMENTO, CAMINHO_DO_ARQUIVO):
            return quantos
        quantos += 1


def _alheio(contexto: ContextoDoGoal) -> bool:
    """O arquivo existe e nenhuma linha dele é o cabeçalho de geração: foi escrito por gente, e o graphow não o sobrescreve."""
    texto = ler_arquivo(contexto.area)
    return texto is not None and AVISO_DE_GERACAO not in texto.splitlines()


def _ignorado(contexto: ContextoDoGoal) -> bool:
    """O `.gitignore` do repositório (e o `info/exclude`) cobre o caminho do arquivo e o git não o rastreia."""
    return contexto.git.tentar("check-ignore", "-q", "--", CAMINHO_DO_ARQUIVO).codigo == 0


def _aviso(contexto: ContextoDoGoal) -> str:
    """O texto do aviso."""
    return (f" O repositorio ignora {CAMINHO_DO_ARQUIVO} (.gitignore): o orquestrador nao o commitou, e o conhecimento que o "
            f"Goal {contexto.id_goal} promove nao vai com a branch.")
