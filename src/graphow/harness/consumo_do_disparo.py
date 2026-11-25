"""O que o disparo do hook leva para a telemetria: o consumo lido da transcrição, no fim da sessão.

No fim da sessão, a transcrição dela dá os tokens, o modelo que de fato respondeu
e os turnos (`telemetria_do_humano.py` os grava na linha da sessão). O início não
lê nada. Sem consumo, a leitura diz por quê (`motivo_sem_consumo`): antes todo
caso virava o mesmo None, e a linha sem tokens não dizia se faltou o caminho, o
arquivo ou a leitura, e cada causa pede um conserto diferente.
"""

from pathlib import Path

from graphow.harness.entrada_hook import EntradaDeHook
from graphow.harness.servico_harness import FaseDoHarness
from graphow.harness.transcricao import LeituraDaTranscricao, ler_transcricao

MOTIVO_SEM_TRANSCRIPT_PATH: str = "sem_transcript_path"


def ler_disparo(fase: FaseDoHarness, entrada: EntradaDeHook) -> LeituraDaTranscricao:
    """No fim da sessão, a transcrição dela; no início, nada."""
    if fase != FaseDoHarness.FIM:
        return LeituraDaTranscricao()
    if not entrada.transcricao:
        return LeituraDaTranscricao(motivo_sem_consumo=MOTIVO_SEM_TRANSCRIPT_PATH)
    return ler_transcricao(Path(entrada.transcricao))
