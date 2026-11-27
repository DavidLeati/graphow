"""O teste de aceite que lê a configuração que a rodada do aceite trocou vai ao verificador, não ao código (T4n4).

Veio do portão da bancada de 27/11: o critério pedia uma chave no
`package.json`, e o teste de aceite lia o arquivo para conferi-la. A rodada
com a configuração do commit do aceite voltava o arquivo, e o teste falhava
numa asserção por construção: o código o tratava como falha escondida, e
toda entrega que cumpria o critério reprovava. Agora o teste que cita pelo
nome um arquivo trocado é julgado pelo verificador. O que não cita (o
conftest da T2a, o módulo falso) segue com o código, em
test_diferenca_de_configuracao.py.
"""

from pathlib import Path

from graphow.orquestrador.aceite_no_commit import AceiteNoCommit
from graphow.orquestrador.saida_do_aceite import ExecucaoDeAceite

from tests.orquestrador.apoio_laco import aceite_em_pytest, executor_pronto, montar_bancada, verificacao
from tests.orquestrador.test_aceite_intocado import AUTONOMO, FATIA_CERTA, _roteiro
from tests.orquestrador.test_diferenca_de_configuracao import _verificacao_com_parecer, _verificacoes

# O critério pede `testpaths` no pyproject.toml; o commit do aceite não tem o arquivo, e o teste o lê para conferir a chave.
ACEITE_QUE_LE_O_PYPROJECT: str = (
    '"""C1: o pyproject.toml traz testpaths."""\nfrom pathlib import Path\n\n\ndef test_c1_soma():\n'
    '    arquivo = Path("pyproject.toml")\n    texto = arquivo.read_text(encoding="utf-8") if arquivo.exists() else ""\n'
    '    assert "testpaths" in texto\n'
)
COM_TESTPATHS: dict[str, str] = {**FATIA_CERTA, "pyproject.toml": '[tool.pytest.ini_options]\ntestpaths = ["aceite"]\n'}


def _bancada(tmp_path: Path, verificador: list[dict]):  # noqa: ANN202
    """A fatia que entrega a chave pedida, o aceite que lê o pyproject.toml e o verificador dado."""
    roteiro = _roteiro(executor_pronto(COM_TESTPATHS))
    roteiro["aceite"] = [aceite_em_pytest(ACEITE_QUE_LE_O_PYPROJECT)]
    roteiro["executor"] = [roteiro["executor"][0], roteiro["executor"][2], executor_pronto({"notas.txt": "x\n"})]
    roteiro["verificador"] = verificador
    return montar_bancada(tmp_path, roteiro)


def test_teste_que_le_a_configuracao_trocada_fecha_com_o_parecer_legitima(tmp_path: Path) -> None:
    """T4n4.1: o critério pede a chave, o teste a confere; com `legitima` o critério atende e o Goal fecha."""
    bancada = _bancada(tmp_path, [_verificacao_com_parecer("legitima")])

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    final = _verificacoes(bancada)[-1].propriedades
    diferenca = next(d for d in final["diferencas_de_configuracao"] if d["teste"] == "test_c1_soma")
    assert (diferenca["destino"], diferenca["parecer"], diferenca["com_a_entregue"], diferenca["com_a_do_aceite"]) == (
        "verificador", "legitima", True, False)
    assert final["achados"] == []
    briefing = bancada.chamadas("verificador")[0]["stdin"]
    assert 'criterio "C1", teste "test_c1_soma"' in briefing and "le o arquivo de configuracao" in briefing


def test_teste_que_le_a_configuracao_trocada_com_ilegitima_vira_bloqueante_edge_case(tmp_path: Path) -> None:
    """T4n4.2: o parecer `ilegitima` vira o bloqueante da diferença, com as duas saídas."""
    bancada = _bancada(tmp_path, [_verificacao_com_parecer("ilegitima"), _verificacao_com_parecer("legitima")])

    bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    primeira = _verificacoes(bancada)[0]
    titulo = "A configuracao entregue muda o que o teste de aceite test_c1_soma de C1 prova"
    assert [(a.texto("titulo"), a.gravidade) for a in primeira.achados] == [(titulo, "bloqueante")]
    assert "esconde a falha" not in " ".join(a.texto("titulo") for a in primeira.achados)


def test_teste_que_le_a_configuracao_sem_parecer_e_saida_invalida_edge_case(tmp_path: Path) -> None:
    """T4n4.2: a verificação sem o parecer da diferença não confere; a retomada o pede, e a segunda vale."""
    bancada = _bancada(tmp_path, [verificacao("atende"), _verificacao_com_parecer("legitima")])

    parada = bancada.orquestrador().iniciar_da_spec(bancada.spec, bancada.repositorio, AUTONOMO)

    assert parada.fechou, parada.mensagem
    chamadas = bancada.chamadas("verificador")
    assert len(chamadas) == 2
    assert "falta o parecer da diferenca de configuracao do teste test_c1_soma de C1" in chamadas[1]["stdin"]


def _execucao(passou: bool) -> ExecucaoDeAceite:
    """Uma execução do teste de C1: verde, ou vermelha numa asserção."""
    comando = "python -P -m pytest aceite/a.py::test_a"
    if passou:
        return ExecucaoDeAceite("C1", "test_a", comando, 0, "1 passed in 0.01s\n")
    saida = ("    def test_a():\n>       assert 0 == 5\nE   assert 0 == 5\n\naceite/a.py:2: AssertionError\n"
             "FAILED aceite/a.py::test_a - assert 0 == 5\n1 failed in 0.01s\n")
    return ExecucaoDeAceite("C1", "test_a", comando, 1, saida)


def test_so_o_teste_que_cita_o_arquivo_trocado_vai_ao_verificador_edge_case() -> None:
    """T4n4.3: a mesma falha de asserção é escondida para quem não cita o arquivo trocado, e a julgar para quem cita."""
    sem_citar = AceiteNoCommit((_execucao(True),), (_execucao(False),), ("pyproject.toml",), "abc")
    citando = AceiteNoCommit((_execucao(True),), (_execucao(False),), ("pyproject.toml",), "abc", leem_a_configuracao=(("C1", "test_a"),))

    assert sem_citar.chaves_a_julgar() == () and len(sem_citar.escondidas()) == 1
    assert citando.chaves_a_julgar() == (("C1", "test_a"),) and citando.escondidas() == ()
