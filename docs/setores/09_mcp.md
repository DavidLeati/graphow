# Setor 09 — Superfície MCP

> Documento gerado a partir do código por `graphow docs-gerar`.
> Não edite à mão: a próxima geração sobrescreve. Para mudar o texto de missão
> da ala, edite `DEFINICOES_DE_SETOR` em `src/graphow/documentacao/setores.py`.

**Pacote:** `graphow.mcp`

Ferramentas expostas via Model Context Protocol à sessão do humano (graphow mcp --papel humano, o único papel que abre servidor), com o papel fixado na abertura e recusado nos argumentos. Os agentes do graphow orquestrar rodam sem MCP do graphow. As identidades de agente (planejador, executor, revisor, árbitro) seguem só em processo até a fase 4; configurar_governanca e configurar_autonomia_projeto são sempre do humano.

## Inventário

30 módulos · 3572 linhas · 29 classes

| Módulo | Linhas | Papel |
| :--- | ---: | :--- |
| [`mcp/condensacao_da_sessao.py`](#mcpcondensacaodasessao) | 77 | O lote de `condensar_sessao`: o corpo e as origens gravados na própria Sessao. |
| [`mcp/construcao_operacoes.py`](#mcpconstrucaooperacoes) | 71 | Construtores de operações JSON Patch reutilizados pelas ferramentas MCP. |
| [`mcp/construtores_de_schema.py`](#mcpconstrutoresdeschema) | 46 | Construtores do schema das ferramentas MCP de schema completo: tipo e descrição em cada propriedade. |
| [`mcp/decisao_da_sessao.py`](#mcpdecisaodasessao) | 38 | A Decision que a sessão grava sem Goal: produzida pela Sessao, como a Evidence. |
| [`mcp/definicoes_da_memoria.py`](#mcpdefinicoesdamemoria) | 81 | As ferramentas de memória com o schema completo: registrar a evidência e o aprendizado, e condensar a sessão. |
| [`mcp/definicoes_do_gerente_e_do_humano.py`](#mcpdefinicoesdogerenteedohumano) | 118 | As oito ferramentas do gerente e do humano, com o schema completo: tipo e descrição em cada propriedade. |
| [`mcp/descricao_da_questao.py`](#mcpdescricaodaquestao) | 51 | A dúvida (Question) como a ferramenta MCP a devolve. |
| [`mcp/espera.py`](#mcpespera) | 85 | Relógio e política de espera do long-poll MCP, isolados para permitir teste. |
| [`mcp/evidencia_da_sessao.py`](#mcpevidenciadasessao) | 72 | A Evidence que a sessão grava: o ponteiro inteiro, conferido antes de o lote chegar ao kernel. |
| [`mcp/ferramentas_do_gerente.py`](#mcpferramentasdogerente) | 190 | Ferramentas MCP do gerente: definir o Goal, registrar uma decisão (do Goal ou da sessão), ler as dúvidas e aprovar o plano. |
| [`mcp/ferramentas_escalacao.py`](#mcpferramentasescalacao) | 107 | Ferramentas MCP do caminho de volta: da resposta humana até o agente. |
| [`mcp/ferramentas_exclusao.py`](#mcpferramentasexclusao) | 97 | Ferramentas MCP de exclusão, restritas a sessões humanas pela política de identidade. |
| [`mcp/ferramentas_leitura.py`](#mcpferramentasleitura) | 128 | Ferramentas MCP de leitura e inspeção do grafo, sem efeitos colaterais. |
| [`mcp/ferramentas_memoria.py`](#mcpferramentasmemoria) | 253 | Ferramentas MCP da memória em camadas: encerrar a sessão, registrar e promover aprendizados. |
| [`mcp/ferramentas_navegacao.py`](#mcpferramentasnavegacao) | 162 | Ferramentas MCP da camada de navegação: Projeto, Setor e Sessão. |
| [`mcp/ferramentas_posse.py`](#mcpferramentasposse) | 183 | Ferramentas MCP de posse de tarefa: adquirir e devolver a escrita exclusiva. |
| [`mcp/ferramentas_trabalho.py`](#mcpferramentastrabalho) | 238 | Ferramentas MCP da camada de trabalho: tarefas, questões e patches livres. |
| [`mcp/goal_do_gerente.py`](#mcpgoaldogerente) | 161 | O que `definir_goal` e `registrar_decisao` gravam: o Goal do gerente e o que pende dele, num lote. |
| [`mcp/identidade_sessao.py`](#mcpidentidadesessao) | 239 | Identidade imutável de uma sessão MCP e política de autorização por ferramenta. |
| [`mcp/orquestracao_tarefa.py`](#mcporquestracaotarefa) | 132 | O que `criar_tarefa` grava para a orquestração: modelo, trilha, entrega, arquivos-alvo, correção e decisões. |
| [`mcp/promocao_da_memoria.py`](#mcppromocaodamemoria) | 150 | A regra de quem promove o aprendizado pela ferramenta: outra sessão, no Projeto autônomo. |
| [`mcp/questoes_do_goal.py`](#mcpquestoesdogoal) | 45 | As dúvidas de um Goal ou de um repositório, lidas do grafo. |
| [`mcp/server.py`](#mcpserver) | 162 | Servidor de Protocolo MCP (Model Context Protocol) para interação com agentes. |
| [`mcp/sessao_da_escrita.py`](#mcpsessaodaescrita) | 50 | A Sessao de uma escrita da memória: nasce no lote do primeiro registro, sob o Projeto do repositório. |
| [`mcp/stdio_protocolo.py`](#mcpstdioprotocolo) | 195 | Transporte e despacho do protocolo JSON-RPC 2.0 usado pelo servidor MCP stdio. |
| [`mcp/stdio_server.py`](#mcpstdioserver) | 97 | Servidor MCP sobre transporte stdio com protocolo JSON-RPC 2.0. |
| [`mcp/submissao.py`](#mcpsubmissao) | 64 | Submissão de patches originados em ferramentas MCP sob a identidade da sessão. |
| [`mcp/tool_definitions.py`](#mcptooldefinitions) | 245 | Definições formais de schemas para ferramentas MCP expostas a agentes LLM. |
| [`mcp/validacao_dos_argumentos.py`](#mcpvalidacaodosargumentos) | 23 | Os argumentos de uma chamada, conferidos contra o `inputSchema` da ferramenta antes do manipulador. |

## `mcp/condensacao_da_sessao.py`

O lote de `condensar_sessao`: o corpo e as origens gravados na própria Sessao.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `CAMPO_ID_DA_SESSAO` | `str` | `'id_sessao'` |
| `CAMPO_CORPO` | `str` | `'corpo'` |
| `CAMPO_ORIGENS` | `str` | `'origens'` |

### Funções do módulo

- `ids_declarados(argumentos: Mapping[str, Any], campo: str) -> tuple[str, ...]` — Os ids do campo, sem vazios e sem repetição, na ordem declarada.
- `operacoes_da_condensacao(view: GrafoView, argumentos: Mapping[str, Any], quem: IdentidadeSessaoMCP) -> tuple[ItemPatch, ...]` — As propriedades que fazem da Sessao a condensada; recusa com o campo a sessão e a origem que não servem.

## `mcp/construcao_operacoes.py`

Construtores de operações JSON Patch reutilizados pelas ferramentas MCP.

### `EspecificacaoAresta`

*DTO imutável* — Descrição imutável de uma aresta tipada a ser criada no grafo.

**Campos:** `id: str`, `origem_id: str`, `destino_id: str`, `tipo: TipoAresta`

### `EspecificacaoNo`

*DTO imutável* — Descrição imutável de um nó a ser criado no grafo.

**Campos:** `id: str`, `tipo: TipoNo`, `rotulo: str`, `propriedades: Mapping[str, Any]`

### Funções do módulo

- `gerar_identificador(prefixo: str) -> str` — Gera um identificador curto e legível para um novo elemento do grafo.
- `montar_operacao_criar_no(especificacao: EspecificacaoNo) -> ItemPatch` — Monta a operação RFC 6902 de criação de um nó tipado.
- `montar_operacao_criar_aresta(especificacao: EspecificacaoAresta) -> ItemPatch` — Monta a operação RFC 6902 de criação de uma aresta tipada.
- `montar_operacao_remover_no(id_no: str) -> ItemPatch` — Monta a operação RFC 6902 de remoção de um nó.
- `montar_operacao_remover_aresta(id_aresta: str) -> ItemPatch` — Monta a operação RFC 6902 de remoção de uma aresta.
- `montar_operacao_definir_propriedade(id_no: str, chave: str, valor: object) -> ItemPatch` — Monta a operação RFC 6902 que define uma propriedade de um nó existente.

## `mcp/construtores_de_schema.py`

Construtores do schema das ferramentas MCP de schema completo: tipo e descrição em cada propriedade.

### Funções do módulo

- `texto(descricao: str) -> dict[str, Any]` — Propriedade de texto livre.
- `texto_cheio(descricao: str) -> dict[str, Any]` — Texto que nao pode ser vazio nem so espacos (o validador confere o `minLength` sem as pontas).
- `inteiro(descricao: str) -> dict[str, Any]` — Propriedade inteira.
- `escolha(valores: tuple[str, ...], descricao: str) -> dict[str, Any]` — Propriedade de texto que so aceita um dos valores.
- `lista(item: Mapping[str, Any], descricao: str) -> dict[str, Any]` — Propriedade de lista, com o schema de cada item.
- `objeto(propriedades: Mapping[str, Any], obrigatorias: tuple[str, ...]) -> dict[str, Any]` — Objeto fechado: so as propriedades declaradas, e as obrigatorias presentes.
- `ferramenta(nome: str, descricao: str, propriedades: Mapping[str, Any]) -> Definicao` — A definicao MCP de uma ferramenta: nome, descricao e o `inputSchema` fechado.

## `mcp/decisao_da_sessao.py`

A Decision que a sessão grava sem Goal: produzida pela Sessao, como a Evidence.

### Funções do módulo

- `operacoes_de_decisao_da_sessao(view: GrafoView, id_sessao: str, decisao: Mapping[str, Any]) -> tuple[list[ItemPatch], str]` — A Decision produzida pela Sessao, com o motivo, e o id dela; `substitui` aponta a que ela troca.

## `mcp/definicoes_da_memoria.py`

As ferramentas de memória com o schema completo: registrar a evidência e o aprendizado, e condensar a sessão.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `ONDE_A_SESSAO_GRAVA` | `dict[str, dict[str, object]]` | `{'id_sessao': texto_cheio('ID da Sessao que grava. Se ainda nao existe,…` |
| `PONTEIRO` | `dict[str, dict[str, object]]` | `{'afirmacao': texto_cheio('O fato observado, numa frase: e o rotulo da …` |
| `EVIDENCIA_EMBUTIDA` | `dict[str, object]` | `objeto(PONTEIRO, ('afirmacao',))` |
| `DEFINICOES_DA_MEMORIA` | `list[Definicao]` | `[ferramenta('registrar_evidencia', 'Registra um fato observado como Evi…` |

## `mcp/definicoes_do_gerente_e_do_humano.py`

As oito ferramentas do gerente e do humano, com o schema completo: tipo e descrição em cada propriedade.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `STATUS_DA_QUESTAO` | `tuple[str, ...]` | `('aberta', 'respondida', 'descartada')` |
| `DEFINICOES_DO_GERENTE_E_DO_HUMANO` | `list[Definicao]` | `[_ferramenta('ler_vista', "Le o contexto de um no (Projeto, Goal, Task,…` |
| `NOMES_DAS_OITO` | `frozenset[str]` | `frozenset((definicao['name'] for definicao in DEFINICOES_DO_GERENTE_E_D…` |

## `mcp/descricao_da_questao.py`

A dúvida (Question) como a ferramenta MCP a devolve.

### `DescricaoQuestao`

*DTO imutável* — Instantâneo de uma dúvida aberta pelo agente e do que houve com ela.

**Campos:** `id: str`, `titulo: str`, `pergunta: str`, `status: str`, `resposta: str`, `respondida_por: str`

- `de_no(no: NoGrafo) -> 'DescricaoQuestao'` — Projeta o nó Question na forma que a ferramenta devolve.
- `em_dicionario() -> dict[str, str]` — Forma serializável para a resposta MCP.
- `foi_encerrada() -> bool` `[property]` — Uma dúvida deixa de bloquear quando sai do status 'aberta'.

## `mcp/espera.py`

Relógio e política de espera do long-poll MCP, isolados para permitir teste.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `TEMPO_DE_ESPERA_PADRAO_SEGUNDOS` | `float` | `30.0` |
| `INTERVALO_DE_SONDAGEM_SEGUNDOS` | `float` | `0.5` |
| `TEMPO_MAXIMO_DE_ESPERA_SEGUNDOS` | `float` | `300.0` |

### `PoliticaEspera`

*DTO imutável* — Prazos aceitos pelo long-poll, com teto para não prender o transporte.

**Campos:** `prazo_padrao_segundos: float`, `intervalo_segundos: float`, `prazo_maximo_segundos: float`

- `prazo_valido(solicitado: Any) -> float` — Normaliza o prazo pedido pelo agente dentro dos limites da política.

### `Relogio` (ABC)

*contrato* — Contrato mínimo de tempo usado pelas ferramentas que esperam.

- `agora() -> float` `[abstract]` — Instante monotônico corrente, em segundos.
- `aguardar(segundos: float) -> None` `[abstract]` — Suspende a execução pelo intervalo informado.

### `RelogioMonotonico` (Relogio)

*serviço* — Relógio real de produção, imune a ajustes do relógio de parede.

- `agora() -> float` — Lê o contador monotônico do sistema.
- `aguardar(segundos: float) -> None` — Dorme pelo intervalo informado.

### `RelogioSimulado` (Relogio)

*serviço* — Relógio determinístico: cada espera apenas avança o contador interno.

- `agora() -> float` — Instante corrente do relógio simulado.
- `aguardar(segundos: float) -> None` — Avança o relógio sem suspender o processo.
- `esperas_registradas() -> tuple[float, ...]` `[property]` — Intervalos pelos quais o código pediu para esperar.

## `mcp/evidencia_da_sessao.py`

A Evidence que a sessão grava: o ponteiro inteiro, conferido antes de o lote chegar ao kernel.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `CAMPO_AFIRMACAO` | `str` | `'afirmacao'` |
| `CAMPOS_DO_PONTEIRO` | `tuple[str, ...]` | `(CAMPO_ARQUIVO, CAMPO_LINHAS, CAMPO_TRECHO, CAMPO_COMMIT, CAMPO_SHA256,…` |
| `PRIMEIRO_CAMPO_CITADO` | `re.Pattern[str]` | `re.compile("'(\\w+)'")` |

### Funções do módulo

- `ponteiro_da_evidencia(item: Mapping[str, Any]) -> dict[str, Any]` — Os campos do ponteiro que o item traz com algum valor; texto em branco conta como ausente.
- `recusar_ponteiro_incompleto(item: Mapping[str, Any], papel: str, caminho: str) -> None` — Recusa o item cujo ponteiro está pela metade, nomeando o que falta; o `caminho` diz onde o item mora no pedido.
- `recusar_ponteiros_incompletos(itens: Sequence[Mapping[str, Any]], papel: str, campo: str) -> None` — A conferência de cada Evidence embutida no pedido, com o `campo[i].` no nome do que falta.
- `operacoes_da_evidencia(id_evidencia: str, item: Mapping[str, Any], id_sessao: str) -> list[ItemPatch]` — A Evidence com o ponteiro nas propriedades e o `produz` que a pendura na Sessao.
- `id_da_evidencia(view: GrafoView, id_sessao: str, usados: Sequence[str]) -> str` — `ev-<sessao>-<n>`: o primeiro número livre no grafo e no lote.

## `mcp/ferramentas_do_gerente.py`

Ferramentas MCP do gerente: definir o Goal, registrar uma decisão (do Goal ou da sessão), ler as dúvidas e aprovar o plano.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `CAMPOS_DO_CRITERIO_EDITAVEIS` | `tuple[str, ...]` | `(a.CAMPO_TEXTO, a.CAMPO_VERIFICACAO)` |

### `FerramentasDoGerente`

*serviço* — O que o gerente grava e lê do grafo: Goal, decisões, dúvidas e o portão do plano.

- `obter_manipuladores() -> Mapping[str, Callable[[Mapping[str, Any]], dict[str, Any]]]` — Mapeia os nomes das ferramentas do gerente aos seus executores.
- `definir_goal(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Cria ou atualiza o Goal e o que pende dele, num lote só.
- `registrar_decisao(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Grava uma Decision (ou restrição) num Goal que já existe, ou produzida pela Sessao; `substitui` aponta a que ela troca.
- `aprovar_plano(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Aprova o plano e os testes de aceite do Goal, pelo mesmo caminho do `graphow orquestrar --aprovar-plano`.
- `questoes(argumentos: Mapping[str, Any]) -> dict[str, Any]` — As dúvidas do Goal ou do repositório; com `aguardar_segundos`, espera uma aberta ou o prazo.

## `mcp/ferramentas_escalacao.py`

Ferramentas MCP do caminho de volta: da resposta humana até o agente.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `CAMPO_AUTOR_DA_QUESTAO` | `str` | `'aberta_por'` |

### `FerramentasEscalacao`

*serviço* — Consulta e espera pelas respostas às dúvidas abertas por esta sessão.

- `obter_manipuladores() -> Mapping[str, Callable[[Mapping[str, Any]], dict[str, Any]]]` — Mapeia os nomes das ferramentas de escalação aos seus executores.
- `minhas_questoes(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Lista as dúvidas abertas por este autor, com resposta quando houver.
- `aguardar_resposta(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Bloqueia até a dúvida ser encerrada pelo humano ou o prazo expirar.

## `mcp/ferramentas_exclusao.py`

Ferramentas MCP de exclusão, restritas a sessões humanas pela política de identidade.

### `FerramentasExclusao`

*serviço* — Remoção individual, em lote e em cascata de elementos do grafo.

- `obter_manipuladores() -> Mapping[str, Callable[[Mapping[str, Any]], dict[str, Any]]]` — Mapeia os nomes das ferramentas de exclusão aos seus executores.
- `excluir_em_lote(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Remove atomicamente uma coleção arbitrária de nós e arestas.
- `excluir_projeto(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Remove o projeto e, opcionalmente, todos os seus descendentes.

## `mcp/ferramentas_leitura.py`

Ferramentas MCP de leitura e inspeção do grafo, sem efeitos colaterais.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `ORCAMENTO_TOKENS_PADRAO` | `int` | `1500` |
| `ESCOPO_ATIVO` | `str` | `'ativo'` |

### `FerramentasLeitura`

*serviço* — Consultas do agente sobre o grafo, materializadas sob orçamento de tokens.

- `obter_manipuladores() -> Mapping[str, Callable[[Mapping[str, Any]], dict[str, Any]]]` — Mapeia os nomes das ferramentas de leitura aos seus executores.
- `proximas_tarefas(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Devolve as tarefas executáveis da sessão, em ordem estável de atendimento.
- `ler_vista(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Materializa o subgrafo focal pela política do papel da sessão.
- `expandir_no(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Devolve a ficha completa de um nó específico e suas arestas incidentes.
- `buscar(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Pesquisa textual ranqueada, cortada no limite e sempre com o total.

## `mcp/ferramentas_memoria.py`

Ferramentas MCP da memória em camadas: encerrar a sessão, registrar e promover aprendizados.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `CAMPO_RESUMO` | `str` | `'resumo'` |
| `CAMPO_ORIGENS` | `str` | `'origens'` |
| `CAMPO_EVIDENCIAS` | `str` | `'evidencias'` |
| `CAMPO_SUBSTITUI` | `str` | `'substitui'` |

### `FerramentasMemoria`

*serviço* — Operações que movem conhecimento entre as camadas de memória do grafo.

- `obter_manipuladores() -> Mapping[str, Callable[[Mapping[str, Any]], dict[str, Any]]]` — Mapeia os nomes das ferramentas de memória aos seus executores.
- `encerrar_sessao(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Fecha a Sessao e devolve o fechamento que a vista dela passa a abrir.
- `condensar_sessao(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Grava na Sessao o corpo e as origens da condensação; a vista dela passa a abrir por ele.
- `registrar_evidencia(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Grava a Evidence da sessão; a Sessao e o Projeto dela nascem no mesmo lote se ainda faltam.
- `registrar_aprendizado(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Cria o Aprendizado produzido pela sessão, derivado de cada origem e de cada Evidence do pedido.
- `promover_aprendizado(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Dá ao aprendizado alcance sobre o Projeto, se a regra de quem promove deixa; senão recusa com o campo.

## `mcp/ferramentas_navegacao.py`

Ferramentas MCP da camada de navegação: Projeto, Setor e Sessão.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `NIVEL_AUTONOMIA_PADRAO` | `str` | `'estrito'` |

### `FerramentasNavegacao`

*serviço* — Criação dos contêineres hierárquicos que organizam o grafo de trabalho.

- `obter_manipuladores() -> Mapping[str, Callable[[Mapping[str, Any]], dict[str, Any]]]` — Mapeia os nomes das ferramentas de navegação aos seus executores.
- `criar_projeto(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Cria o nó Projeto raiz definindo o nível de autonomia dos agentes.
- `criar_setor(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Cria o Setor e a aresta de contenção que o liga ao Projeto.
- `criar_sessao(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Cria a Sessão e a aresta de contenção que a liga ao Setor.
- `configurar_autonomia_projeto(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Ajusta o `nivel_autonomia` de um projeto (legado de `configurar_governanca`). Restrito a sessões humanas.
- `configurar_governanca(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Grava a política de governança do escopo e devolve a política efetiva e a origem de cada gesto.

### `PedidoContainerFilho`

*DTO imutável* — Parâmetros de criação de um contêiner subordinado a outro na hierarquia.

**Campos:** `id_filho: str`, `tipo_filho: TipoNo`, `id_pai: str`, `rotulo: str`

## `mcp/ferramentas_posse.py`

Ferramentas MCP de posse de tarefa: adquirir e devolver a escrita exclusiva.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `CAMPO_POSSE_RETOMADA_DE` | `str` | `'posse_retomada_de'` |
| `CAMPO_AUTOR` | `str` | `'autor'` |

### `FerramentasPosse`

*serviço* — Aquisição e devolução do direito exclusivo de escrever numa Task.

- `obter_manipuladores() -> Mapping[str, Callable[[Mapping[str, Any]], dict[str, Any]]]` — Mapeia os nomes das ferramentas de posse aos seus executores.
- `assumir_tarefa(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Adquire o lock da Task e a move para 'em_andamento' no mesmo gesto.
- `liberar_tarefa(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Devolve o lock da Task, deixando o status como está.

## `mcp/ferramentas_trabalho.py`

Ferramentas MCP da camada de trabalho: tarefas, questões e patches livres.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `LIMITE_DO_TITULO_DA_QUESTAO` | `int` | `80` |

### `FerramentasTrabalho`

*serviço* — Operações do agente sobre o grafo de intenção e execução.

- `obter_manipuladores() -> Mapping[str, Callable[[Mapping[str, Any]], dict[str, Any]]]` — Mapeia os nomes das ferramentas de trabalho aos seus executores.
- `criar_tarefa(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Cria uma Task com aresta 'produz', hierarquias opcionais e o que a orquestração declara.
- `abrir_questao(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Abre uma Question e a aresta 'bloqueia' que trava a tarefa até resposta humana.
- `responder_questao(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Registra a resposta e destrava a tarefa: do humano, ou do árbitro quando a política do projeto o autoriza.
- `concluir_tarefa(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Transiciona a Task para concluído, se nenhuma Question aberta a bloquear.
- `propor_patch(argumentos: Mapping[str, Any]) -> dict[str, Any]` — Submete um lote livre de operações RFC 6902 aos quatro portões.

### Funções do módulo

- `resumir_em_titulo(texto: str) -> str` — Reduz o corpo da pergunta ao título curto que o card exibe.
- `titulo_da_questao(argumentos: Mapping[str, Any]) -> str` — Título informado pelo agente, ou o começo do corpo quando ele omite.

## `mcp/goal_do_gerente.py`

O que `definir_goal` e `registrar_decisao` gravam: o Goal do gerente e o que pende dele, num lote.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `PREFIXO_DO_GOAL` | `str` | `'goal'` |
| `CODIGO_DE_CRITERIO` | `re.Pattern[str]` | `re.compile('C[1-9]\\d*')` |
| `CAMPO_ROTULO` | `str` | `'rotulo'` |
| `CAMPOS_DA_SPEC` | `tuple[str, ...]` | `('titulo', 'descricao', 'criterios', 'decisoes', a.CAMPO_FORA_DO_ESCOPO…` |

### `ArgumentoRecusado` (GraphowError)

*serviço* — O argumento tem o tipo certo, mas não dá para gravar: o contexto diz o campo.

### Funções do módulo

- `id_livre(view: GrafoView, prefixo: str, usados: Sequence[str]) -> str` — O primeiro `<prefixo>-<n>` que nenhum nó usa e que o lote ainda não tomou.
- `id_do_goal_novo(view: GrafoView, titulo: str) -> str` — `goal-<slug do titulo>`, ou o primeiro `-2`, `-3`... livre.
- `goal_existente(view: GrafoView, id_goal: str) -> NoGrafo` — O Goal; qualquer outro id volta recusado com o campo.
- `recusar_spec_fixada(goal: NoGrafo, campo: str, o_que: str) -> None` — O Goal que o orquestrador adotou tem a spec fixada: o que a mudaria é recusado, com o campo e o caminho.
- `recusar_campos_da_spec(goal: NoGrafo, argumentos: Mapping[str, Any]) -> None` — Qualquer campo do `definir_goal` que entra na spec é recusado no Goal adotado.
- `recusar_goal_repetido(view: GrafoView, id_projeto: str, titulo: str) -> None` — O Projeto já tem um Goal com este rótulo (sem diferença de caixa nem de espaços nas pontas): quem atualiza passa o `id_goal`.
- `propriedades_do_goal(argumentos: Mapping[str, Any]) -> dict[str, Any]` — As propriedades do Goal que a chamada traz: descrição, fora do escopo e em aberto; o omitido fica de fora.
- `codigos_dos_criterios(criterios: Sequence[Mapping[str, Any]]) -> list[str]` — O código de cada critério, em maiúscula; o que não é `C<n>` ou se repete é recusado com o campo.
- `operacoes_de_criterios(view: GrafoView, id_goal: str, criterios: Sequence[Mapping[str, Any]]) -> tuple[list[ItemPatch], list[str]]` — Os Criterio novos do Goal, com o `contem` e o `escopa`, e os ids deles.
- `operacoes_de_decisao(view: GrafoView, id_goal: str, decisao: Mapping[str, Any]) -> tuple[list[ItemPatch], str]` — A Decision do Goal (decisão ou restrição), com o motivo, e o id dela; `substitui` aponta a que ela troca.
- `criterios_do_goal(view: GrafoView, id_goal: str) -> dict[str, NoGrafo]` — Os Criterio que o Goal contém, pelo código.
- `operacoes_de_atualizacao(id_goal: str, argumentos: Mapping[str, Any]) -> list[ItemPatch]` — O título e as propriedades do Goal que a chamada traz, replace a replace.

## `mcp/identidade_sessao.py`

Identidade imutável de uma sessão MCP e política de autorização por ferramenta.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `PAPEIS_VALIDOS_EM_SESSAO` | `frozenset[PapelAutor]` | `frozenset({PapelAutor.HUMANO, PapelAutor.PLANEJADOR, PapelAutor.EXECUTO…` |
| `FERRAMENTAS_EXCLUSIVAS_DO_HUMANO` | `frozenset[str]` | `frozenset({'configurar_governanca', 'configurar_autonomia_projeto', 'de…` |
| `GESTO_POR_FERRAMENTA` | `Mapping[str, Gesto]` | `MappingProxyType({'responder_questao': Gesto.RESPONDER_QUESTAO, 'promov…` |
| `RAMO_PADRAO_DA_POLITICA` | `str` | `'main'` |
| `CAMPO_ID_DO_ALVO_POR_FERRAMENTA` | `Mapping[str, str]` | `MappingProxyType({'responder_questao': 'id_questao', 'promover_aprendiz…` |
| `CAMPOS_DE_IDS_DA_EXCLUSAO_EM_LOTE` | `tuple[str, ...]` | `('ids_nos', 'ids_arestas')` |

### `IdentidadeSessaoMCP`

*DTO imutável* — Autor e papel fixados para toda a duração de uma sessão MCP.

**Campos:** `autor: str`, `papel: PapelAutor`

- `criar(autor: str, papel_declarado: str) -> 'IdentidadeSessaoMCP'` — Valida e congela a identidade da sessão a partir da configuração do servidor.
- `eh_humano() -> bool` `[property]` — Indica se a sessão foi aberta sob a identidade humana.

### `PoliticaIdentidadeMCP`

*serviço* — Decide se a identidade da sessão pode usar a ferramenta, pela política de governança do alvo.

- `autorizar(nome_ferramenta: str, identidade: IdentidadeSessaoMCP, argumentos: Mapping[str, Any]) -> ResultadoAutorizacao` — Consulta de autorização da ferramenta para a identidade corrente.

### `ResultadoAutorizacao`

*DTO imutável* — Veredito imutável sobre a permissão de uso de uma ferramenta MCP.

**Campos:** `autorizado: bool`, `motivo: str`

- `permitido() -> 'ResultadoAutorizacao'` — Constrói o veredito positivo padrão.
- `negado(motivo: str) -> 'ResultadoAutorizacao'` — Constrói o veredito negativo com a justificativa exibida ao agente.

### Funções do módulo

- `resolvedor_de_governanca_maxima(id_alvo: str, ramo_id: str) -> PoliticaGovernanca` — Resolvedor sem grafo: vale a política padrão, governança máxima.
- `resolvedor_do_kernel(kernel: WriteKernel) -> ResolvedorDePolitica` — Resolvedor que lê o grafo do kernel: o nó dá o projeto, a aresta dá o projeto da origem.

## `mcp/orquestracao_tarefa.py`

O que `criar_tarefa` grava para a orquestração: modelo, trilha, entrega, arquivos-alvo, correção e decisões.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `CAMPO_DECISOES` | `str` | `'decisoes'` |
| `CAMPO_TAREFA_PAI` | `str` | `'id_tarefa_pai'` |
| `MODELO_FORA_DA_TRILHA_LEVE` | `str` | `'opus'` |

### Funções do módulo

- `recusar_orquestracao_invalida(argumentos: Mapping[str, Any]) -> dict[str, Any] | None` — A primeira recusa entre modelo, trilha e entrega; None quando a chamada pode seguir.
- `propriedades_de_orquestracao(argumentos: Mapping[str, Any]) -> dict[str, Any]` — As propriedades que vieram na chamada; as ausentes não entram, para a Task antiga não mudar de forma.
- `arestas_de_orientacao(id_task: str, argumentos: Mapping[str, Any]) -> tuple[EspecificacaoAresta, ...]` — Uma aresta `orienta` de cada Decision declarada para a Task nova.
- `aresta_de_espera_da_correcao(id_task: str, argumentos: Mapping[str, Any]) -> tuple[EspecificacaoAresta, ...]` — A tarefa corrigida passa a depender da correção.

## `mcp/promocao_da_memoria.py`

A regra de quem promove o aprendizado pela ferramenta: outra sessão, no Projeto autônomo.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `ALVO_PROJETO` | `str` | `'projeto'` |
| `ALVO_GLOBAL` | `str` | `'global'` |
| `CAMPO_ID_DO_APRENDIZADO` | `str` | `'id_aprendizado'` |
| `CAMPO_ID_DA_SESSAO` | `str` | `'id_sessao'` |
| `CAMPO_ALVO` | `str` | `'alvo'` |
| `CAMPO_PROMOVIDO_POR` | `str` | `'promovido_por'` |
| `CAMPO_PROMOVIDO_POR_PAPEL` | `str` | `'promovido_por_papel'` |
| `CAMPO_PROMOVIDO_NA_SESSAO` | `str` | `'promovido_na_sessao'` |
| `NA_TELA` | `str` | `'a promocao e feita na tela de Memoria, pelo dono'` |

### `PromocaoPedida`

*DTO imutável* — O lote da promoção e o Projeto que ela alcança; sem operação quando o aprendizado já vale para ele.

**Campos:** `operacoes: tuple[ItemPatch, ...]`, `projeto: str`

### Funções do módulo

- `promocao_pedida(view: GrafoView, argumentos: Mapping[str, Any], quem: IdentidadeSessaoMCP) -> PromocaoPedida` — A promoção ao Projeto do aprendizado, com a proveniência; recusa com o campo o que a regra não deixa.

## `mcp/questoes_do_goal.py`

As dúvidas de um Goal ou de um repositório, lidas do grafo.

### Funções do módulo

- `goals_do_pedido(view: GrafoView, argumentos: Mapping[str, Any]) -> list[str]` — O Goal pedido, ou os Goals do Projeto do repositório; sem um nem outro, o pedido é recusado.
- `questoes_dos_goals(view: GrafoView, ids_goal: list[str]) -> list[dict[str, str]]` — As Questions de cada Goal, na ordem em que nasceram, com o Goal e a fatia que cada uma bloqueia.
- `ha_questao_aberta(questoes: list[dict[str, str]]) -> bool` — Alguma das dúvidas segue aberta.

## `mcp/server.py`

Servidor de Protocolo MCP (Model Context Protocol) para interação com agentes.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `CAMPO_PAPEL_RECUSADO` | `str` | `'papel'` |
| `ESQUEMAS_CONFERIDOS` | `Mapping[str, Mapping[str, Any]]` | `{definicao['name']: definicao['inputSchema'] for definicao in (*DEFINIC…` |

### `GraphowMCPServer`

*serviço* — Servidor MCP que disponibiliza ferramentas para agentes IA lerem e mutarem o grafo.

- `identidade() -> IdentidadeSessaoMCP` `[property]` — Identidade imutável sob a qual esta sessão opera.
- `politica_de_abertura() -> PoliticaGovernanca` — A política global vigente, a única que o aperto de mão conhece: a conexão ainda não tem projeto.
- `listar_ferramentas() -> list[dict[str, Any]]` — Retorna os metadados de todas as ferramentas MCP disponíveis.
- `executar_ferramenta(nome_ferramenta: str, argumentos: Mapping[str, Any]) -> dict[str, Any]` — Executa a ferramenta MCP sob a identidade da sessão e retorna resposta estruturada.

## `mcp/sessao_da_escrita.py`

A Sessao de uma escrita da memória: nasce no lote do primeiro registro, sob o Projeto do repositório.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `CAMPO_ID_DA_SESSAO` | `str` | `'id_sessao'` |
| `CAMPO_REPOSITORIO` | `str` | `'repositorio'` |

### Funções do módulo

- `operacoes_da_sessao(view: GrafoView, id_sessao: str, repositorio: str) -> list[ItemPatch]` — O que o lote leva para a Sessao existir: nada, se ela existe; senão o Projeto (se falta), a Sessao ativa e o `contem`.

## `mcp/stdio_protocolo.py`

Transporte e despacho do protocolo JSON-RPC 2.0 usado pelo servidor MCP stdio.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `VERSAO_PROTOCOLO_MCP` | `str` | `'2024-11-05'` |
| `CODIGO_ERRO_DE_PARSE` | `int` | `-32700` |
| `CODIGO_REQUISICAO_INVALIDA` | `int` | `-32600` |
| `CODIGO_METODO_NAO_ENCONTRADO` | `int` | `-32601` |
| `METODOS_DE_NOTIFICACAO` | `frozenset[str]` | `frozenset({'notifications/initialized', 'notifications/cancelled'})` |

### `CanalJsonRpc` (ABC)

*contrato* — Contrato de entrada e saída de mensagens do protocolo JSON-RPC.

- `ler_linhas() -> Iterator[str]` `[abstract]` — Itera as linhas recebidas do cliente MCP.
- `escrever_mensagem(mensagem: Mapping[str, Any]) -> None` `[abstract]` — Emite uma mensagem JSON-RPC serializada para o cliente.
- `registrar_falha(mensagem: str) -> None` `[abstract]` — Registra uma falha de transporte fora do canal de respostas.

### `CanalJsonRpcEmMemoria` (CanalJsonRpc)

*serviço* — Transporte determinístico para testes, com linhas de entrada pré-definidas.

- `ler_linhas() -> Iterator[str]` — Itera as linhas fornecidas na construção.
- `escrever_mensagem(mensagem: Mapping[str, Any]) -> None` — Acumula a mensagem emitida para inspeção posterior.
- `registrar_falha(mensagem: str) -> None` — Acumula a falha registrada para inspeção posterior.
- `mensagens() -> tuple[dict[str, Any], ...]` `[property]` — Cópia imutável das mensagens emitidas.
- `falhas() -> tuple[str, ...]` `[property]` — Cópia imutável das falhas registradas.

### `CanalJsonRpcStdio` (CanalJsonRpc)

*serviço* — Transporte concreto sobre a entrada e a saída padrão do processo.

- `preparar_codificacao() -> None` — Força UTF-8 nos fluxos, pois o protocolo MCP não admite outra codificação.
- `ler_linhas() -> Iterator[str]` — Itera as linhas da entrada padrão até o fechamento do canal.
- `escrever_mensagem(mensagem: Mapping[str, Any]) -> None` — Serializa e emite a mensagem em uma única linha na saída padrão.
- `registrar_falha(mensagem: str) -> None` — Escreve a falha na saída de erro, sem poluir o canal do protocolo.

### `DespachanteJsonRpc`

*serviço* — Roteia requisições JSON-RPC para as capacidades do servidor MCP.

- `despachar(requisicao: Mapping[str, Any]) -> None` — Encaminha a requisição ao método correspondente do protocolo.
- `responder_erro_de_transporte(codigo: int, mensagem: str) -> None` — Responde a uma linha que não chegou a ser requisição: sem id legível, vai com id nulo.

## `mcp/stdio_server.py`

Servidor MCP sobre transporte stdio com protocolo JSON-RPC 2.0.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `CODIGO_SUCESSO` | `int` | `0` |
| `CODIGO_FALHA_DOMINIO` | `int` | `1` |

### Funções do módulo

- `executar_loop_stdio(despachante: DespachanteJsonRpc, canal: CanalJsonRpc) -> None` — Loop principal de leitura de linhas JSON-RPC vindas do transporte.
- `iniciar_stdio_server(kernel: WriteKernel, identidade: IdentidadeSessaoMCP) -> None` — Executa o loop stdio do MCP sobre um kernel e uma identidade já resolvidos.
- `main(argumentos: Sequence[str] | None) -> int` — Ponto de entrada do módulo stdio MCP.

## `mcp/submissao.py`

Submissão de patches originados em ferramentas MCP sob a identidade da sessão.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `RAMO_PADRAO` | `str` | `'main'` |

### `ContextoFerramentaMCP`

*DTO imutável* — Dependências compartilhadas por todas as ferramentas de uma sessão MCP.

**Campos:** `kernel: WriteKernel`, `identidade: IdentidadeSessaoMCP`

### `PedidoSubmissaoMCP`

*DTO imutável* — Descrição imutável de um lote de operações a submeter ao kernel.

**Campos:** `operacoes: tuple[ItemPatch, ...]`, `justificativa: str`, `ramo_id: str`, `identificadores_criados: dict[str, Any]`

### `SubmissorPatchMCP`

*serviço* — Encaminha operações ao kernel usando sempre o papel fixado na sessão.

- `submeter(pedido: PedidoSubmissaoMCP) -> ResultadoSubmissao` — Constrói a proposta com a identidade da sessão e a envia aos portões.
- `submeter_e_relatar(pedido: PedidoSubmissaoMCP) -> dict[str, Any]` — Submete o lote e devolve a resposta padronizada da ferramenta MCP.

### Funções do módulo

- `extrair_ramo(argumentos: dict[str, Any]) -> str` — Lê o ramo alvo dos argumentos, com o ramo principal como padrão.

## `mcp/tool_definitions.py`

Definições formais de schemas para ferramentas MCP expostas a agentes LLM.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `DEFINICOES_FERRAMENTAS_MCP` | `list[dict[str, Any]]` | `[*DEFINICOES_DO_GERENTE_E_DO_HUMANO, *DEFINICOES_DA_MEMORIA, {'name': '…` |

## `mcp/validacao_dos_argumentos.py`

Os argumentos de uma chamada, conferidos contra o `inputSchema` da ferramenta antes do manipulador.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `RAIZ_DOS_ARGUMENTOS` | `str` | `'argumentos'` |

### Funções do módulo

- `recusa_dos_argumentos(nome_ferramenta: str, argumentos: Mapping[str, Any], esquema: Mapping[str, Any]) -> str` — O que está errado nos argumentos, campo a campo; vazio quando eles conferem.

