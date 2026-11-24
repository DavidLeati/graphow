"""Testes do braço entre projetos: o aprendizado do primeiro projeto chega à tarefa do segundo."""

from collections.abc import Sequence

from graphow.avaliacao import executar_avaliacao
from graphow.avaliacao.cenario_entre_projetos import (
    ID_APRENDIZADO_ISOLADO,
    ID_APRENDIZADO_LEXICO,
    TAREFAS_ENTRE_PROJETOS,
    montar_cenario_entre_projetos,
)
from graphow.avaliacao.entre_projetos import ORCAMENTO_ENTRE_PROJETOS, MedidorEntreProjetos
from graphow.context.materializer import MaterializadorContexto
from graphow.context.aprendizados_aplicaveis import IndiceSemantico
from graphow.core.models import NoGrafo


def test_apenas_global_atravessa_projetos_sem_indice_semantico_nominal() -> None:
    """Decisao 17: heranca resolve o global; o lexico nao atravessa projetos mesmo com palavras em comum."""
    relatorio = MedidorEntreProjetos(montar_cenario_entre_projetos()).medir_todas()

    por_tarefa = {medicao.id_tarefa: medicao for medicao in relatorio.medicoes}
    assert por_tarefa["t2-spans"].chegou is True
    assert por_tarefa["t2-cache"].chegou is False
    assert por_tarefa["t2-migracao"].chegou is False
    assert relatorio.acertos == 1
    assert relatorio.indice_semantico == "nulo"


def test_aprendizado_chega_dentro_do_orcamento_e_abaixo_do_despejo_nominal() -> None:
    """A tarefa recebe o aprendizado em 1500 tokens, muito abaixo de despejar o primeiro projeto."""
    relatorio = MedidorEntreProjetos(montar_cenario_entre_projetos()).medir_todas()

    for medicao in relatorio.medicoes:
        assert medicao.tokens_pela_vista <= ORCAMENTO_ENTRE_PROJETOS
        assert medicao.tokens_pela_vista < medicao.tokens_despejo_do_primeiro_projeto
        assert medicao.tokens_busca_cega > 0


class _IndiceQueConheceOsLocais(IndiceSemantico):
    """Índice de teste que sugere os aprendizados do outro projeto que a herança não alcança."""

    def sugerir(self, texto: str, candidatos: Sequence[NoGrafo]) -> tuple[str, ...]:
        """Sugere os aprendizados não globais do primeiro projeto para qualquer tarefa."""
        return (ID_APRENDIZADO_LEXICO, ID_APRENDIZADO_ISOLADO)

    def descrever(self) -> str:
        """Nome do índice de teste."""
        return "fixo"


def test_indice_semantico_injetado_fecha_a_lacuna_nominal() -> None:
    """É o ponto de injeção da etapa 4: com um índice, as tarefas sem alcance global também são atendidas."""
    materializador = MaterializadorContexto(indice_semantico=_IndiceQueConheceOsLocais())

    relatorio = MedidorEntreProjetos(montar_cenario_entre_projetos(), materializador).medir_todas()

    assert relatorio.acertos == len(TAREFAS_ENTRE_PROJETOS)
    assert relatorio.indice_semantico == "fixo"


def test_relatorio_publica_o_braco_entre_projetos_nominal() -> None:
    """O número viaja no relatório de `graphow avaliar`, com a taxa de acerto declarada."""
    texto = "\n".join(executar_avaliacao().formatar())

    assert "ENTRE PROJETOS" in texto
    assert "Taxa de acerto: 1/3" in texto
