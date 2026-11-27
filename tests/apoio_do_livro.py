"""Apoio de montagem dos testes: o grafo na forma nova, com o autor certo de cada nó.

Usado pelos testes de kernel, storage, observabilidade, core e linhagem (T4h1)
e, na onda seguinte, pelos de web e de leitura. A forma nova (`T4-regras.md`):

- o Goal pende do Projeto por `contem`, e o livro-razão pende do Goal por
  `contem`: Criterio, Decision, Task, Artifact, Evidence, Achado e Question;
- a Sessao pende do Projeto por `contem` e só produz o que a memória grava:
  Aprendizado, Evidence e Decision;
- quem escreve é o humano (`david`) ou o orquestrador (que diz o Goal que
  conduz). Nenhum papel de agente assina lote.

Funções de lote devolvem `tuple[ItemPatch, ...]` e não tocam o kernel; as de
submissão passam pelos quatro portões; `gravar_legado` não passa por portão
nenhum e grava como evento o que o banco do dono já guarda do jeito antigo
(Setor, Note, Constraint, Run, Governanca, papel de agente), para o teste de
leitura de dado legado. A forma das funções é estável: os cartões T4h2 e T4h3
dependem dela.
"""

from collections.abc import Iterable, Mapping
from typing import Any

from graphow.core.types import PapelAutor
from graphow.kernel.composicao import montar_kernel_em_memoria
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.kernel.conversao_eventos import ConversorPatchParaEventos
from graphow.kernel.write_kernel import ResultadoSubmissao, WriteKernel

AUTOR_HUMANO: str = "david"
AUTOR_ORQUESTRADOR: str = "graphow-orquestrar"
CONDUCAO: dict[str, Any] = {"orquestracao": {"modo": "autonomo"}}
TIPOS_DO_GOAL: frozenset[str] = frozenset(
    {"Criterio", "Decision", "Task", "Artifact", "Evidence", "Achado", "Question"}
)
TIPOS_DA_SESSAO: frozenset[str] = frozenset({"Aprendizado", "Evidence", "Decision"})
LOCALIZACAO_DA_EVIDENCIA: dict[str, str] = {"fonte": "chamado 1", "trecho": "o campo aceita lixo"}


def no(id_no: str, tipo: str, /, **propriedades: Any) -> ItemPatch:
    """A criação de um nó de rótulo igual ao id. `tipo` é o valor do enum (`"Goal"`)."""
    valor = {"id": id_no, "tipo": tipo, "rotulo": id_no, "propriedades": dict(propriedades)}
    return ItemPatch(op=OperacaoPatch.ADD, path=f"/nos/{id_no}", value=valor)


def aresta(origem: str, destino: str, tipo: str) -> ItemPatch:
    """A criação de uma aresta de id derivado das pontas: `<tipo>-<origem>-<destino>`."""
    id_aresta = f"{tipo}-{origem}-{destino}"
    valor = {"id": id_aresta, "origem_id": origem, "destino_id": destino, "tipo": tipo}
    return ItemPatch(op=OperacaoPatch.ADD, path=f"/arestas/{id_aresta}", value=valor)


def propriedade(id_no: str, chave: str, valor: object) -> ItemPatch:
    """A escrita de uma propriedade de nó que já existe."""
    return ItemPatch(op=OperacaoPatch.REPLACE, path=f"/nos/{id_no}/propriedades/{chave}", value=valor)


def lote_do_projeto(id_projeto: str = "proj", **propriedades: Any) -> tuple[ItemPatch, ...]:
    """O Projeto, raiz da contenção."""
    return (no(id_projeto, "Projeto", **propriedades),)


def lote_do_goal(id_goal: str = "goal", *, projeto: str = "proj", **propriedades: Any) -> tuple[ItemPatch, ...]:
    """O Goal e o `contem` que o pendura do Projeto. O Projeto já existe."""
    return (no(id_goal, "Goal", **propriedades), aresta(projeto, id_goal, "contem"))


def lote_sob_o_goal(id_no: str, tipo: str, /, *, goal: str = "goal", **propriedades: Any) -> tuple[ItemPatch, ...]:
    """Um nó do livro-razão e o `contem` que o pendura do Goal. O Goal já existe."""
    assert tipo in TIPOS_DO_GOAL, f"{tipo} nao pende do Goal"
    return (no(id_no, tipo, **propriedades), aresta(goal, id_no, "contem"))


def lote_da_sessao(id_sessao: str = "sess", *, projeto: str = "proj", **propriedades: Any) -> tuple[ItemPatch, ...]:
    """A Sessao e o `contem` que a pendura do Projeto. O Projeto já existe."""
    return (no(id_sessao, "Sessao", **propriedades), aresta(projeto, id_sessao, "contem"))


def lote_da_memoria(id_no: str, tipo: str, /, *, sessao: str = "sess", **propriedades: Any) -> tuple[ItemPatch, ...]:
    """Um nó que a Sessao produz (`Aprendizado`, `Evidence` ou `Decision`), com o `produz`. A Sessao já existe."""
    assert tipo in TIPOS_DA_SESSAO, f"a Sessao nao produz {tipo}"
    return (no(id_no, tipo, **propriedades), aresta(sessao, id_no, "produz"))


def lote_do_projeto_com_goal(**propriedades_do_goal: Any) -> tuple[ItemPatch, ...]:
    """Projeto `proj` e Goal `goal` sob ele."""
    return (*lote_do_projeto(), *lote_do_goal(**propriedades_do_goal))


def submeter(kernel: WriteKernel, operacoes: Iterable[ItemPatch], papel: PapelAutor = PapelAutor.HUMANO, *,
             goal: str = "goal", autor: str = "") -> ResultadoSubmissao:
    """O lote aos portões. O orquestrador conduz `goal`; o humano assina como `david`."""
    conduzido = goal if papel == PapelAutor.ORQUESTRADOR else None
    nome = autor or (AUTOR_ORQUESTRADOR if papel == PapelAutor.ORQUESTRADOR else AUTOR_HUMANO)
    dados = DadosPropostaPatch(autor=nome, papel=papel, operacoes=tuple(operacoes), justificativa="teste",
                               goal_conduzido=conduzido)
    return kernel.submeter_patch(PropostaPatch.criar(dados))


def submeter_como_orquestrador(kernel: WriteKernel, operacoes: Iterable[ItemPatch], *, goal: str = "goal") -> ResultadoSubmissao:
    """O lote do orquestrador sobre o Goal que ele conduz."""
    return submeter(kernel, operacoes, PapelAutor.ORQUESTRADOR, goal=goal)


def aceitar(kernel: WriteKernel, operacoes: Iterable[ItemPatch], papel: PapelAutor = PapelAutor.HUMANO, *,
            goal: str = "goal") -> WriteKernel:
    """Submete o lote, exige que passe e devolve o kernel, para encadear a montagem."""
    recibo = submeter(kernel, operacoes, papel, goal=goal)
    assert recibo.sucesso, recibo.mensagem
    return kernel


def kernel_com(operacoes: Iterable[ItemPatch], papel: PapelAutor = PapelAutor.HUMANO, *, goal: str = "goal") -> WriteKernel:
    """Um kernel em memória que já aceitou o lote."""
    return aceitar(montar_kernel_em_memoria(), operacoes, papel, goal=goal)


def kernel_com_goal(**propriedades_do_goal: Any) -> WriteKernel:
    """Um kernel em memória com o Projeto `proj` e o Goal `goal` sob ele, escritos pelo humano."""
    return kernel_com(lote_do_projeto_com_goal(**propriedades_do_goal))


def kernel_com_goal_conduzido(**propriedades_do_goal: Any) -> WriteKernel:
    """O Goal `goal` com a configuração do laço (`orquestracao`): o orquestrador o conduz."""
    return kernel_com_goal(**{**CONDUCAO, **propriedades_do_goal})


def kernel_com_sessao(**propriedades_da_sessao: Any) -> WriteKernel:
    """Um kernel em memória com o Projeto `proj` e a Sessao `sess` sob ele."""
    return kernel_com((*lote_do_projeto(), *lote_da_sessao(**propriedades_da_sessao)))


def gravar_legado(kernel: WriteKernel, operacoes: Iterable[ItemPatch], papel: PapelAutor = PapelAutor.HUMANO, *,
                  autor: str = "") -> int:
    """Grava como evento, sem portão, o andaime que o banco do dono guarda do jeito antigo.

    Serve ao teste que lê dado legado: Setor, Note, Constraint, Run, Governanca,
    `contem` por Setor, `produz` de Sessao para Task, ou lote assinado por papel
    de agente. Devolve o último `seq` do log.
    """
    dados = DadosPropostaPatch(autor=autor or AUTOR_HUMANO, papel=papel, operacoes=tuple(operacoes),
                               justificativa="legado")
    proposta = PropostaPatch.criar(dados)
    repositorio = kernel.repositorio
    eventos = ConversorPatchParaEventos().converter(proposta, repositorio.obter_ultimo_seq(proposta.ramo_id))
    repositorio.append_eventos(eventos)
    return repositorio.obter_ultimo_seq(proposta.ramo_id)


def lote_legado_projeto_setor_sessao(sufixo: str = "") -> tuple[ItemPatch, ...]:
    """O andaime antigo: Projeto, Setor e Sessao, ligados por `contem`. Só para `gravar_legado`."""
    projeto, setor, sessao = f"proj{sufixo}", f"setor{sufixo}", f"sess{sufixo}"
    return (
        no(projeto, "Projeto"), no(setor, "Setor"), aresta(projeto, setor, "contem"),
        no(sessao, "Sessao"), aresta(setor, sessao, "contem"),
    )


def legado_produzido_pela_sessao(sessao: str, id_no: str, tipo: str, /, **propriedades: Any) -> tuple[ItemPatch, ...]:
    """Um nó de qualquer tipo pendurado numa Sessao por `produz`, como o banco antigo tem. Só para `gravar_legado`."""
    return (no(id_no, tipo, **propriedades), aresta(sessao, id_no, "produz"))


def propriedades_do_no(kernel: WriteKernel, id_no: str) -> Mapping[str, Any]:
    """As propriedades que o kernel projeta para o nó."""
    return kernel.obter_view().obter_no(id_no).propriedades
