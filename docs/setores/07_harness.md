# Setor 07 — Integração com Harness

> Documento gerado a partir do código por `graphow docs-gerar`.
> Não edite à mão: a próxima geração sobrescreve. Para mudar o texto de missão
> da ala, edite `DEFINICOES_DE_SETOR` em `src/graphow/documentacao/setores.py`.

**Pacote:** `graphow.harness`

Ponto de entrada para hooks de ambiente registrarem sessões e execuções, sob identidade fixada na configuração.

## Inventário

15 módulos · 1519 linhas · 18 classes

| Módulo | Linhas | Papel |
| :--- | ---: | :--- |
| [`harness/consumo_do_disparo.py`](#harnessconsumododisparo) | 25 | O que o disparo do hook leva para a telemetria: o consumo lido da transcrição, no fim da sessão. |
| [`harness/entrada_hook.py`](#harnessentradahook) | 130 | Leitura do JSON que o ambiente entrega na entrada padrão do hook. |
| [`harness/forma_da_transcricao.py`](#harnessformadatranscricao) | 207 | A forma do contexto de uma execução: quanto cada turno carregou, o que as ferramentas devolveram, onde parou e o que leu. |
| [`harness/hook_adapter.py`](#harnesshookadapter) | 48 | Adaptador de ciclo de vida via hooks de harness (ex: Claude Code / IDE). |
| [`harness/identidade_harness.py`](#harnessidentidadeharness) | 30 | Identidade sob a qual um harness registra sessões e execuções no grafo. |
| [`harness/interfaces.py`](#harnessinterfaces) | 20 | Interface abstrata para adaptadores de ciclo de vida do harness. |
| [`harness/leitura_por_shell.py`](#harnessleituraporshell) | 110 | Os caminhos que um comando de shell lê, tirados do texto do comando por heurística conservadora. |
| [`harness/linha_de_cota.py`](#harnesslinhadecota) | 56 | A linha `Cota: 5h <n>%, semana <n>%` que a raiz escreve, lida de volta da transcrição. |
| [`harness/pendencias_do_projeto.py`](#harnesspendenciasdoprojeto) | 58 | O que está em aberto num Projeto: os Goals sem conclusão, as dúvidas abertas e o que a sessão anterior deixou. |
| [`harness/repositorio.py`](#harnessrepositorio) | 18 | Do diretório de trabalho ao nome do projeto: o repositório é a unidade natural da memória. |
| [`harness/retomada.py`](#harnessretomada) | 261 | A vista de retomada: o que o hook de início imprime para o agente ler antes de trabalhar. |
| [`harness/servico_harness.py`](#harnessservicoharness) | 120 | Serviço que liga os hooks do ambiente à telemetria e, se ela existir, à Sessao do grafo. |
| [`harness/telemetria_do_humano.py`](#harnesstelemetriadohumano) | 104 | A sessão do humano na telemetria: uma linha por sessão do Claude Code, aberta no início e fechada no fim. |
| [`harness/transcricao.py`](#harnesstranscricao) | 315 | O consumo de uma execução lido da transcrição que o ambiente grava: tokens, modelos e tarefas. |

## `harness/consumo_do_disparo.py`

O que o disparo do hook leva para a telemetria: o consumo lido da transcrição, no fim da sessão.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `MOTIVO_SEM_TRANSCRIPT_PATH` | `str` | `'sem_transcript_path'` |

### Funções do módulo

- `ler_disparo(fase: FaseDoHarness, entrada: EntradaDeHook) -> LeituraDaTranscricao` — No fim da sessão, a transcrição dela; no início, nada.

## `harness/entrada_hook.py`

Leitura do JSON que o ambiente entrega na entrada padrão do hook.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `CHAVE_SESSAO` | `str` | `'session_id'` |
| `CHAVE_MODELO` | `str` | `'model'` |
| `CHAVE_DIRETORIO` | `str` | `'cwd'` |
| `CHAVES_DE_IDENTIFICACAO_DO_MODELO` | `tuple[str, ...]` | `('id', 'display_name')` |
| `CHAVES_DE_MOTIVO` | `tuple[str, ...]` | `('reason', 'source', 'hook_event_name')` |
| `CHAVE_TRANSCRICAO` | `str` | `'transcript_path'` |
| `CHAVE_TRANSCRICAO_DO_AGENTE` | `str` | `'agent_transcript_path'` |
| `CHAVE_ID_AGENTE` | `str` | `'agent_id'` |
| `CHAVE_TIPO_AGENTE` | `str` | `'agent_type'` |
| `MODELO_DESCONHECIDO` | `str` | `'desconhecido'` |

### `EntradaDeHook`

*DTO imutável* — Os campos do payload do hook que o Graphow aproveita.

**Campos:** `id_sessao: str`, `modelo: str`, `motivo: str`, `diretorio: str`, `transcricao: str`, `transcricao_do_agente: str`, `id_agente: str`, `tipo_agente: str`

- `tem_sessao() -> bool` `[property]` — Informa se a entrada trouxe um identificador de sessão utilizável.
- `caminhos_de_transcricao() -> dict[str, str]` — Os caminhos como o ambiente os nomeia, para quem procura a transcrição de um subagente.

### Funções do módulo

- `interpretar_entrada_de_hook(texto: str) -> EntradaDeHook` — Converte o corpo do hook em DTO, tolerando entrada ausente ou malformada.
- `ler_entrada_de_hook(fonte: IO[str]) -> EntradaDeHook` — Lê e interpreta o payload do hook a partir de um fluxo de texto.
- `preparar_fluxos_do_hook(entrada: IO[str] | None, saida: IO[str] | None) -> None` — Põe a entrada e a saída padrão em UTF-8: o ambiente fala UTF-8, e o Windows abre os canos em cp1252.

## `harness/forma_da_transcricao.py`

A forma do contexto de uma execução: quanto cada turno carregou, o que as ferramentas devolveram, onde parou e o que leu.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `CHAVES_DE_CONTEXTO` | `tuple[str, ...]` | `('input_tokens', 'cache_read_input_tokens', 'cache_creation_input_token…` |
| `LIMITE_DE_SAIDA_GRANDE` | `int` | `2000` |
| `PAUSA_LONGA_S` | `int` | `300` |
| `LIMITE_DE_CAMINHOS_LIDOS` | `int` | `200` |
| `CAMPO_DE_CAMINHO_POR_FERRAMENTA` | `Mapping[str, str]` | `{'Read': 'file_path', 'Grep': 'path', 'Glob': 'path'}` |
| `FERRAMENTAS_DE_SHELL` | `frozenset[str]` | `frozenset({'Bash', 'PowerShell'})` |
| `CAMPO_DO_COMANDO` | `str` | `'command'` |
| `SEPARADOR_DO_NOME_MCP` | `str` | `'__'` |
| `FERRAMENTA_DESCONHECIDA` | `str` | `'?'` |
| `CAMPO_CONTEXTO_MEDIO` | `str` | `'contexto_medio_turno'` |
| `CAMPO_CONTEXTO_MAXIMO` | `str` | `'contexto_maximo_turno'` |
| `CAMPO_MAIOR_SAIDA` | `str` | `'maior_saida_ferramenta'` |
| `CAMPO_SAIDAS_GRANDES` | `str` | `'saidas_acima_2000'` |
| `CAMPO_PAUSAS_LONGAS` | `str` | `'pausas_acima_5min'` |
| `CAMPO_MAIOR_PAUSA` | `str` | `'maior_pausa_s'` |
| `CAMPO_CAMINHOS_LIDOS` | `str` | `'caminhos_lidos'` |
| `CAMPO_CAMINHOS_LIDOS_SHELL` | `str` | `'caminhos_lidos_shell'` |
| `CAMPO_SAIDAS_GRANDES_POR_FERRAMENTA` | `str` | `'saidas_grandes_por_ferramenta'` |

### `AcumuladorDeForma`

*serviço* — Junta, entrada por entrada, o que dá a forma do contexto; o contexto por turno vem dos usos já deduplicados.

- `registrar_resposta(identificador: str, instante: datetime | None, conteudo: object) -> None` — O instante de um bloco da resposta do modelo e os caminhos que as chamadas dele leem.
- `registrar_resultados(conteudo: object) -> None` — O tamanho do texto de cada resposta de ferramenta, uma vez por chamada respondida.
- `consolidar(usos: Iterable[Mapping[str, Any]]) -> FormaDoContexto` — A forma do que foi registrado, com o contexto de cada mensagem do modelo.

### `FormaDoContexto`

*DTO imutável* — O contexto de cada turno, o tamanho de cada saída de ferramenta, as pausas e os caminhos lidos.

**Campos:** `contextos: tuple[int, ...]`, `saidas_de_ferramenta: tuple[int, ...]`, `pausas_s: tuple[int, ...]`, `caminhos_lidos: tuple[str, ...]`, `caminhos_lidos_shell: tuple[str, ...]`, `ferramentas_das_saidas: tuple[str, ...]`

- `em_propriedades() -> dict[str, Any]` — As propriedades do Run, cada grupo só quando a transcrição trouxe o dado.

### `_JanelaDaMensagem`

*serviço* — O primeiro e o último instante em que os blocos de uma mesma mensagem foram gravados.

**Campos:** `inicio: datetime`, `fim: datetime`

## `harness/hook_adapter.py`

Adaptador de ciclo de vida via hooks de harness (ex: Claude Code / IDE).

### `HookHarnessAdapter` (AdaptadorDeHarness)

*serviço* — Traduz o início e o fim de uma sessão em duas escritas de status, sobre a Sessao que já existe.

- `registrar_fim_sessao(id_sessao: str, resumo: str) -> bool` — Conclui a sessão e, só quando alguém o declarou, grava o resumo.
- `registrar_reabertura_sessao(id_sessao: str) -> bool` — Devolve a sessão a `ativa`: o ambiente retoma sessões que o fim já encerrou.

## `harness/identidade_harness.py`

Identidade sob a qual um harness registra sessões e execuções no grafo.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `PAPEIS_VALIDOS_EM_HARNESS` | `frozenset[PapelAutor]` | `frozenset({PapelAutor.SISTEMA, PapelAutor.HUMANO})` |

### `IdentidadeHarness`

*DTO imutável* — Autor e papel fixados na configuração do harness, não na chamada.

**Campos:** `autor: str`, `papel: PapelAutor`

## `harness/interfaces.py`

Interface abstrata para adaptadores de ciclo de vida do harness.

### `AdaptadorDeHarness` (ABC)

*contrato* — Contrato das duas escritas que o hook faz, e só sobre a Sessao que já existe no grafo.

- `registrar_fim_sessao(id_sessao: str, resumo: str) -> bool` `[abstract]` — Marca a conclusão de uma sessão no grafo compartilhado.
- `registrar_reabertura_sessao(id_sessao: str) -> bool` `[abstract]` — Devolve a `ativa` uma sessão que o fim já encerrou e o ambiente retomou.

## `harness/leitura_por_shell.py`

Os caminhos que um comando de shell lê, tirados do texto do comando por heurística conservadora.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `LEITORES_SIMPLES` | `frozenset[str]` | `frozenset({'cat', 'head', 'tail', 'less', 'wc', 'get-content', 'gc', 't…` |
| `LEITORES_COM_PADRAO` | `frozenset[str]` | `frozenset({'grep', 'rg', 'sed'})` |
| `LEITOR_POR_PARAMETRO` | `str` | `'select-string'` |
| `PARAMETROS_DE_CAMINHO` | `frozenset[str]` | `frozenset({'-path', '-literalpath'})` |
| `FLAGS_DE_PADRAO` | `frozenset[str]` | `frozenset({'-e', '-f', '--regexp', '--file', '--expression'})` |
| `FLAGS_DE_EDICAO` | `frozenset[str]` | `frozenset({'-i', '--in-place'})` |
| `SEPARADORES` | `frozenset[str]` | `frozenset({';', '|', '||', '&&', '&', '(', ')'})` |
| `ASPAS` | `str` | `'"\''` |
| `CARACTERES_DE_REDIRECIONAMENTO` | `str` | `'<>&'` |
| `MARCA_DE_HEREDOC` | `str` | `'<<'` |

### Funções do módulo

- `caminhos_lidos_no_comando(comando: str) -> tuple[str, ...]` — Os caminhos que os leitores reconhecidos do comando leem, na ordem; vazio na dúvida.

## `harness/linha_de_cota.py`

A linha `Cota: 5h <n>%, semana <n>%` que a raiz escreve, lida de volta da transcrição.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `PADRAO_DA_COTA` | `re.Pattern[str]` | `re.compile('^[ \\t>*_-]*cota\\s*:\\s*[*_]*\\s*5\\s*h\\s*(?P<cinco_horas…` |
| `MARCAS_DA_COTA` | `tuple[str, ...]` | `('Cota', 'cota', 'COTA')` |
| `PREFIXO_COTA_5H` | `str` | `'cota_5h_'` |
| `PREFIXO_COTA_SEMANAL` | `str` | `'cota_semanal_'` |
| `MOMENTO_DO_DESPACHO` | `str` | `'inicio'` |
| `MOMENTO_DA_PARADA` | `str` | `'fim'` |

### `CotaDeclarada`

*DTO imutável* — Os percentuais da janela de 5 horas e da semanal, como a raiz os leu.

**Campos:** `cinco_horas: float`, `semanal: float`

- `em_propriedades(momento: str) -> dict[str, float]` — As propriedades do Run para o momento dado: `inicio` no despacho, `fim` na parada.

### Funções do módulo

- `ultima_cota(texto: str) -> CotaDeclarada | None` — A última linha de cota do texto; None quando ele não traz nenhuma.

## `harness/pendencias_do_projeto.py`

O que está em aberto num Projeto: os Goals sem conclusão, as dúvidas abertas e o que a sessão anterior deixou.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `STATUS_QUE_FECHA_O_GOAL` | `str` | `StatusTask.CONCLUIDO.value` |

### `DescendenciaDoProjeto`

*DTO imutável* — Os nós abaixo de um Projeto pela contenção, achados uma vez e consultados por tipo.

**Campos:** `nos: tuple[NoGrafo, ...]`

- `de(id_projeto: str, view: GrafoView) -> 'DescendenciaDoProjeto'` — Desce do Projeto sem repetir nó: um ciclo na contenção não prende a busca.
- `do_tipo(tipo: TipoNo, onde: Callable[[NoGrafo], bool]) -> tuple[NoGrafo, ...]` — Os nós do tipo que passam no filtro, na ordem de criação.

### Funções do módulo

- `goal_esta_aberto(no: NoGrafo) -> bool` — O Goal que ninguém concluiu: sem status ou com qualquer status que não fecha.
- `duvida_esta_aberta(no: NoGrafo) -> bool` — A Question que segue `aberta`; as antigas, sem status, contam como abertas.

## `harness/repositorio.py`

Do diretório de trabalho ao nome do projeto: o repositório é a unidade natural da memória.

### Funções do módulo

- `nome_do_projeto(caminho: Path) -> str` — O nome da pasta do repositório, que é o nome natural do projeto.

## `harness/retomada.py`

A vista de retomada: o que o hook de início imprime para o agente ler antes de trabalhar.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `TITULO_DA_VISTA` | `str` | `'Memoria do graphow para esta sessao'` |
| `TITULO_DOS_GOALS` | `str` | `'### Goals abertos'` |
| `TITULO_DAS_DUVIDAS` | `str` | `'### Duvidas abertas'` |
| `TITULO_DOS_APRENDIZADOS` | `str` | `'### Aprendizados aplicaveis'` |
| `TITULO_DA_SESSAO_ANTERIOR` | `str` | `'### Sessao anterior'` |
| `TITULO_DA_SESSAO_RETOMADA` | `str` | `'### Esta sessao (retomada)'` |
| `TITULO_DA_MEMORIA_POR_FAZER` | `str` | `'### Memoria por fazer'` |
| `TITULO_DOS_APRENDIZADOS_POR_PROMOVER` | `str` | `'### Aprendizados por promover'` |
| `REGRA_DA_PROMOCAO_AUTONOMA` | `str` | `'Regra: modo autonomo: outra sessao promove ao Projeto com `promover_ap…` |
| `REGRA_DA_PROMOCAO_SUPERVISIONADA` | `str` | `'Regra: modo supervisionado: o dono promove na tela de Memoria, e `prom…` |
| `LIMITE_DE_APRENDIZADOS` | `int` | `12` |
| `LIMITE_DE_PENDENCIAS` | `int` | `8` |
| `LIMITE_DE_CARACTERES_DA_CONDENSACAO` | `int` | `600` |
| `LIMITE_DE_CARACTERES_DA_PERGUNTA` | `int` | `160` |
| `SEM_APRENDIZADOS` | `str` | `'- nenhum aprendizado registrado para este projeto ainda: o que aprende…` |
| `SEM_SESSAO_ANTERIOR` | `str` | `'- nenhuma sessao anterior com trabalho registrado neste Projeto.'` |
| `SEM_GOALS` | `str` | `'- nenhum Goal aberto neste Projeto.'` |
| `SEM_DUVIDAS` | `str` | `'- nenhuma duvida aberta neste Projeto.'` |
| `SEM_PROJETO` | `str` | `'Este repositorio ainda nao tem Projeto no grafo: a sessao nasce na pri…` |

### `PedidoDeRetomada`

*DTO imutável* — O que a vista precisa: a projeção, a sessão que abre e o Projeto do repositório (vazio se não há).

**Campos:** `view: GrafoView`, `id_sessao: str`, `id_projeto: str`

### Funções do módulo

- `montar_vista_de_retomada(pedido: PedidoDeRetomada) -> tuple[str, ...]` — As linhas da vista, prontas para a saída padrão do hook; só a sessão e o protocolo quando não há Projeto.

## `harness/servico_harness.py`

Serviço que liga os hooks do ambiente à telemetria e, se ela existir, à Sessao do grafo.

### `FaseDoHarness` (str, Enum)

*serviço* — Os dois momentos do ciclo de vida que o ambiente comunica: o SessionStart e o SessionEnd.

### `PedidoDeCicloDeVida`

*DTO imutável* — O que o hook informa em cada disparo.

**Campos:** `fase: FaseDoHarness`, `id_sessao: str`, `modelo: str`, `resumo: str`, `ramo_id: str`, `diretorio_de_trabalho: str`, `leitura: LeituraDaTranscricao`

### `ResultadoCicloDeVida`

*DTO imutável* — Recibo do que o serviço fez: se deu certo, a raiz do repositório e se havia Sessao no grafo.

**Campos:** `sucesso: bool`, `mensagem: str`, `repositorio: str`, `sessao_no_grafo: bool`

### `ServicoHarness`

*serviço* — Traduz cada disparo do hook em telemetria e, quando a Sessao já existe, em troca de status.

- `registrar(pedido: PedidoDeCicloDeVida) -> ResultadoCicloDeVida` — Abre ou fecha a linha da telemetria e acerta o status da Sessao, se ela existe.

## `harness/telemetria_do_humano.py`

A sessão do humano na telemetria: uma linha por sessão do Claude Code, aberta no início e fechada no fim.

### `SessaoDoHook`

*DTO imutável* — O que o hook sabe da sessão: o id, a raiz do repositório onde rodou e o modelo declarado.

**Campos:** `id: str`, `repositorio: str`, `modelo: str`

### Funções do módulo

- `abrir_linha(telemetria: RepositorioTelemetria, sessao: SessaoDoHook) -> None` — Abre a linha da sessão; se ela já existe (sessão retomada), a devolve a `em_andamento` sem fim.
- `fechar_linha(telemetria: RepositorioTelemetria, sessao: SessaoDoHook, leitura: LeituraDaTranscricao) -> None` — Fecha a linha com o consumo lido da transcrição; sem linha aberta (hook instalado no meio), abre e fecha.

## `harness/transcricao.py`

O consumo de uma execução lido da transcrição que o ambiente grava: tokens, modelos e tarefas.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `CHAVES_DE_USO` | `Mapping[str, str]` | `{'input_tokens': 'tokens_entrada', 'output_tokens': 'tokens_saida', 'ca…` |
| `MODELO_SINTETICO` | `str` | `'<synthetic>'` |
| `SUFIXO_DE_ASSUMIR_TAREFA` | `str` | `'__assumir_tarefa'` |
| `CAMPO_AUTOR_DO_RECIBO` | `str` | `'autor'` |
| `MARCAS_DE_LINHA_UTIL` | `tuple[str, ...]` | `('"usage"', SUFIXO_DE_ASSUMIR_TAREFA, '"tool_result"', *MARCAS_DA_COTA)` |
| `MARCA_DE_INSTANTE` | `str` | `'"timestamp"'` |
| `MARCA_DE_USUARIO` | `str` | `'"user"'` |
| `CAMPO_MOTIVO_SEM_CONSUMO` | `str` | `'motivo_sem_consumo'` |
| `MOTIVO_TRANSCRICAO_AUSENTE` | `str` | `'transcricao_ausente'` |
| `MOTIVO_ERRO_DE_LEITURA` | `str` | `'erro_de_leitura'` |

### `AcumuladorDeConsumo`

*serviço* — Soma a transcrição entrada por entrada, contando cada mensagem do modelo uma vez só.

- `abrir_com(despacho: Mapping[str, Any]) -> None` — Lê a cota do prompt de despacho, a primeira entrada do usuário na transcrição do subagente.
- `marcar_instante(entrada: Mapping[str, Any]) -> bool` — Estende a janela da execução até o instante da entrada; False quando ela não traz um válido.
- `acrescentar(entrada: Mapping[str, Any]) -> None` — Registra o uso, o modelo e as tarefas de uma resposta do modelo, e o autor que a ferramenta devolveu.
- `consolidar() -> ConsumoDaTranscricao` — Os totais do que foi acrescentado.

### `ConsumoDaTranscricao`

*DTO imutável* — O que uma execução gastou e em que trabalhou, pronto para virar propriedades do Run.

**Campos:** `tokens: Mapping[str, int]`, `mensagens_de_modelo: int`, `modelos: tuple[str, ...]`, `tarefas: tuple[str, ...]`, `autores_mcp: tuple[str, ...]`, `inicio: datetime | None`, `fim: datetime | None`, `cota_do_despacho: CotaDeclarada | None`, `ultima_cota_escrita: CotaDeclarada | None`, `forma: FormaDoContexto`

- `modelo_principal() -> str` `[property]` — O modelo que mais respondeu; vazio quando nenhum respondeu.
- `em_propriedades() -> dict[str, Any]` — As propriedades do Run: tokens por categoria, modelos, tarefas assumidas, com que autores, quando e a forma do contexto.

### `LeituraDaTranscricao`

*DTO imutável* — O consumo lido ou, sem ele, o motivo: quem mede separa o arquivo ausente do ilegível.

**Campos:** `consumo: ConsumoDaTranscricao | None`, `motivo_sem_consumo: str`

### Funções do módulo

- `ler_consumo(caminho: Path) -> ConsumoDaTranscricao | None` — O consumo da transcrição no caminho; None quando o arquivo não existe ou não se lê.
- `ler_transcricao(caminho: Path) -> LeituraDaTranscricao` — O consumo da transcrição no caminho, ou o motivo de não haver um.
- `localizar_transcricao_do_subagente(caminhos: Mapping[str, str], id_agente: str) -> Path | None` — A transcrição do subagente: a que o hook indicar, ou a pasta `subagents` da sessão.
- `ler_instante(valor: object) -> datetime | None` — O instante ISO 8601 de uma entrada, em UTC; o que não se lê como instante vira None.

