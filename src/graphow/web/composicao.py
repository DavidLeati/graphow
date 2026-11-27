"""Raiz de composição do servidor web: quem escuta os commits do kernel.

O canal de tempo real é o único observador pós-commit do servidor. O vigia do
log traz para ele o que outros processos escreveram.
"""

from graphow.kernel.write_kernel import WriteKernel
from graphow.web.observador_sse import ObservadorSSE
from graphow.web.sse_controller import SSEWebController
from graphow.web.vigia_do_log import VigiaDoLogExterno


def montar_tempo_real(kernel: WriteKernel, controlador_sse: SSEWebController) -> None:
    """Liga o canal de tempo real ao gancho pós-commit do kernel."""
    kernel.registrar_observador(ObservadorSSE(controlador_sse))


def montar_vigia_do_log(kernel: WriteKernel, controlador_sse: SSEWebController) -> VigiaDoLogExterno:
    """Cria o vigia que publica no canvas o que outros processos escreveram no log.

    O gancho pós-commit cobre só as escritas deste processo. O agente MCP escreve
    de fora, no mesmo banco, e é este vigia que traz esses eventos para o canal.
    """
    return VigiaDoLogExterno(kernel.repositorio, controlador_sse, kernel.repositorio_ramos)
