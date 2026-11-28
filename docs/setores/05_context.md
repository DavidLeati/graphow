# Setor 05 — Divulgação Progressiva

> Documento gerado a partir do código por `graphow docs-gerar`.
> Não edite à mão: a próxima geração sobrescreve. Para mudar o texto de missão
> da ala, edite `DEFINICOES_DE_SETOR` em `src/graphow/documentacao/setores.py`.

**Pacote:** `graphow.context`

Recorta o subgrafo relevante ao alvo por papel e o renderiza sob orçamento estrito de tokens, descartando seções por prioridade.

## Inventário

27 módulos · 3378 linhas · 31 classes

| Módulo | Linhas | Papel |
| :--- | ---: | :--- |
| [`context/alcance_do_aprendizado.py`](#contextalcancedoaprendizado) | 72 | O alcance do aprendizado na forma C: o Projeto e o global, com o Setor gravado lido como o Projeto que o contém. |
| [`context/aprendizados_aplicaveis.py`](#contextaprendizadosaplicaveis) | 319 | A seção Aprendizados Aplicaveis: os aprendizados que alcançam o alvo, por herança, por léxico ou por índice. |
| [`context/contencao.py`](#contextcontencao) | 37 | O que pende de um nó pela contenção, de uma vez só. |
| [`context/corte.py`](#contextcorte) | 106 | Escada de degradação da vista sob pressão de orçamento, em uma tabela só. |
| [`context/evidencia_conferida.py`](#contextevidenciaconferida) | 49 | A Evidence na vista com a conferência dela na ponta, logo depois do id. |
| [`context/exploracao.py`](#contextexploracao) | 111 | Exploração limitada do subgrafo a partir de um nó alvo. |
| [`context/fechamento.py`](#contextfechamento) | 194 | Seção de fechamento: como uma sessão encerrada se apresenta a quem a retoma. |
| [`context/fechamento_do_goal.py`](#contextfechamentodogoal) | 148 | O fechamento do Goal: a vista do Goal que o laço integrou abre pelo que ele deixou. |
| [`context/legado.py`](#contextlegado) | 57 | Os tipos legados na vista: contados numa linha, nunca listados um a um. |
| [`context/lista_por_promover.py`](#contextlistaporpromover) | 99 | A lista do que espera promoção, por Projeto: a leitura do comando `aprendizados-por-promover`. |
| [`context/materializer.py`](#contextmaterializer) | 142 | Motor de materialização de vistas de contexto com orçamento de tokens. |
| [`context/memoria.py`](#contextmemoria) | 175 | O Aprendizado como o grafo o lê: alcance, origem, substituição e a linha que a vista carrega. |
| [`context/orientacao.py`](#contextorientacao) | 67 | As decisões que valem para um trabalho: as que o orientam e as que orientam quem o contém. |
| [`context/panorama.py`](#contextpanorama) | 138 | Seção de panorama: os filhos de um contêiner resumidos, em vez de listados. |
| [`context/pendencias_de_memoria.py`](#contextpendenciasdememoria) | 168 | O pedido de memória como projeção: o que falta condensar e o que falta consolidar. |
| [`context/politicas.py`](#contextpoliticas) | 273 | A política da vista: a do humano, a única que lê o grafo. |
| [`context/protocolo.py`](#contextprotocolo) | 41 | O protocolo da memória dito ao agente: o mesmo texto no hook de início e no aperto de mão do MCP. |
| [`context/renderizacao.py`](#contextrenderizacao) | 160 | Renderização em Markdown de um recorte de contexto sob orçamento de tokens. |
| [`context/restricoes_de_escopo.py`](#contextrestricoesdeescopo) | 75 | A restrição como a vista a mostra: com o id, o `tipo` e os critérios de aceite à frente. |
| [`context/secoes.py`](#contextsecoes) | 273 | Seções que compõem uma vista de contexto e sua ordem de descarte. |
| [`context/substituicao.py`](#contextsubstituicao) | 51 | Marcação de proveniência e de decisões substituídas nas linhas da vista. |
| [`context/token_counter.py`](#contexttokencounter) | 40 | Fachada de contagem de tokens sobre o estimador calibrado corrente. |
| [`context/tokenizacao.py`](#contexttokenizacao) | 113 | Estimadores de tokens atrás de uma interface, calibrados por classe de caractere. |
| [`context/vista_do_goal.py`](#contextvistadogoal) | 273 | A vista de um Goal: o que o aceite pede, o que se decidiu e em que pé está o trabalho. |
| [`context/vista_do_projeto.py`](#contextvistadoprojeto) | 101 | A vista de um Projeto: os Goals com o estado e as sessões que guardaram memória. |
| [`context/vizinhanca.py`](#contextvizinhanca) | 83 | Montagem da seção de vizinhos: ordem por relevância e corte por tipo. |

## `context/alcance_do_aprendizado.py`

O alcance do aprendizado na forma C: o Projeto e o global, com o Setor gravado lido como o Projeto que o contém.

### Funções do módulo

- `alcances_efetivos(no: NoGrafo, view: GrafoView) -> tuple[str, ...]` — Onde o aprendizado vale: a marca global, os Projetos gravados e o Projeto de cada Setor gravado, sem repetir.
- `projetos_de_alcance(no: NoGrafo, view: GrafoView) -> tuple[str, ...]` — Só os Projetos para os quais o aprendizado vale, pelo gravado ou pelo Setor gravado.
- `projeto_de_origem(id_aprendizado: str, view: GrafoView) -> str` — O Projeto onde o aprendizado nasceu, subindo `produz` e `contem` com ou sem Setor no caminho; vazio se não há.
- `projeto_do_setor(id_setor: str, view: GrafoView) -> str` — O Projeto que contém o Setor, o de menor id se for mais de um; vazio se nenhum.
- `motivo_de_recusa_do_alvo(id_alvo: str, view: GrafoView) -> str` — Por que o alvo da promoção não serve, dizendo o Projeto a usar; vazio quando o alvo serve.

## `context/aprendizados_aplicaveis.py`

A seção Aprendizados Aplicaveis: os aprendizados que alcançam o alvo, por herança, por léxico ou por índice.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `TITULO_APRENDIZADOS` | `str` | `'Aprendizados Aplicaveis'` |
| `ORDEM_DE_EXIBICAO_DOS_APRENDIZADOS` | `int` | `2` |
| `CAMPO_DESCRICAO` | `str` | `'descricao'` |
| `PROFUNDIDADE_DA_HERANCA` | `int` | `8` |
| `LIMITE_DE_CASAMENTOS_LEXICAIS` | `int` | `5` |
| `LIMITE_DE_LINHAS_INTEIRAS_POR_HERANCA` | `int` | `5` |
| `MINIMO_DE_PALAVRAS_CASADAS` | `int` | `2` |
| `SUFIXO_DE_LINHAS_CURTAS` | `str` | `'linhas curtas: expandir_no traz como aplicar e origem'` |
| `MECANISMO_HERANCA` | `str` | `'heranca'` |
| `MECANISMO_LEXICO` | `str` | `'lexico'` |
| `MECANISMO_SEMANTICO` | `str` | `'semantico'` |

### `AprendizadoAplicavel`

*DTO imutável* — Um aprendizado que alcançou o alvo: por qual mecanismo, quanto casa com ele e em que forma vai.

**Campos:** `no: NoGrafo`, `mecanismo: str`, `alcance: str`, `casamento: int`, `inteiro: bool`, `peso: float`

### `IndiceSemantico` (ABC)

*contrato* — Recuperação por sentido, para quando herança e léxico não atravessam projetos.

- `sugerir(texto: str, candidatos: Sequence[NoGrafo]) -> tuple[str, ...]` `[abstract]` — Identificadores dos candidatos aplicáveis ao texto, em ordem.
- `descrever() -> str` `[abstract]` — Nome do índice em uso, para o relatório de avaliação declarar.

### `IndiceSemanticoNulo` (IndiceSemantico)

*serviço* — O padrão: não sugere nada e não custa nada.

- `sugerir(texto: str, candidatos: Sequence[NoGrafo]) -> tuple[str, ...]` — Nenhuma sugestão.
- `descrever() -> str` — Nome do índice nulo.

### `PedidoDeMemoria`

*DTO imutável* — O que a seção precisa: o alvo, a projeção, o índice e o instante de referência.

**Campos:** `alvo: NoGrafo`, `view: GrafoView`, `indice: IndiceSemantico`, `agora: str`, `incluir_descricao: bool`

- `instante() -> str` `[property]` — Instante ISO contra o qual `valido_ate` é comparado; o relógio, se não vier.
- `texto_do_alvo() -> str` `[property]` — Título e, quando pedido, descrição do alvo, que é o que o léxico e o índice comparam.
- `palavras_do_alvo() -> frozenset[str]` `[property]` — As palavras que dizem do que o alvo trata: decidem o casamento e a linha inteira.

### Funções do módulo

- `montar_secao_de_aprendizados(pedido: PedidoDeMemoria) -> SecaoContexto` — Monta a seção nos três passos, agrupada por mecanismo para encolher sob orçamento.

## `context/contencao.py`

O que pende de um nó pela contenção, de uma vez só.

### Funções do módulo

- `descendentes(view: GrafoView, id_raiz: str) -> tuple[NoGrafo, ...]` — Tudo o que pende da raiz por `contem`, `produz` ou `decompoe`, sem ela, na ordem do log.

## `context/corte.py`

Escada de degradação da vista sob pressão de orçamento, em uma tabela só.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `LIMITES_DE_VIZINHOS_POR_TIPO` | `tuple[int, ...]` | `(8, 4, 2, 1)` |
| `LIMITES_DE_RESTRICOES` | `tuple[int, ...]` | `(1024, 64, 32, 16, 8, 4, 2, 1)` |
| `_CONTEXTO` | `frozenset[PrioridadeRetencao]` | `frozenset({PrioridadeRetencao.CONTEXTO})` |
| `_APOIO` | `frozenset[PrioridadeRetencao]` | `_CONTEXTO | {PrioridadeRetencao.APOIO}` |
| `_MAIS_DECISOES` | `frozenset[PrioridadeRetencao]` | `_APOIO | {PrioridadeRetencao.DECISOES}` |
| `_MAIS_BLOQUEIOS` | `frozenset[PrioridadeRetencao]` | `_MAIS_DECISOES | {PrioridadeRetencao.BLOQUEIOS}` |
| `_MAIS_NAVEGACAO` | `frozenset[PrioridadeRetencao]` | `_MAIS_BLOQUEIOS | {PrioridadeRetencao.NAVEGACAO, PrioridadeRetencao.MEM…` |
| `_MAIS_ESCOPO` | `frozenset[PrioridadeRetencao]` | `_MAIS_NAVEGACAO | {PrioridadeRetencao.ESCOPO}` |
| `_TUDO_MENOS_O_ALVO` | `frozenset[PrioridadeRetencao]` | `_MAIS_ESCOPO | {PrioridadeRetencao.RESTRICOES}` |

### `PlanoDeCorte`

*DTO imutável* — Um degrau da escada: o que se abre mão, se a memória vai resumida e quanto a vizinhança encolhe.

**Campos:** `prioridades_descartadas: frozenset[PrioridadeRetencao]`, `limite_de_vizinhos: int | None`, `memoria_resumida: bool`, `limite_de_restricoes: int | None`

- `houve_corte() -> bool` `[property]` — Indica se algo foi omitido, para o aviso de truncagem no texto.

### Funções do módulo

- `montar_escada_de_corte() -> tuple[PlanoDeCorte, ...]` — Consulta pura: os degraus, do texto mais completo ao mais enxuto.

## `context/evidencia_conferida.py`

A Evidence na vista com a conferência dela na ponta, logo depois do id.

### Funções do módulo

- `formatar_evidencia_em_linha(no: NoGrafo, conferencia: ConferenciaDaEvidencia | None) -> str` — A linha do nó, com o estado da conferência (e o motivo, quando há) entre colchetes depois do id.
- `com_a_marca_da_conferencia(linha: str, no: NoGrafo, conferencia: ConferenciaDaEvidencia | None) -> str` — A linha `- [id] ...` do nó com a marca da conferência logo depois do id; sem conferência, a linha.
- `montar_secao_de_evidencias(titulo: str, nos: Sequence[NoGrafo], ordens: tuple[int, PrioridadeRetencao]) -> SecaoContexto` — A seção de Evidence, cada uma conferida na hora da leitura.

## `context/exploracao.py`

Exploração limitada do subgrafo a partir de um nó alvo.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `SALTOS_MAXIMOS_PADRAO` | `int` | `3` |

### `DirecaoTravessia` (str, Enum)

*serviço* — Sentido em que uma aresta é percorrida durante a exploração.

### `ExploradorSubgrafo`

*serviço* — Percorre o grafo em largura, restrito a tipos de aresta e a um raio de saltos.

- `coletar_alcancaveis(pedido: PedidoExploracao) -> tuple[NoGrafo, ...]` — Consulta pura: nós alcançáveis a partir do alvo, sem incluir o próprio alvo.
- `coletar_origens_diretas(id_alvo: str, tipo_aresta: TipoAresta) -> tuple[NoGrafo, ...]` — Nós que apontam diretamente para o alvo por um tipo específico de aresta.

### `PedidoExploracao`

*DTO imutável* — Parâmetros imutáveis de uma travessia a partir do nó alvo.

**Campos:** `id_alvo: str`, `tipos_de_aresta: frozenset[TipoAresta]`, `direcao: DirecaoTravessia`, `saltos_maximos: int`

## `context/fechamento.py`

Seção de fechamento: como uma sessão encerrada se apresenta a quem a retoma.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `TITULO_FECHAMENTO` | `str` | `'Fechamento da Sessao (encerrada: leia isto antes de descer)'` |
| `ORDEM_DE_EXIBICAO_DO_FECHAMENTO` | `int` | `0` |
| `ACAO_DE_CONDENSACAO` | `str` | `'condensacao_de_sessao'` |
| `CAMPO_ACAO` | `str` | `'acao'` |
| `CAMPO_ALVO` | `str` | `'id_alvo'` |
| `CAMPO_CORPO` | `str` | `'corpo'` |
| `CAMPO_RESUMO` | `str` | `'resumo'` |
| `CAMPO_CONDENSACAO` | `str` | `'condensacao'` |
| `CAMPO_ORIGENS_DA_CONDENSACAO` | `str` | `'condensacao_origens'` |
| `CAMPO_CONDENSADA_POR` | `str` | `'condensada_por'` |
| `CAMPO_CONDENSADA_POR_PAPEL` | `str` | `'condensada_por_papel'` |

### `Condensacao`

*DTO imutável* — A prosa que condensa uma sessão, venha da Sessao ou de uma Note legada.

**Campos:** `id: str`, `corpo: str`, `anotacao: str`, `de_agente: bool`

### Funções do módulo

- `esta_encerrada(no: NoGrafo) -> bool` — Uma Sessão encerrada foi fechada pelo humano, pelo harness ou pela interface.
- `localizar_condensacao(id_sessao: str, view: GrafoView) -> Condensacao | None` — A condensação da sessão: a da Sessao, se ela a tem, senão a Note legada mais recente.
- `montar_secao_de_fechamento(sessao: NoGrafo, view: GrafoView) -> SecaoContexto` — Abre a vista da sessão encerrada com o que ela deixou em vigor.

## `context/fechamento_do_goal.py`

O fechamento do Goal: a vista do Goal que o laço integrou abre pelo que ele deixou.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `TITULO_DO_FECHAMENTO_DO_GOAL` | `str` | `'Fechamento do Goal (encerrado: leia isto antes de descer)'` |
| `ORDEM_DE_EXIBICAO_DO_FECHAMENTO_DO_GOAL` | `int` | `0` |
| `SEM_PROMOCAO` | `str` | `'espera promocao'` |

### Funções do módulo

- `goal_fechado(no: NoGrafo) -> bool` — O Goal que o laço concluiu e integrou: `status: concluido` com o commit em `integrado_em`.
- `verificacao_final(goal: NoGrafo, view: GrafoView) -> VerificacaoRegistrada | None` — A última verificação final do Goal; sem nenhuma final, a última que houver.
- `linha_do_fechamento(goal: NoGrafo, view: GrafoView) -> str` — O fechamento numa linha, para a vista do Projeto: data, commit, verificação final e aprendizados.
- `montar_secao_de_fechamento_do_goal(goal: NoGrafo, view: GrafoView) -> SecaoContexto` — Abre a vista do Goal fechado com o que ele deixou em vigor, aberto e aprendido.

## `context/legado.py`

Os tipos legados na vista: contados numa linha, nunca listados um a um.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `MARCA_DE_LEGADO` | `str` | `'[legado]'` |
| `TITULO_DO_LEGADO` | `str` | `'Legado no log (fora desta vista)'` |
| `ORDEM_DE_EXIBICAO_DO_LEGADO` | `int` | `11` |
| `ORDEM_DOS_TIPOS_LEGADOS` | `tuple[TipoNo, ...]` | `(TipoNo.SETOR, TipoNo.RUN, TipoNo.NOTE, TipoNo.CONSTRAINT, TipoNo.GOVER…` |

### Funções do módulo

- `e_legado(no: NoGrafo) -> bool` — O tipo do nó saiu da escrita na ontologia 2.0.0 e segue só lido.
- `contar_legado(nos: Sequence[NoGrafo]) -> Mapping[TipoNo, int]` — Quantos nós de cada tipo legado há no conjunto; o tipo que não aparece fica fora.
- `descrever_legado(contagem: Mapping[TipoNo, int]) -> str` — A linha da contagem: `45 Setor, 2271 Run`.
- `montar_secao_do_legado(descendentes: Sequence[NoGrafo]) -> SecaoContexto` — Uma linha com os legados que pendem do alvo; vazia quando nenhum pende.

## `context/lista_por_promover.py`

A lista do que espera promoção, por Projeto: a leitura do comando `aprendizados-por-promover`.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `SEM_PENDENCIA` | `str` | `'Nenhum aprendizado espera promocao.'` |
| `COMO_PROMOVER` | `tuple[str, ...]` | `("Como promover: na tela de Memoria ('graphow web'), ao Projeto ou ao g…` |

### `AprendizadoPorPromover`

*DTO imutável* — Um aprendizado que espera promoção, com o que a lista diz dele.

**Campos:** `id: str`, `afirmacao: str`, `origens: tuple[str, ...]`, `registrado_por: str`, `registrado_em: str`

### `PendenciaDoProjeto`

*DTO imutável* — Os aprendizados de um Projeto que esperam promoção, os mais novos primeiro.

**Campos:** `id: str`, `rotulo: str`, `itens: tuple[AprendizadoPorPromover, ...]`

### Funções do módulo

- `listar_por_promover(view: GrafoView, id_projeto: str) -> tuple[PendenciaDoProjeto, ...]` — Um grupo por Projeto com pendência, ou só o do Projeto dado; sem Projeto dado, todos.
- `texto_da_lista(grupos: tuple[PendenciaDoProjeto, ...]) -> tuple[str, ...]` — As linhas da lista e, no fim, como promover e como descartar.

## `context/materializer.py`

Motor de materialização de vistas de contexto com orçamento de tokens.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `ORCAMENTO_TOKENS_PADRAO` | `int` | `1500` |
| `TITULO_SECAO_VIZINHOS` | `str` | `'Vizinhos a 1 Salto'` |
| `TITULOS_EXPANSIVEIS` | `tuple[str, ...]` | `(TITULO_SECAO_VIZINHOS, TITULO_DOS_GOALS, TITULO_DAS_SESSOES, TITULO_DA…` |

### `MaterializadorContexto`

*serviço* — Responsável por sintetizar subgrafos em formato ótimo de tokens para agentes.

- `indice_semantico() -> IndiceSemantico` `[property]` — O índice em uso, para o relatório de avaliação declarar com o que mediu.
- `materializar(requisicao: RequisicaoVista, view: GrafoView) -> VistaMaterializada` — Gera a vista mais completa que couber no orçamento de tokens do pedido.
- `expandir_no(id_no: str, view: GrafoView) -> dict[str, Any]` — Expansão detalhada sob demanda de um nó específico.

### `RequisicaoVista`

*DTO imutável* — DTO imutável para solicitação de materialização de contexto.

**Campos:** `id_alvo: str`, `papel: PapelAutor`, `orcamento_tokens: int`, `escopo_ativo: bool`, `raio_do_escopo: int`

### `VistaMaterializada`

*DTO imutável* — Recorte de contexto imutável materializado com orçamento estrito de tokens.

**Campos:** `id_alvo: str`, `papel: PapelAutor`, `conteudo_formatado: str`, `tokens_estimados: int`, `orcamento_tokens: int`, `nos_incluidos: tuple[str, ...]`, `vizinhos_expansiveis: tuple[str, ...]`

## `context/memoria.py`

O Aprendizado como o grafo o lê: alcance, origem, substituição e a linha que a vista carrega.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `CAMPO_ALCANCE` | `str` | `'alcance'` |
| `ALCANCE_GLOBAL` | `str` | `'global'` |
| `CAMPO_COMO_APLICAR` | `str` | `'como_aplicar'` |
| `CAMPO_VALIDO_ATE` | `str` | `'valido_ate'` |
| `MARCA_DE_SUBSTITUIDO` | `str` | `'SUBSTITUIDO'` |
| `MARCA_DE_CONTRADITO` | `str` | `'CONTRADITO'` |
| `MARCA_DE_SUBSTITUTO_PENDENTE` | `str` | `'SUBSTITUTO PENDENTE'` |

### Funções do módulo

- `aprendizados_promovidos(view: GrafoView, instante: str) -> tuple[NoGrafo, ...]` — Aprendizados com alcance declarado e ainda válidos, em ordem estável.
- `aprendizados_vigentes(view: GrafoView, instante: str) -> tuple[NoGrafo, ...]` — Os promovidos que nenhum promovido substituiu: o que a vista carrega.
- `expirou(no: NoGrafo, instante: str) -> bool` — `valido_ate` passa a ser lido: um aprendizado vencido não volta à vista.
- `alcances_de(no: NoGrafo, view: GrafoView) -> tuple[str, ...]` — Onde o aprendizado vale: a marca global e os destinos de `vale_para`.
- `ja_vale_para(id_aprendizado: str, id_alvo: str, view: GrafoView) -> bool` — Diz se o aprendizado já tem `vale_para` chegando no alvo.
- `origens_de(no: NoGrafo, view: GrafoView) -> tuple[str, ...]` — De onde o aprendizado saiu: os destinos das arestas `deriva_de`.
- `identificar_substituto(id_aprendizado: str, view: GrafoView) -> str | None` — O primeiro Aprendizado que substituiu o informado, promovido ou não, se houver.
- `substitutos_de(id_aprendizado: str, view: GrafoView) -> tuple[str, ...]` — Os Aprendizados de onde parte `substitui` chegando neste, em ordem estável; o que a conferência retirou não conta.
- `substituidos_por(id_aprendizado: str, view: GrafoView) -> tuple[str, ...]` — Os Aprendizados que este substitui: a linha do consolidado diz quem ele absorveu.
- `substituto_promovido(id_aprendizado: str, view: GrafoView) -> str | None` — O substituto que já tem alcance, se houver: só ele tira o antigo da vista.
- `identificar_contradicoes(id_aprendizado: str, view: GrafoView) -> tuple[str, ...]` — Evidences que contradizem o aprendizado: sinal de que ele precisa de revisão.
- `formatar_aprendizado(no: NoGrafo, view: GrafoView) -> str` — Uma linha: afirmação, proveniência, como aplicar, alcance, quem substitui, origem e marcas.
- `formatar_aprendizado_curto(no: NoGrafo, view: GrafoView) -> str` — Só a afirmação, a proveniência, quem substitui e as marcas: `expandir_no` traz o resto.

## `context/orientacao.py`

As decisões que valem para um trabalho: as que o orientam e as que orientam quem o contém.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `ARESTAS_DE_HERANCA` | `frozenset[TipoAresta]` | `frozenset({TipoAresta.DECOMPOE})` |

### Funções do módulo

- `montar_secao_das_decisoes_que_governam(alvo: NoGrafo, view: GrafoView) -> SecaoContexto` — As decisões que governam o alvo.
- `coletar_decisoes_que_orientam(alvo: NoGrafo, view: GrafoView) -> tuple[NoGrafo, ...]` — As Decision ligadas por `orienta` ao trabalho do alvo ou a um ancestral dele, sem repetição.

## `context/panorama.py`

Seção de panorama: os filhos de um contêiner resumidos, em vez de listados.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `TITULO_PANORAMA` | `str` | `'Panorama dos Filhos (use ler_vista no que tiver trabalho aberto)'` |
| `ORDEM_DE_EXIBICAO_DO_PANORAMA` | `int` | `8` |
| `LIMITE_DE_FILHOS_NOMEADOS_POR_TIPO` | `int` | `5` |

### `FilhoResumido`

*serviço* — Par de nó e resumo, na ordem em que o panorama deve exibi-los.

- `tem_trabalho_aberto() -> bool` `[property]` — Trabalho aberto na subárvore ou, sendo folha, no próprio nó.
- `formatar() -> str` — Uma linha: identidade do filho e o agregado da subárvore dele.

### Funções do módulo

- `ordenar_por_urgencia(filhos: Sequence[FilhoResumido]) -> tuple[FilhoResumido, ...]` — Quem tem trabalho aberto vem primeiro; o resto segue por identificador.
- `montar_secao_de_panorama(filhos: Sequence[FilhoResumido]) -> SecaoContexto` — Monta o panorama agrupado por tipo, pronto para encolher sob orçamento.

## `context/pendencias_de_memoria.py`

O pedido de memória como projeção: o que falta condensar e o que falta consolidar.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `LIMITE_DE_VIGENTES_POR_ALCANCE` | `int` | `12` |
| `TIPOS_QUE_PEDEM_CONDENSACAO` | `frozenset[TipoNo]` | `frozenset({TipoNo.GOAL, TipoNo.TASK, TipoNo.DECISION, TipoNo.QUESTION, …` |

### `AlcanceLotado`

*DTO imutável* — Um alcance acima do limite: o id do Projeto ou a marca global, e os vigentes que ele tem.

**Campos:** `id: str`, `rotulo: str`, `vigentes: tuple[str, ...]`

### Funções do módulo

- `sessoes_por_condensar(id_projeto: str, view: GrafoView) -> tuple[NoGrafo, ...]` — As sessões do Projeto por condensar, as mais recentes primeiro.
- `esta_por_condensar(sessao: NoGrafo, view: GrafoView) -> bool` — Sessao `concluida`, com trabalho registrado e sem a Note de condensação.
- `aprendizados_por_promover(id_projeto: str, view: GrafoView) -> tuple[NoGrafo, ...]` — Os aprendizados nascidos nas sessões do Projeto que ainda esperam promoção, os mais novos primeiro.
- `alcances_por_consolidar(id_projeto: str, view: GrafoView) -> tuple[AlcanceLotado, ...]` — O Projeto e o global, nesta ordem, que passaram do limite e não têm consolidado esperando promoção.
- `alcances_lotados_do_ramo(view: GrafoView) -> tuple[AlcanceLotado, ...]` — Todo Projeto e o global que passaram do limite, numa passada só pelos vigentes.
- `vigentes_no_alcance(alcance: str, view: GrafoView) -> tuple[str, ...]` — Ids dos aprendizados vigentes que valem para o alcance, na ordem do log.
- `tem_substituto_aguardando_promocao(vigentes: tuple[str, ...], view: GrafoView) -> bool` — Algum vigente já tem um consolidado escrito que ninguém promoveu ainda.
- `produzidos_pela_sessao(id_sessao: str, view: GrafoView) -> tuple[NoGrafo, ...]` — Nós que a sessão produziu, na ordem estável dos identificadores.
- `tem_trabalho_a_condensar(id_sessao: str, view: GrafoView) -> bool` — Há conhecimento na sessão além da telemetria e das Tasks antigas de condensar e consolidar.
- `eh_tarefa_aberta_pelo_grafo(no: NoGrafo) -> bool` — A Task antiga que o motor reativo abria para condensar ou consolidar: legado no log, não trabalho.

## `context/politicas.py`

A política da vista: a do humano, a única que lê o grafo.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `ARESTAS_DE_ASCENDENCIA` | `frozenset[TipoAresta]` | `frozenset({TipoAresta.DECOMPOE, TipoAresta.PRODUZ, TipoAresta.CONTEM})` |
| `ARESTAS_DO_TRABALHO` | `frozenset[TipoAresta]` | `frozenset({TipoAresta.DERIVA_DE, TipoAresta.SUBSTITUI, TipoAresta.JUSTI…` |
| `TIPOS_COM_VISTA_PROPRIA` | `frozenset[TipoNo]` | `frozenset({TipoNo.PROJETO, TipoNo.GOAL})` |

### `AmbienteDoRecorte`

*DTO imutável* — O que toda seção precisa para se montar, agrupado para caber na assinatura.

**Campos:** `view: GrafoView`, `explorador: ExploradorSubgrafo`, `escopo: EscopoAtivo | None`, `indice_semantico: IndiceSemantico`, `conferencia: LeituraPorGoal | None`, `descendentes: tuple[NoGrafo, ...]`

- `conferir(no: NoGrafo) -> ConferenciaDaEvidencia | None` — A Evidence conferida na ponta pela leitura deste recorte; sem leitura, nenhuma marca.
- `esta_no_escopo(id_no: str) -> bool` — Sem escopo declarado nada é filtrado; com escopo, vale o recorte ativo.

### `PoliticaDoHumano`

*serviço* — Restrições, bloqueios, memória e vizinhança de todo alvo, mais as seções do tipo dele.

- `extrair_recorte(id_alvo: str, view: GrafoView, escopo: EscopoAtivo | None) -> RecorteContexto` — Monta o recorte combinando as seções universais com as do tipo do alvo.

## `context/protocolo.py`

O protocolo da memória dito ao agente: o mesmo texto no hook de início e no aperto de mão do MCP.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `TITULO_DO_PROTOCOLO` | `str` | `'Protocolo de memoria do graphow'` |
| `NOME_DO_SERVIDOR_MCP` | `str` | `'graphow'` |
| `PASSOS_DO_PROTOCOLO` | `tuple[str, ...]` | `("Comece por `ler_vista` na sua Sessao ou no Projeto e leia 'Aprendizad…` |

### Funções do módulo

- `montar_protocolo() -> tuple[str, ...]` — As linhas do protocolo, numeradas: as mesmas no hook de início e no aperto de mão do MCP.

## `context/renderizacao.py`

Renderização em Markdown de um recorte de contexto sob orçamento de tokens.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `AVISO_DE_TRUNCAGEM` | `str` | `'[AVISO: vista cortada pelo limite de tokens]'` |

### `CandidatoRenderizado`

*DTO imutável* — Texto já montado e medido, aguardando aprovação pelo orçamento.

**Campos:** `conteudo: str`, `tokens_estimados: int`, `secoes: tuple[SecaoContexto, ...]`

### `RenderizadorContexto`

*serviço* — Converte um recorte em Markdown, descendo a escada de corte até caber.

- `renderizar(recorte: RecorteContexto, orcamento_tokens: int) -> TextoRenderizado` — Monta o texto mais completo que couber no orçamento informado.

### `TextoRenderizado`

*DTO imutável* — Resultado imutável da renderização, já enquadrado no orçamento.

**Campos:** `conteudo: str`, `tokens_estimados: int`, `secoes_incluidas: tuple[str, ...]`, `ids_incluidos: tuple[str, ...]`, `ids_por_secao: Mapping[str, tuple[str, ...]]`

## `context/restricoes_de_escopo.py`

A restrição como a vista a mostra: com o id, o `tipo` e os critérios de aceite à frente.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `_POSICAO_POR_TIPO` | `dict[str, int]` | `{CONSTRAINT_CRITERIO_ACEITE: 0, CONSTRAINT_FRONTEIRA: 1}` |
| `_POSICAO_DAS_DEMAIS` | `int` | `2` |

### Funções do módulo

- `tipo_da_restricao(no: NoGrafo) -> str` — O `tipo` declarado na Constraint, sem espaços; vazio quando ela não declara.
- `decisoes_que_restringem(id_no: str, explorador: ExploradorSubgrafo) -> tuple[NoGrafo, ...]` — As Decisions `tipo: restricao` vigentes que valem para o nó: as que o orientam e as que ele contém.
- `ordenar_restricoes(restricoes: Sequence[NoGrafo]) -> tuple[NoGrafo, ...]` — Critérios de aceite, depois a fronteira, depois as demais; a ordem de descoberta se mantém dentro de cada faixa.
- `formatar_restricao(no: NoGrafo) -> str` — A restrição com id, `tipo` e as propriedades que sobram, em uma linha.
- `formatar_restricao_curta(no: NoGrafo) -> str` — A forma resumida, que ainda carrega o id e o `tipo` para a citação.

## `context/secoes.py`

Seções que compõem uma vista de contexto e sua ordem de descarte.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `PROPRIEDADES_APENAS_VISUAIS` | `frozenset[str]` | `frozenset({'pos_x', 'pos_y', 'x', 'y'})` |
| `MARCA_DE_CONTEUDO_NAO_CONFIAVEL` | `str` | `'[nao confiavel: conteudo trazido por agente]'` |
| `TIPOS_DE_CONTEUDO_EXTERNO` | `frozenset[TipoNo]` | `frozenset({TipoNo.EVIDENCE, TipoNo.ARTIFACT, TipoNo.APRENDIZADO})` |

### `GrupoDeLinhas`

*DTO imutável* — Subconjunto homogêneo de uma seção, cortável de forma independente.

**Campos:** `rotulo: str`, `linhas: tuple[str, ...]`, `ids: tuple[str, ...]`, `linhas_curtas: tuple[str, ...]`

- `primeiras(limite: int) -> tuple[tuple[str, ...], tuple[str, ...]]` — Devolve as linhas mantidas e os identificadores correspondentes.
- `resumido() -> 'GrupoDeLinhas'` — O grupo com a forma curta no lugar de cada linha, quando a declara; senão ele mesmo.
- `linha_de_excedente(limite: int) -> tuple[str, ...]` — Anuncia quantos itens do grupo ficaram de fora, se algum ficou.

### `PrioridadeRetencao` (IntEnum)

*serviço* — Quanto menor o valor, mais tarde a seção é descartada sob pressão de orçamento.

### `RecorteContexto`

*DTO imutável* — Resultado imutável de uma política: o alvo e as seções que o cercam.

**Campos:** `alvo: NoGrafo`, `secoes: tuple[SecaoContexto, ...]`

- `secoes_por_exibicao() -> tuple[SecaoContexto, ...]` — Seções não vazias na ordem em que devem aparecer no texto.
- `ids_incluidos() -> tuple[str, ...]` — Identificadores citados no recorte, sem repetição e com o alvo à frente.

### `SecaoContexto`

*DTO imutável* — Bloco nomeado da vista materializada, com suas duas ordens.

**Campos:** `titulo: str`, `linhas: tuple[str, ...]`, `ordem_exibicao: int`, `prioridade_retencao: PrioridadeRetencao`, `ids_incluidos: tuple[str, ...]`, `grupos: tuple[GrupoDeLinhas, ...]`, `titulo_resumido: str`

- `esta_vazia() -> bool` `[property]` — Uma seção sem linhas não deve ser renderizada.
- `pode_encolher() -> bool` `[property]` — Só encolhe por dentro a seção que declara grupos cortáveis.
- `reduzida(limite_por_grupo: int) -> 'SecaoContexto'` — Nova seção com no máximo N itens por grupo e o resto anunciado.
- `resumida() -> 'SecaoContexto'` — Nova seção com a forma curta de cada grupo que a declara; sem forma curta, ela mesma.
- `renderizar() -> tuple[str, ...]` — Emite o cabeçalho uma única vez, seguido das linhas do bloco.

### Funções do módulo

- `filtrar_propriedades_de_dominio(propriedades: Mapping[str, Any]) -> dict[str, Any]` — Descarta as propriedades que só interessam ao layout do canvas.
- `formatar_propriedades(propriedades: Mapping[str, Any]) -> str` — Serializa as propriedades de domínio em JSON determinístico.
- `em_uma_linha(texto: object) -> str` — O texto sem quebra de linha, com todo espaço em branco reduzido a um espaço.
- `marcar_nao_confiavel(no: NoGrafo) -> str` — O aviso de conteúdo não confiável, para vir antes do texto que o agente escreveu.
- `anotar_proveniencia(no: NoGrafo) -> str` — Sufixo com autor e papel.
- `anotar_ordem(no: NoGrafo) -> str` — Posição do nó na ordem total do log, quando ela é conhecida.
- `formatar_no_em_linha(no: NoGrafo) -> str` — Descreve um nó em uma linha compacta de lista, com a ordem e a autoria.
- `montar_secao_de_nos(titulo: str, nos: Sequence[NoGrafo], ordens: tuple[int, PrioridadeRetencao]) -> SecaoContexto` — Constrói uma seção de lista simples a partir de um conjunto de nós.

## `context/substituicao.py`

Marcação de proveniência e de decisões substituídas nas linhas da vista.

### Funções do módulo

- `identificar_substituta(id_decisao: str, view: GrafoView) -> str | None` — Devolve a Decision vigente que substituiu a informada, se houver alguma.
- `formatar_decisao(no: NoGrafo, view: GrafoView) -> str` — Descreve a decisão marcando explicitamente quando ela já não vale.
- `montar_secao_de_decisoes(decisoes: Sequence[NoGrafo], view: GrafoView, ordens: tuple[int, PrioridadeRetencao]) -> SecaoContexto` — Seção de decisões com as vigentes à frente e as substituídas sinalizadas.

## `context/token_counter.py`

Fachada de contagem de tokens sobre o estimador calibrado corrente.

### `ContadorTokens`

*serviço* — Contador determinístico de tokens delegado ao estimador configurado.

**Campos:** `ESTIMADOR: EstimadorTokens`

- `estimar_texto(texto: str) -> int` — Estima o número de tokens de uma string.
- `estimar_objeto(obj: Any) -> int` — Serializa o objeto em JSON determinístico e calcula a contagem estimada.
- `cabe_no_orcamento(texto: str, orcamento: int) -> bool` — Verifica se o texto cabe dentro do limite de tokens especificado.
- `calibracao_em_uso() -> str` — Nome da calibração corrente, para constar de recibos e medições.

## `context/tokenizacao.py`

Estimadores de tokens atrás de uma interface, calibrados por classe de caractere.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `PRIMEIRO_PONTO_ASTRAL` | `int` | `65536` |
| `ULTIMO_PONTO_ASCII` | `int` | `127` |
| `ULTIMO_PONTO_LATINO_ESTENDIDO` | `int` | `591` |
| `CUSTO_POR_CLASSE` | `dict[ClasseDeCaractere, float]` | `{ClasseDeCaractere.ASCII: 0.25, ClasseDeCaractere.LATINO_ACENTUADO: 0.5…` |
| `ESTIMADOR_PADRAO` | `EstimadorTokens` | `EstimadorPorClasseDeCaractere()` |

### `ClasseDeCaractere` (str, Enum)

*serviço* — Faixas de custo distinto nos tokenizadores BPE de vocabulário grande.

### `EstimadorPorClasseDeCaractere` (EstimadorTokens)

*DTO imutável* — Estimador padrão: soma o custo de cada caractere segundo a sua faixa.

**Campos:** `nome: str`

- `estimar_texto(texto: str) -> int` — Arredonda para cima a soma dos custos, nunca reportando menos que um.
- `descrever() -> str` — Nome da calibração corrente.

### `EstimadorPorNormalizacao` (EstimadorTokens)

*DTO imutável* — Variante que decompõe acentos antes de medir, para textos já normalizados.

**Campos:** `nome: str`

- `estimar_texto(texto: str) -> int` — Mede o texto após decomposição canônica.
- `descrever() -> str` — Nome da calibração corrente.

### `EstimadorTokens` (ABC)

*contrato* — Contrato de estimativa de tokens usado por todo o materializador.

- `estimar_texto(texto: str) -> int` `[abstract]` — Devolve o número estimado de tokens do texto informado.
- `descrever() -> str` `[abstract]` — Identifica a calibração em uso, para registro em métricas e recibos.

### Funções do módulo

- `classificar(caractere: str) -> ClasseDeCaractere` — Consulta pura que enquadra o caractere na faixa de custo correspondente.

## `context/vista_do_goal.py`

A vista de um Goal: o que o aceite pede, o que se decidiu e em que pé está o trabalho.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `TITULO_DOS_CRITERIOS` | `str` | `'Criterios de Aceite do Goal'` |
| `TITULO_DAS_DECISOES` | `str` | `'Decisoes do Goal'` |
| `TITULO_DAS_FATIAS` | `str` | `'Fatias do Goal (status e commit)'` |
| `TITULO_DA_VERIFICACAO` | `str` | `'Ultima Verificacao do Goal'` |
| `TITULO_DOS_ACHADOS` | `str` | `'Achados Abertos do Goal'` |
| `TITULO_DAS_DUVIDAS` | `str` | `'Duvidas Abertas do Goal'` |
| `TITULO_DAS_EVIDENCIAS` | `str` | `'Evidencias do Goal'` |
| `TAMANHO_DO_COMMIT_NA_VISTA` | `int` | `10` |
| `SEM_ITENS` | `str` | `'- nenhum'` |

### `TrabalhoDoGoal`

*DTO imutável* — O Goal, o que pende dele pela contenção e como conferir a Evidence: a base de todos os blocos.

**Campos:** `goal: NoGrafo`, `view: GrafoView`, `descendentes: Sequence[NoGrafo]`, `conferir: Conferir`

- `fatias() -> tuple[NoGrafo, ...]` `[property]` — As Tasks do Goal, as subtarefas inclusive.
- `do_tipo(tipo: TipoNo) -> tuple[NoGrafo, ...]` — Os descendentes do tipo, na ordem do log.

### Funções do módulo

- `montar_secoes_do_goal(trabalho: TrabalhoDoGoal) -> tuple[SecaoContexto, ...]` — Os seis blocos do Goal, e a Evidence dele com a conferência na ponta.
- `e_criterio_do_goal_de_antes(no: NoGrafo) -> bool` — A Constraint `criterio_aceite` dos Goals antigos: hoje é o nó Criterio.
- `linha_da_verificacao(verificacao: VerificacaoRegistrada) -> str` — `- [id] tipo (veredito) no commit abcdef: 3 achados, 1 bloqueantes abertos`.

## `context/vista_do_projeto.py`

A vista de um Projeto: os Goals com o estado e as sessões que guardaram memória.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `TITULO_DOS_GOALS` | `str` | `'Goals do Projeto (use ler_vista no Goal para criterios, fatias e verif…` |
| `TITULO_DAS_SESSOES` | `str` | `'Sessoes com Memoria (da mais recente; use ler_vista para o fechamento)'` |
| `QUEBRA_RECUADA` | `str` | `'\n '` |
| `TIPOS_DA_MEMORIA` | `tuple[TipoNo, ...]` | `(TipoNo.APRENDIZADO, TipoNo.DECISION, TipoNo.EVIDENCE)` |
| `ROTULO_NO_PLURAL` | `dict[TipoNo, str]` | `{TipoNo.APRENDIZADO: 'aprendizados', TipoNo.DECISION: 'decisoes', TipoN…` |

### Funções do módulo

- `montar_secoes_do_projeto(view: GrafoView, descendentes: Sequence[NoGrafo]) -> tuple[SecaoContexto, ...]` — Os Goals e as sessões com memória que pendem do Projeto.

## `context/vizinhanca.py`

Montagem da seção de vizinhos: ordem por relevância e corte por tipo.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `TITULO_VIZINHOS` | `str` | `'Vizinhos a 1 Salto (use expandir_no para aprofundar)'` |
| `ORDEM_DE_EXIBICAO_DOS_VIZINHOS` | `int` | `9` |
| `RELEVANCIA_POR_STATUS` | `Mapping[str, int]` | `{StatusTask.BLOQUEADO.value: 0, StatusQuestion.ABERTA.value: 0, StatusT…` |
| `RELEVANCIA_DE_NO_SEM_STATUS` | `int` | `4` |

### Funções do módulo

- `ordenar_por_relevancia(nos: Sequence[NoGrafo]) -> tuple[NoGrafo, ...]` — Ordena vizinhos por urgência do status e, em empate, por identificador.
- `formatar_vizinho(no: NoGrafo) -> str` — Descreve o vizinho em uma linha, com o status quando ele existir.
- `montar_secao_de_vizinhos(nos: Sequence[NoGrafo]) -> SecaoContexto` — Monta a seção agrupada por tipo, pronta para encolher sob orçamento.

