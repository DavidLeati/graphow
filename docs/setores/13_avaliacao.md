# Setor 13 — Harness de Avaliação

> Documento gerado a partir do código por `graphow docs-gerar`.
> Não edite à mão: a próxima geração sobrescreve. Para mudar o texto de missão
> da ala, edite `DEFINICOES_DE_SETOR` em `src/graphow/documentacao/setores.py`.

**Pacote:** `graphow.avaliacao`

Corpus de tarefas gravadas e medição do tamanho da vista contra o despejo da sessão, com e sem o recorte do grafo. Existe para que essa métrica tenha número em vez de afirmação, e declara o que ela não mede: sucesso de tarefa exige um agente real.

## Inventário

22 módulos · 3397 linhas · 45 classes

| Módulo | Linhas | Papel |
| :--- | ---: | :--- |
| [`avaliacao/__init__.py`](#avaliacaoinit) | 47 | Harness de avaliação: mede o tamanho da vista contra o despejo da sessão sobre um corpus gravado. |
| [`avaliacao/anonimizacao_log.py`](#avaliacaoanonimizacaolog) | 260 | Anonimização do log real para o corpus de regressão do escopo governado. |
| [`avaliacao/cenario_entre_projetos.py`](#avaliacaocenarioentreprojetos) | 190 | Segundo projeto do corpus: mede se um aprendizado do primeiro chega a uma tarefa do segundo. |
| [`avaliacao/cenario_expansao_lateral.py`](#avaliacaocenarioexpansaolateral) | 350 | O caso 14 para 121 da seção 2, montado pelos portões reais: a expansão lateral que o K pega antes da execução. |
| [`avaliacao/cenario_memoria.py`](#avaliacaocenariomemoria) | 126 | Extensão do cenário gravado com a camada de memória: a sessão encerrada e condensada. |
| [`avaliacao/corpus_escopo.py`](#avaliacaocorpusescopo) | 65 | Carrega o corpus anonimizado de escopo e o reconstrói por replay da projeção. |
| [`avaliacao/entre_projetos.py`](#avaliacaoentreprojetos) | 160 | Braço entre projetos: um aprendizado do primeiro projeto chega à tarefa do segundo, e a que custo. |
| [`avaliacao/escala.py`](#avaliacaoescala) | 256 | Medição de escala sobre o grafo que estiver aberto, não sobre um cenário gravado. |
| [`avaliacao/escopo_cobertura.py`](#avaliacaoescopocobertura) | 61 | A cobertura de origem (D): quantas Tasks do histórico o kernel 1.5.0 aceitaria ou recusaria. |
| [`avaliacao/escopo_desvio.py`](#avaliacaoescopodesvio) | 191 | Os eventos de desvio do histórico (A) e a antecedência do alerta (B), pelo placar real de escopo. |
| [`avaliacao/escopo_fila_historica.py`](#avaliacaoescopofilahistorica) | 157 | A fila do histórico (C): o que a ordem antiga serviu e o que a ordem nova serviria, momento a momento. |
| [`avaliacao/escopo_historia.py`](#avaliacaoescopohistoria) | 160 | A história de um Goal no log: quando cada Task nasceu e começou, onde o plano estava e como as criações se agrupam em lotes. |
| [`avaliacao/escopo_historico.py`](#avaliacaoescopohistorico) | 98 | A regressão do escopo governado sobre o histórico real anonimizado: A a E numa medição só. |
| [`avaliacao/escopo_sintetico.py`](#avaliacaoescoposintetico) | 113 | O que o histórico pré-1.5.0 não tem e a medição precisa: plano aprovado, `motivada_por` e respostas de desvio. |
| [`avaliacao/escopo_vista.py`](#avaliacaoescopovista) | 70 | Ferramentas de leitura do corpus de escopo: a vista indexada e o cursor que avança o estado pelo log. |
| [`avaliacao/gerar_corpus_escopo.py`](#avaliacaogerarcorpusescopo) | 58 | Gera o corpus anonimizado de escopo a partir de um banco real, só em leitura. |
| [`avaliacao/medicao.py`](#avaliacaomedicao) | 135 | Medição de tokens por tarefa, com e sem o recorte do grafo. |
| [`avaliacao/recorte_do_log.py`](#avaliacaorecortedolog) | 187 | Recorte do log real que o corpus de escopo preserva: Goals com trabalho, suas Tasks e a vizinhança. |
| [`avaliacao/relatorio.py`](#avaliacaorelatorio) | 150 | Agregação e formatação do relatório de avaliação de tokens por tarefa. |
| [`avaliacao/relatorio_escopo.py`](#avaliacaorelatorioescopo) | 187 | O relatório de `graphow escopo-medir`: as tabelas A a E da regressão do escopo governado, em Markdown. |
| [`avaliacao/retomada.py`](#avaliacaoretomada) | 113 | Braço de retomada: quanto custa recuperar decisões e achados de uma sessão encerrada. |
| [`avaliacao/tarefas_gravadas.py`](#avaliacaotarefasgravadas) | 263 | Corpus de dez tarefas gravadas, com o grafo que as cerca. |

## `avaliacao/__init__.py`

Harness de avaliação: mede o tamanho da vista contra o despejo da sessão sobre um corpus gravado.

### Funções do módulo

- `executar_avaliacao() -> RelatorioDeAvaliacao` — Monta os cenários gravados, mede os três braços e consolida o relatório.

## `avaliacao/anonimizacao_log.py`

Anonimização do log real para o corpus de regressão do escopo governado.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `SAL` | `str` | `'graphow-corpus-escopo-v1'` |
| `PREFIXO_POR_TIPO` | `dict[str, str]` | `{'Task': 'task', 'Goal': 'goal', 'Decision': 'dec', 'Evidence': 'evid',…` |
| `CATEGORICAS` | `frozenset[str]` | `frozenset({'status', 'veredito', 'acao', 'tipo', 'modelo', 'trilha', 'e…` |
| `AUTORES` | `frozenset[str]` | `frozenset({'assumida_por', 'posse_retomada_de', 'aberta_por', 'respondi…` |
| `CONTAGENS` | `frozenset[str]` | `frozenset({'criterio_pronto', 'criterios', 'criterios_aceite', 'fora_do…` |
| `TAMANHO_INICIAL_DO_HASH` | `int` | `6` |

### `Anonimizador`

*serviço* — Converte evento a evento, mantendo os mesmos pseudônimos de ponta a ponta.

- `converter(linha: Mapping[str, Any], bruto: EventoBruto) -> dict[str, Any] | None` — Evento anonimizado, ou None quando ele fica fora do recorte ou nada guarda.
- `propriedades(propriedades: Mapping[str, Any]) -> dict[str, Any]` — Aplica a lista branca às propriedades de um nó.
- `nomes_removidos(chaves: Sequence[str]) -> list[str]` — Nomes de propriedade removida que o corpus conhece, já na forma em que foram gravados.

### `Pseudonimos`

*serviço* — Troca ids por prefixo e hash estável, alongando o hash se dois ids colidirem.

- `atribuir(original: str, prefixo: str) -> str` — Pseudônimo do id, o mesmo em toda chamada com o mesmo original.

### `RotulosDeAutor`

*serviço* — `humano-N`, `agente-N` ou `sistema`, na ordem em que cada autor aparece.

- `de(autor: str) -> str` — Rótulo anônimo do autor, sem nada do nome original.

### Funções do módulo

- `papeis_por_autor(linhas: Sequence[Mapping[str, Any]]) -> dict[str, set[str]]` — Papéis com que cada autor escreveu no log inteiro.
- `anonimizar_eventos(linhas: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]` — Recorta e anonimiza as linhas da tabela `eventos`, na ordem de `seq`.

## `avaliacao/cenario_entre_projetos.py`

Segundo projeto do corpus: mede se um aprendizado do primeiro chega a uma tarefa do segundo.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `ID_PROJETO_SEGUNDO` | `str` | `'proj-segundo'` |
| `ID_SETOR_SEGUNDO` | `str` | `'setor-segundo'` |
| `ID_SESSAO_SEGUNDA` | `str` | `'sess-segunda'` |
| `ID_APRENDIZADO_GLOBAL` | `str` | `'apr-corte-por-secao'` |
| `ID_APRENDIZADO_LEXICO` | `str` | `'apr-eviccao-por-lru'` |
| `ID_APRENDIZADO_ISOLADO` | `str` | `'apr-posse-no-portao'` |
| `MECANISMO_NENHUM` | `str` | `'nenhum'` |
| `TAREFAS_ENTRE_PROJETOS` | `tuple[TarefaEntreProjetos, ...]` | `(TarefaEntreProjetos(id='t2-spans', titulo='Exportar os spans do kernel…` |
| `APRENDIZADOS_GRAVADOS` | `tuple[AprendizadoGravado, ...]` | `(AprendizadoGravado(id=ID_APRENDIZADO_GLOBAL, afirmacao='Nao corte a vi…` |

### `AprendizadoGravado`

*DTO imutável* — Um aprendizado do corpus: a afirmação, como aplicar, de onde saiu e onde vale.

**Campos:** `id: str`, `afirmacao: str`, `como_aplicar: str`, `id_origem: str`, `vale_para: str`, `global_: bool`

### `TarefaEntreProjetos`

*DTO imutável* — Uma tarefa do segundo projeto e o aprendizado do primeiro de que ela depende.

**Campos:** `id: str`, `titulo: str`, `descricao: str`, `id_aprendizado_esperado: str`, `mecanismo_esperado: str`

### Funções do módulo

- `montar_cenario_entre_projetos() -> WriteKernel` — O cenário com memória, mais os aprendizados promovidos e o segundo projeto.

## `avaliacao/cenario_expansao_lateral.py`

O caso 14 para 121 da seção 2, montado pelos portões reais: a expansão lateral que o K pega antes da execução.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `ID_PROJETO` | `str` | `'proj'` |
| `ID_SETOR` | `str` | `'setor'` |
| `ID_SESSAO` | `str` | `'sess'` |
| `ID_GOAL` | `str` | `'goal'` |
| `ID_CRITERIO` | `str` | `'c-criterio'` |
| `ID_FRONTEIRA` | `str` | `'c-fronteira'` |
| `ID_QUESTAO` | `str` | `'q-regra'` |
| `ID_DECISAO` | `str` | `'dec-regra'` |
| `AUTOR_HUMANO` | `str` | `'david'` |
| `AUTOR_PLANEJADOR` | `str` | `'planejador-1'` |
| `TASKS_DO_PLANO` | `int` | `14` |
| `FASES_DO_PLANO` | `int` | `5` |
| `EMERGENTES` | `int` | `9` |
| `SUBDIVISOES` | `int` | `5` |
| `ALVOS_FORA_DA_FRONTEIRA` | `tuple[str, ...]` | `('servico_cobranca/regra.py', 'servico_relatorios/regra.py', 'servico_n…` |
| `TETO_DO_CENARIO` | `int` | `5` |

### `ResultadoDaExpansaoLateral`

*DTO imutável* — As medidas do cenário: o K, a antecedência, a fila antiga contra a nova, a recusa sem ligação e o teto.

**Campos:** `tasks_do_plano: int`, `subdivisoes: int`, `emergentes: int`, `alvos_da_raiz: tuple[str, ...]`, `contador_k_por_emergente: tuple[int, ...]`, `k_dispara_na_emergente: int | None`, `contador_m_por_emergente: tuple[int, ...]`, `m_dispara_na_emergente: int | None`, `raizes_sem_veredito: tuple[str, ...]`, `tasks_iniciadas_no_alerta: int`, `fila_antiga: tuple[str, ...]`, `fila_nova: tuple[str, ...]`, `sem_ligacao_recusada: str | None`, `teto: ResultadoDoTeto`

- `posicao_do_plano() -> tuple[int, int]` — A posição (de 1) da primeira Task do plano na fila antiga e na nova.
- `posicao_da_primeira_emergente() -> tuple[int, int]` — A posição (de 1) da primeira Task emergente na fila antiga e na nova.
- `emergentes_a_frente_do_plano() -> tuple[int, int]` — Quantas emergentes a fila antiga e a nova servem antes da primeira Task do plano.

### `ResultadoDoTeto`

*DTO imutável* — O que o teto de expansão fez com as emergentes: quantas passaram, o que recusou e se um desvio respondido reabre.

**Campos:** `teto: int`, `aceitas_antes_da_recusa: int`, `recusada: str`, `modo_de_falha: str | None`, `aceita_depois_da_resposta: bool`, `lote_inteiro_recusado: bool`

### `_Cenario`

*serviço* — O Goal com plano humano aprovado e a Decision do planejador pronta, sobre um kernel em memória.

- `limiares() -> LimiaresDeDesvio` `[property]` — K e M da política vigente.
- `submeter(papel: PapelAutor) -> ResultadoSubmissao` — Submete o lote sob o papel, com o autor do cenário para ele.
- `placar() -> PlacarDeEscopo` — O placar do Goal com os limiares da política.
- `tentar_emergente(numero: int) -> ResultadoSubmissao` — O planejador tenta criar a emergente `numero`.
- `criar_emergente(numero: int) -> tuple[int, int]` — Cria a emergente e devolve os contadores de K (da raiz) e de M (do Goal), lidos do placar logo depois.
- `criar_subdivisoes(quantas: int, a_partir_de: int) -> None` — O planejador subdivide Tasks do plano, o que o kernel aceita sem critério.
- `responder_desvio() -> None` — O humano responde ao placar do Goal inteiro: zera K e M e reabre o teto.

### Funções do módulo

- `medir_expansao_lateral() -> ResultadoDaExpansaoLateral` — Monta o cenário sem teto, mede o K e a fila, e repete com o teto ligado.

## `avaliacao/cenario_memoria.py`

Extensão do cenário gravado com a camada de memória: a sessão encerrada e condensada.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `ID_NOTA_DE_CONDENSACAO` | `str` | `'nota-condensacao-sess-avaliacao'` |
| `AUTOR_HUMANO` | `str` | `'david'` |
| `AUTOR_REVISOR` | `str` | `'agente-revisor'` |
| `RESUMO_DECLARADO` | `str` | `'Nove das dez tarefas do kernel fechadas; o ciclo de vida pelos hooks f…` |
| `CORPO_DA_CONDENSACAO` | `str` | `'Decisoes vigentes: o item de patch e um dataclass frozen, porque o lot…` |

### Funções do módulo

- `montar_cenario_com_memoria() -> WriteKernel` — O cenário gravado, mais a sessão encerrada e a condensação escrita pelo revisor.
- `estender_com_memoria(kernel: WriteKernel) -> WriteKernel` — Encerra a sessão do corpus e grava a condensação que um revisor escreveria.
- `ids_de_conhecimento_do_corpus() -> tuple[str, ...]` — As decisões e evidências que o corpus gravou, na ordem das tarefas.

## `avaliacao/corpus_escopo.py`

Carrega o corpus anonimizado de escopo e o reconstrói por replay da projeção.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `CAMINHO_DO_CORPUS` | `Path` | `Path(__file__).resolve().parents[3] / 'tests' / 'avaliacao' / 'dados' /…` |

### `CorpusEscopo`

*DTO imutável* — Eventos do corpus em ordem de `seq` e o estado final que o replay produz.

**Campos:** `eventos: tuple[EventoLog, ...]`, `estado: GrafoEstado`

- `estado_ate(seq: int) -> GrafoEstado` — Estado do grafo logo depois do evento `seq`, para as análises temporais.

### Funções do módulo

- `evento_do_corpus(registro: dict[str, Any]) -> EventoLog` — Reconstrói o evento a partir da linha do corpus; o id do evento é derivado do `seq`.
- `ler_registros(caminho: Path) -> Iterable[dict[str, Any]]` — Linhas do corpus, uma por evento, na ordem gravada.
- `carregar_corpus(caminho: Path | None) -> CorpusEscopo` — Lê o corpus e projeta o grafo pelo redutor de produção.

## `avaliacao/entre_projetos.py`

Braço entre projetos: um aprendizado do primeiro projeto chega à tarefa do segundo, e a que custo.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `ORCAMENTO_ENTRE_PROJETOS` | `int` | `1500` |
| `PROFUNDIDADE_MAXIMA` | `int` | `8` |

### `MedicaoEntreProjetos`

*DTO imutável* — Uma tarefa do segundo projeto: o aprendizado chegou, e a que custo em cada braço.

**Campos:** `id_tarefa: str`, `id_aprendizado_esperado: str`, `mecanismo_esperado: str`, `chegou: bool`, `tokens_pela_vista: int`, `tokens_despejo_do_primeiro_projeto: int`, `tokens_busca_cega: int`

### `MedidorEntreProjetos`

*serviço* — Mede, por tarefa do segundo projeto, a vista contra o despejo e a busca cega.

- `medir_todas(tarefas: Sequence[TarefaEntreProjetos]) -> RelatorioEntreProjetos` — Mede cada tarefa gravada do segundo projeto sobre a mesma projeção.

### `RelatorioEntreProjetos`

*DTO imutável* — As medições do braço e o índice semântico com que foram feitas.

**Campos:** `medicoes: tuple[MedicaoEntreProjetos, ...]`, `indice_semantico: str`

- `acertos() -> int` `[property]` — Quantas tarefas receberam o aprendizado de que dependiam.
- `taxa_de_acerto() -> float` `[property]` — Fração de tarefas atendidas, entre 0 e 1.
- `formatar() -> tuple[str, ...]` — Linhas legíveis do braço, prontas para o console.

## `avaliacao/escala.py`

Medição de escala sobre o grafo que estiver aberto, não sobre um cenário gravado.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `ORCAMENTO_DA_MEDICAO` | `int` | `1500` |
| `PROFUNDIDADE_MAXIMA_DA_DESCIDA` | `int` | `8` |
| `TERMOS_DE_SONDAGEM` | `tuple[str, ...]` | `('dados', 'modelo', 'a')` |
| `TIPOS_DE_CONTAINER` | `tuple[TipoNo, ...]` | `(TipoNo.PROJETO, TipoNo.SETOR, TipoNo.SESSAO)` |

### `MedidaDeBusca`

*DTO imutável* — Custo de uma busca, com e sem o limite de resultados.

**Campos:** `termo: str`, `total_encontrado: int`, `tokens_sem_limite: int`, `tokens_com_limite: int`

### `MedidaDeCanvas`

*DTO imutável* — Peso do payload do canvas sob um recorte.

**Campos:** `rotulo: str`, `nos: int`, `kilobytes: float`

### `MedidorDeEscala`

*serviço* — Roda as três medidas sobre a projeção do ramo informado.

- `medir(ramo_id: str) -> RelatorioDeEscala` — Consolida o relatório de escala do ramo.

### `RelatorioDeEscala`

*DTO imutável* — Consolidação das três medidas que decidem se o grafo ainda cabe.

**Campos:** `total_nos: int`, `total_arestas: int`, `canvas: tuple[MedidaDeCanvas, ...]`, `tokens_da_varredura: int`, `tokens_do_caminho_guiado: int`, `passos_do_caminho_guiado: tuple[str, ...]`, `buscas: tuple[MedidaDeBusca, ...]`, `nos_orfaos: tuple[str, ...]`, `milissegundos_do_rollup: float`, `tokens_do_panorama_da_raiz: int`

- `fator_de_reducao_da_navegacao() -> float` `[property]` — Quantas vezes o caminho guiado é mais barato que a varredura cega.
- `formatar() -> tuple[str, ...]` — Linhas legíveis do relatório, prontas para o console.

### Funções do módulo

- `medir_escala(kernel: WriteKernel, ramo_id: str) -> RelatorioDeEscala` — Ponto de entrada da medição de escala sobre um kernel já montado.

## `avaliacao/escopo_cobertura.py`

A cobertura de origem (D): quantas Tasks do histórico o kernel 1.5.0 aceitaria ou recusaria.

### `CoberturaDoGoal`

*DTO imutável* — As Tasks criadas depois do plano, por classe que o classificador real lhes dá.

**Campos:** `id_goal: str`, `por_classe: Mapping[str, int]`, `de_agente: int`, `recusadas_de_agente: int`

- `depois_do_plano() -> int` `[property]` — Quantas Tasks nasceram depois do plano.
- `recusadas() -> int` `[property]` — As que o kernel 1.5.0 recusaria com `ligacao_de_escopo_ausente`.
- `aceitas() -> int` `[property]` — As que têm ligação estrutural válida.

### Funções do módulo

- `medir_cobertura(corpus: CorpusEscopo, historia: HistoriaDoGoal) -> CoberturaDoGoal` — Classifica pelo kernel real, no estado final, cada Task criada depois do plano.

## `avaliacao/escopo_desvio.py`

Os eventos de desvio do histórico (A) e a antecedência do alerta (B), pelo placar real de escopo.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `LIMIARES_DA_PROPOSTA` | `LimiaresDeDesvio` | `LimiaresDeDesvio(por_raiz=3, por_goal=5)` |
| `TODOS_OS_GATILHOS` | `frozenset[str]` | `frozenset({'raiz', 'goal', 'inanicao'})` |
| `SO_O_GATILHO_POR_RAIZ` | `frozenset[str]` | `frozenset({GATILHO_POR_RAIZ})` |

### `ConfiguracaoDoDesvio`

*DTO imutável* — Como medir: os limiares, que gatilhos contam e qual Decision vira a `motivada_por` da Task.

**Campos:** `limiares: LimiaresDeDesvio`, `motivo: EscolhaDoMotivo`, `gatilhos: frozenset[str]`, `com_resposta: bool`

### `DesvioDoGoal`

*DTO imutável* — Os eventos de desvio de um Goal sob os limiares K e M, e quantos lotes foram avaliados.

**Campos:** `id_goal: str`, `configuracao: ConfiguracaoDoDesvio`, `lotes_avaliados: int`, `eventos: tuple[EventoDeDesvio, ...]`

- `total() -> int` `[property]` — Quantos eventos de desvio houve.
- `antes_do_trabalho() -> int` `[property]` — Em quantos eventos o alerta chegou antes de toda a execução das Tasks que cobria.
- `cobertas() -> int` `[property]` — Quantas Tasks emergentes os alertas cobriam, somadas por evento.
- `nao_comecadas() -> int` `[property]` — Dessas, quantas ainda não tinham começado quando o alerta soou.
- `horas_ate_a_primeira_execucao() -> tuple[float, ...]` `[property]` — Por evento com Task ainda não iniciada que depois começou, as horas até a primeira delas.
- `por_gatilho() -> Mapping[str, int]` — Em quantos eventos cada tipo de gatilho esteve entre os disparados.

### `EventoDeDesvio`

*DTO imutável* — Um lote em que algum gatilho disparou: onde, quais gatilhos e o que o alerta cobria.

**Campos:** `lote: int`, `seq: int`, `momento: str`, `tasks_no_lote: int`, `gatilhos: tuple[str, ...]`, `cobertas: int`, `nao_comecadas: int`, `horas_ate_a_primeira_execucao: float | None`

- `chegou_antes_do_trabalho() -> bool` `[property]` — Ao menos uma Task coberta pelo alerta ainda não tinha começado.

### `_Alerta` (NamedTuple)

*serviço* — Os gatilhos que dispararam num lote e as Tasks emergentes que eles cobriam.

**Campos:** `disparados: tuple[GatilhoDeDesvio, ...]`, `cobertas: tuple[TaskDoEscopo, ...]`

### `_Simulacao`

*serviço* — Avança o histórico lote a lote e guarda as respostas que o humano teria dado.

- `avaliar(indice: int, lote: LoteDeCriacao) -> EventoDeDesvio | None` — O evento do lote, ou None quando nenhum gatilho dispara; o evento zera a contagem.

### Funções do módulo

- `medir_desvio(corpus: CorpusEscopo, historia: HistoriaDoGoal, configuracao: ConfiguracaoDoDesvio) -> DesvioDoGoal` — Os eventos de desvio do Goal, com a resposta humana simulada depois de cada um.

## `avaliacao/escopo_fila_historica.py`

A fila do histórico (C): o que a ordem antiga serviu e o que a ordem nova serviria, momento a momento.

### `FilaDoGoal`

*DTO imutável* — Os momentos do Goal e as médias de posição do plano na ordem antiga e na nova.

**Campos:** `id_goal: str`, `momentos: tuple[MomentoDaFila, ...]`

- `emergentes_escolhidas() -> int` `[property]` — Quantas saídas de `pendente` foram de Task emergente.
- `com_plano_pendente() -> int` `[property]` — Emergente escolhida com Task do plano ainda `pendente`, liberada ou não.
- `com_plano_liberado() -> int` `[property]` — Emergente escolhida com Task do plano `pendente` e pronta para a fila.
- `pedidas_pelo_plano() -> int` `[property]` — Das emergentes escolhidas com plano pendente, as que uma Task do plano pedia (faixa 2 da fila).
- `momentos_com_plano_liberado() -> int` `[property]` — Em quantos momentos a fila tinha Task do plano `pendente` e liberada (a escolhida inclusive).
- `pendentes_por_momento() -> float` `[property]` — A média de Tasks `pendente` e liberadas que a fila tinha a cada saída de `pendente`.
- `posicao_media() -> tuple[float, float] | None` — (antiga, nova) da melhor Task do plano, nos momentos em que o plano tinha pendente liberada.

### `MomentoDaFila`

*DTO imutável* — Uma Task que saiu de `pendente`: a classe dela, o plano que esperava e onde o plano ficava na fila.

**Campos:** `seq: int`, `escolhida: str`, `classe: str`, `emergente: bool`, `faixa: int | None`, `pendentes_liberadas: int`, `plano_pendente: int`, `plano_liberado: int`, `posicao_antiga: int | None`, `posicao_nova: int | None`

- `emergente_com_plano_pendente() -> bool` `[property]` — Escolheu emergente enquanto o plano esperava.
- `emergente_com_plano_liberado() -> bool` `[property]` — Escolheu emergente enquanto havia Task do plano pronta para ser servida.

### Funções do módulo

- `medir_fila(corpus: CorpusEscopo, historia: HistoriaDoGoal) -> FilaDoGoal` — Cada saída de `pendente` do Goal a partir do plano, vista no estado logo antes dela.

## `avaliacao/escopo_historia.py`

A história de um Goal no log: quando cada Task nasceu e começou, onde o plano estava e como as criações se agrupam em lotes.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `JANELA_DO_LOTE_SEGUNDOS` | `float` | `120.0` |
| `SEGUNDOS_POR_HORA` | `float` | `3600.0` |

### `HistoriaDoGoal`

*DTO imutável* — O Goal no log: o plano aproximado, as Tasks e os lotes de criação depois do plano.

**Campos:** `id_goal: str`, `seq_do_plano: int`, `tasks: tuple[TaskHistorica, ...]`, `lotes: tuple[LoteDeCriacao, ...]`

- `plano() -> tuple[TaskHistorica, ...]` `[property]` — As Tasks que existiam quando o trabalho começou.
- `depois_do_plano() -> tuple[TaskHistorica, ...]` `[property]` — As Tasks criadas depois do plano.
- `task(id_task: str) -> TaskHistorica` — A Task pelo identificador.

### `LoteDeCriacao`

*DTO imutável* — As Tasks que um mesmo autor abriu em sequência e o fim da escrita da última delas.

**Campos:** `tasks: tuple[str, ...]`, `autor: str`, `seq_fim: int`, `momento_fim: str`

### `TaskHistorica`

*DTO imutável* — Uma Task do Goal: quem a criou, quando, e quando saiu de `pendente` pela primeira vez.

**Campos:** `id: str`, `seq: int`, `autor: str`, `papel: str`, `momento: str`, `inicio_seq: int | None`, `inicio_momento: str | None`

- `comecou_depois_de(seq: int) -> bool` — A Task ainda não tinha saído de `pendente` no `seq` dado.

### Funções do módulo

- `historia_do_goal(corpus: CorpusEscopo, id_goal: str) -> HistoriaDoGoal` — Extrai do corpus as Tasks, o plano aproximado e os lotes de criação do Goal.
- `horas_entre(inicio: str, fim: str) -> float` — As horas de `inicio` a `fim`, dois carimbos ISO do log.

## `avaliacao/escopo_historico.py`

A regressão do escopo governado sobre o histórico real anonimizado: A a E numa medição só.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `HIPOTESES_DE_MOTIVO` | `tuple[EscolhaDoMotivo, ...]` | `(EscolhaDoMotivo.MAIS_RECENTE, EscolhaDoMotivo.MAIS_ANTIGA, EscolhaDoMo…` |

### `MedicaoDeEscopo`

*DTO imutável* — A regressão inteira: um bloco por Goal do corpus e o cenário do caso 14 para 121.

**Campos:** `eventos_do_corpus: int`, `goals: tuple[MedicaoDoGoal, ...]`, `expansao: ResultadoDaExpansaoLateral`

### `MedicaoDoGoal`

*DTO imutável* — Tudo que a regressão mede de um Goal do corpus.

**Campos:** `id_goal: str`, `plano: int`, `total: int`, `lotes: int`, `desvio: DesvioDoGoal`, `desvio_sem_resposta: DesvioDoGoal`, `so_k: Mapping[str, DesvioDoGoal]`, `fila: FilaDoGoal`, `cobertura: CoberturaDoGoal`

### Funções do módulo

- `medir_escopo(corpus: CorpusEscopo | None) -> MedicaoDeEscopo` — Mede cada Goal do corpus, do menor para o maior, e monta o cenário sintético.
- `medir_goal(corpus: CorpusEscopo, historia: HistoriaDoGoal) -> MedicaoDoGoal` — As medições A a D do Goal: o desvio pelo desenho final e só pelo K, a fila e a cobertura.

## `avaliacao/escopo_sintetico.py`

O que o histórico pré-1.5.0 não tem e a medição precisa: plano aprovado, `motivada_por` e respostas de desvio.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `AUTOR_SINTETICO` | `str` | `'avaliacao'` |
| `RESPOSTA_SINTETICA` | `str` | `'seguir'` |

### `EscolhaDoMotivo` (str, Enum)

*serviço* — Qual das Decisions que orientam a Task vira a `motivada_por` dela.

### `Sobreposicao`

*DTO imutável* — O que se injeta no Goal: o `seq` do plano humano, as respostas já dadas e como nasce a `motivada_por`.

**Campos:** `seq_do_plano: int`, `respostas: tuple[Mapping[str, Any], ...]`, `motivo: EscolhaDoMotivo`

### Funções do módulo

- `resposta_humana_sem_raiz(seq: int) -> dict[str, Any]` — A resposta de desvio do humano ao Goal inteiro (sem raiz), que zera K e M.
- `sobrepor(estado: GrafoEstado, id_goal: str, sobreposicao: Sobreposicao) -> GrafoEstado` — Cópia do estado com o plano sintético no Goal e, quando pedido, a `motivada_por` pelo `orienta`.

## `avaliacao/escopo_vista.py`

Ferramentas de leitura do corpus de escopo: a vista indexada e o cursor que avança o estado pelo log.

### `CursorDoCorpus`

*serviço* — Estado do grafo em pontos crescentes do log, sem recomeçar do zero a cada pergunta.

- `estado_ate(seq: int) -> GrafoEstado` — O estado logo depois do evento `seq`; pedir um ponto anterior ao atual recomeça o cursor.
- `vista_ate(seq: int) -> GrafoView` — A vista indexada do estado em `seq`.

### `VistaIndexada` (GrafoView)

*serviço* — `GrafoView` que acha as arestas de um nó por índice, na mesma ordem que a varredura daria.

- `obter_arestas_saida(origem_id: str, tipo_aresta: TipoAresta | None) -> list[ArestaGrafo]` — As arestas que partem do nó, filtradas pelo tipo quando ele vem.
- `obter_arestas_entrada(destino_id: str, tipo_aresta: TipoAresta | None) -> list[ArestaGrafo]` — As arestas que chegam ao nó, filtradas pelo tipo quando ele vem.

## `avaliacao/gerar_corpus_escopo.py`

Gera o corpus anonimizado de escopo a partir de um banco real, só em leitura.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `COLUNAS` | `str` | `'id, seq, timestamp_utc, autor, papel, origem, tipo_evento, payload_jso…` |

### Funções do módulo

- `ler_linhas(caminho_banco: Path) -> list[dict[str, Any]]` — Todas as linhas do ramo principal, lidas com a conexão em modo somente leitura.
- `gravar_corpus(eventos: Sequence[dict[str, Any]], destino: Path) -> int` — Grava um evento por linha, comprimido, de forma determinística; devolve os bytes.
- `main(argv: Sequence[str] | None) -> int` — Lê o banco, anonimiza o recorte e grava o corpus.

## `avaliacao/medicao.py`

Medição de tokens por tarefa, com e sem o recorte do grafo.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `ARESTAS_DE_ALCANCE_DA_SESSAO` | `frozenset[TipoAresta]` | `frozenset({TipoAresta.PRODUZ, TipoAresta.DECOMPOE, TipoAresta.CONTEM})` |
| `PROFUNDIDADE_MAXIMA` | `int` | `8` |

### `MedicaoDaTarefa`

*DTO imutável* — Custo de contexto e esforço humano de uma tarefa gravada.

**Campos:** `id_tarefa: str`, `tokens_com_grafo: int`, `tokens_sem_grafo: int`, `intervencoes_humanas: int`, `concluida: bool`

- `reducao() -> float` `[property]` — Fração do contexto poupada pelo recorte, entre 0 e 1.

### `MedidorDeTarefas`

*serviço* — Executa a medição das dez tarefas gravadas sobre um cenário montado.

- `medir_todas() -> tuple[MedicaoDaTarefa, ...]` — Mede cada tarefa do corpus contra o mesmo cenário gravado.

## `avaliacao/recorte_do_log.py`

Recorte do log real que o corpus de escopo preserva: Goals com trabalho, suas Tasks e a vizinhança.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `MINIMO_DE_TASKS_POR_GOAL` | `int` | `3` |
| `CAMPOS_DE_REFERENCIA` | `frozenset[str]` | `frozenset({'corrige', 'id_alvo', 'substitui'})` |
| `TIPO_GOAL` | `str` | `'Goal'` |
| `TIPO_TASK` | `str` | `'Task'` |
| `TIPO_SESSAO` | `str` | `'Sessao'` |
| `TIPO_RUN` | `str` | `'Run'` |
| `ARESTA_DECOMPOE` | `str` | `'decompoe'` |
| `ARESTA_CONTEM` | `str` | `'contem'` |
| `ARESTA_PRODUZ` | `str` | `'produz'` |

### `EventoBruto`

*DTO imutável* — Evento do banco com o payload já decodificado, a única forma que o recorte lê.

**Campos:** `id: str`, `seq: int`, `tipo_evento: str`, `payload: dict[str, Any]`

### `Historia`

*DTO imutável* — Tudo que o log chegou a criar: tipo de cada nó, arestas e a sessão de cada Run.

**Campos:** `tipos: dict[str, str]`, `arestas: dict[str, tuple[str, str, str]]`, `sessao_do_run: dict[str, str]`, `referencias: dict[str, set[str]]`

### `Recorte`

*DTO imutável* — Nós e arestas que entram no corpus, e os Goals que o motivaram.

**Campos:** `goals: frozenset[str]`, `nos: dict[str, str]`, `arestas: frozenset[str]`

### `_Levantamento`

*serviço* — Acumula, evento a evento, o que o log criou.

- `registrar(evento: EventoBruto) -> None` — Anota o nó, a aresta ou o Run que o evento cria.
- `historia() -> Historia` — Fecha o levantamento; Run ligado só por `produz` ganha a sessão que o produziu.

### Funções do módulo

- `id_do_run(evento: EventoBruto) -> str` — Identificador do Run de um evento de execução, igual ao que a projeção usa.
- `levantar_historia(eventos: Iterable[EventoBruto]) -> Historia` — Varre o log uma vez e junta o que o recorte precisa saber.
- `tasks_por_goal(historia: Historia) -> dict[str, set[str]]` — Tasks alcançáveis de cada Goal por `decompoe`, em qualquer momento da história.
- `calcular_recorte(historia: Historia) -> Recorte` — Goals relevantes, Tasks, vizinhos, referências citadas, ancestrais e Runs das sessões.
- `eventos_brutos(linhas: Sequence[Any]) -> list[EventoBruto]` — Converte as linhas do banco em eventos com payload decodificado.

## `avaliacao/relatorio.py`

Agregação e formatação do relatório de avaliação de tokens por tarefa.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `LIMITES_DECLARADOS` | `tuple[str, ...]` | `("Sucesso de tarefa nao e medido: nenhum agente executa as tarefas, 'co…` |

### `RelatorioDeAvaliacao`

*DTO imutável* — Consolidação das medições: tamanho da vista contra o despejo, por tarefa marcada concluída.

**Campos:** `medicoes: tuple[MedicaoDaTarefa, ...]`, `calibracao: str`, `limites: tuple[str, ...]`, `retomada: MedicaoDeRetomada | None`, `entre_projetos: RelatorioEntreProjetos | None`

- `a_partir_de(medicoes: Sequence[MedicaoDaTarefa]) -> 'RelatorioDeAvaliacao'` — Monta o relatório registrando com que régua os tokens foram medidos.
- `bem_sucedidas() -> tuple[MedicaoDaTarefa, ...]` `[property]` — Somente as tarefas concluídas entram na métrica número um.
- `tokens_por_tarefa_bem_sucedida() -> float` `[property]` — Média de tokens de contexto por tarefa concluída, com o grafo.
- `tokens_por_tarefa_sem_grafo() -> float` `[property]` — Mesma média no braço sem divulgação progressiva.
- `intervencoes_por_tarefa() -> float` `[property]` — Média de respostas humanas exigidas por tarefa concluída.
- `reducao_media() -> float` `[property]` — Fração média de contexto poupada nas tarefas concluídas.
- `formatar() -> tuple[str, ...]` — Linhas legíveis do relatório, prontas para o console.

## `avaliacao/relatorio_escopo.py`

O relatório de `graphow escopo-medir`: as tabelas A a E da regressão do escopo governado, em Markdown.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `SECAO_7` | `Mapping[tuple[int, int], tuple[str, int]]` | `{(12, 14): ('conduzido de perto pelo humano', 0), (5, 35): ('decomposto…` |
| `NOTAS_DE_METODO` | `tuple[str, ...]` | `('- Corpus: logs reais anonimizados, anteriores a ontologia 1.5.0. Limi…` |
| `GATILHOS` | `Mapping[str, str]` | `{'raiz': 'K', 'goal': 'M', 'inanicao': 'I'}` |
| `_HIPOTESES` | `tuple[str, ...]` | `('mais_recente', 'mais_antiga', 'mais_abrangente', 'todas')` |

### Funções do módulo

- `formatar_relatorio(medicao: MedicaoDeEscopo, rotulos: Mapping[str, str] | None) -> tuple[str, ...]` — O relatório inteiro: método, tabelas A a D por Goal e o cenário E.

## `avaliacao/retomada.py`

Braço de retomada: quanto custa recuperar decisões e achados de uma sessão encerrada.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `ORCAMENTO_DA_RETOMADA` | `int` | `1500` |
| `PAPEL_DA_MEDICAO` | `PapelAutor` | `PapelAutor.PLANEJADOR` |
| `TIPOS_DE_CONHECIMENTO` | `frozenset[TipoNo]` | `frozenset({TipoNo.DECISION, TipoNo.EVIDENCE})` |

### `MedicaoDeRetomada`

*DTO imutável* — Custo de retomar uma sessão encerrada, pela abertura da vista e nó a nó.

**Campos:** `id_sessao: str`, `tokens_pela_vista: int`, `tokens_no_a_no: int`, `nos_lidos_um_a_um: int`, `decisoes_vigentes: int`, `decisoes_entregues: int`, `condensacao_entregue: bool`

- `reducao() -> float` `[property]` — Fração do contexto poupada pela abertura da vista, entre 0 e 1.
- `cobertura_completa() -> bool` `[property]` — A abertura só vale o que economiza se entregar toda decisão vigente e a condensação.

### `MedidorDeRetomada`

*serviço* — Compara a abertura da vista da sessão encerrada com a leitura nó a nó.

- `medir(id_sessao: str, orcamento: int) -> MedicaoDeRetomada` — Mede os dois braços sobre a mesma projeção.

## `avaliacao/tarefas_gravadas.py`

Corpus de dez tarefas gravadas, com o grafo que as cerca.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `ID_PROJETO` | `str` | `'proj-avaliacao'` |
| `ID_SETOR` | `str` | `'setor-engenharia'` |
| `ID_SESSAO` | `str` | `'sess-avaliacao'` |
| `ID_GOAL` | `str` | `'goal-substrato'` |
| `ORCAMENTO_PADRAO_DA_MEDICAO` | `int` | `1500` |
| `TAREFAS_GRAVADAS` | `tuple[TarefaGravada, ...]` | `(TarefaGravada(id='t01-parser', titulo='Escrever o parser de JSON Patch…` |

### `DescricaoDeNo`

*DTO imutável* — Rótulo e propriedades de um nó a criar, agrupados para caber na assinatura.

**Campos:** `rotulo: str`, `propriedades: Mapping[str, str]`

### `Ligacao`

*DTO imutável* — As duas pontas e o tipo de uma aresta a criar.

**Campos:** `origem: str`, `destino: str`, `tipo: TipoAresta`

### `TarefaGravada`

*DTO imutável* — Uma tarefa do corpus, com o que basta para medi-la de forma repetível.

**Campos:** `id: str`, `titulo: str`, `criterio_pronto: str`, `papel: PapelAutor`, `concluida: bool`, `depende_de: str`, `pergunta_escalada: str`, `orcamento_tokens: int`, `decisoes: tuple[str, ...]`, `evidencias: tuple[str, ...]`

- `id_questao() -> str` `[property]` — Identificador da Question de escalação desta tarefa, se houver.

### Funções do módulo

- `montar_cenario_gravado() -> WriteKernel` — Reconstrói o grafo das dez tarefas sempre da mesma forma, do zero.

