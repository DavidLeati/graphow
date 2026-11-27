# Setor 01 — Núcleo Ontológico

> Documento gerado a partir do código por `graphow docs-gerar`.
> Não edite à mão: a próxima geração sobrescreve. Para mudar o texto de missão
> da ala, edite `DEFINICOES_DE_SETOR` em `src/graphow/documentacao/setores.py`.

**Pacote:** `graphow.core`

Vocabulário da ontologia (versão 2.0.0: a escrita aceita o livro-razão e a memória, e Setor, Note, Constraint, Run e Governanca são legado que o replay segue lendo; o vocabulário guarda ainda o aceite no centro da 1.7.0, com os tipos Criterio e Achado e a aresta fere, o papel orquestrador da 1.6.0, o escopo governado da 1.5.0 e a Evidence localizada por fonte genérica), modelos imutáveis do grafo, eventos do log, os modos de falha da taxonomia MAST e a hierarquia de exceções de domínio. Não depende de nenhum outro setor.

## Inventário

12 módulos · 1158 linhas · 34 classes

| Módulo | Linhas | Papel |
| :--- | ---: | :--- |
| [`core/aceite.py`](#coreaceite) | 132 | O vocabulário do aceite no centro: o que o kernel e o orquestrador leem e escrevem do Critério, do Achado e da verificação. |
| [`core/escopo.py`](#coreescopo) | 11 | Convenções do escopo governado que ainda têm leitor: o tipo do Constraint. |
| [`core/events.py`](#coreevents) | 93 | Definições de eventos de log transacionais append-only do Graphow. |
| [`core/exceptions.py`](#coreexceptions) | 65 | Hierarquia de exceções de domínio cirúrgicas do Graphow. |
| [`core/falhas.py`](#corefalhas) | 84 | Vocabulário de modos de falha, na taxonomia MAST (Cemri et al., 2025). |
| [`core/models.py`](#coremodels) | 196 | Modelos imutáveis do Grafo, Nós, Arestas e Metadados Temporais. |
| [`core/modo_do_projeto.py`](#coremododoprojeto) | 88 | O modo de um Projeto e a conversão da governança antiga para ele. |
| [`core/ontologia.py`](#coreontologia) | 119 | Versão declarada do vocabulário da ontologia e a impressão digital que a checa. |
| [`core/orquestracao.py`](#coreorquestracao) | 80 | Propriedades que a orquestração grava na Task, no Goal, na Evidence de revisão e na Decision de aceite. |
| [`core/repositorio.py`](#corerepositorio) | 92 | Onde um caminho mora: a raiz do repositório git, a chave que a identifica e o nome da pasta. |
| [`core/types.py`](#coretypes) | 142 | Definições de enumerações e tipos de valor base para a ontologia do Graphow. |

## `core/aceite.py`

O vocabulário do aceite no centro: o que o kernel e o orquestrador leem e escrevem do Critério, do Achado e da verificação.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `ACAO_DA_VERIFICACAO` | `str` | `'verificacao_do_goal'` |
| `CAMPO_ACAO` | `str` | `'acao'` |
| `CAMPO_NUMERO` | `str` | `'numero'` |
| `CAMPO_MARCO` | `str` | `'marco'` |
| `CAMPO_FINAL` | `str` | `'final'` |
| `CAMPO_VEREDITO` | `str` | `'veredito'` |
| `CAMPO_COMMIT` | `str` | `'commit'` |
| `CAMPO_COMMIT_DO_CODIGO` | `str` | `'commit_do_codigo'` |
| `CAMPO_PARECERES` | `str` | `'pareceres'` |
| `CAMPO_NO_DO_PARECER` | `str` | `'no'` |
| `VEREDITO_LIMPO` | `str` | `'aprovado'` |
| `VEREDITO_COM_BLOQUEANTE` | `str` | `'rejeitado'` |
| `CAMPO_PONTA_DO_RAMO` | `str` | `'ponta_do_ramo'` |
| `CAMPO_EQUIVALENTE_A` | `str` | `'equivalente_a'` |
| `CAMPO_PLANO` | `str` | `'plano'` |
| `CAMPO_CRITERIOS_DO_PLANO` | `str` | `'criterios'` |
| `CAMPO_CONDUCAO` | `str` | `'orquestracao'` |
| `CAMPO_CODIGO` | `str` | `'codigo'` |
| `CAMPO_TEXTO` | `str` | `'texto'` |
| `CAMPO_VERIFICACAO` | `str` | `'verificacao'` |
| `CAMPO_ESTADO` | `str` | `'estado'` |
| `VERIFICACAO_POR_TESTE` | `str` | `'teste'` |
| `VERIFICACAO_POR_CHECAGEM` | `str` | `'checagem'` |
| `VERIFICACOES_DE_CRITERIO` | `tuple[str, ...]` | `(VERIFICACAO_POR_TESTE, VERIFICACAO_POR_CHECAGEM)` |
| `ESTADO_PENDENTE` | `str` | `'pendente'` |
| `VEREDITO_QUE_ATENDE` | `str` | `'atende'` |
| `VEREDITO_PARCIAL` | `str` | `'parcial'` |
| `VEREDITO_NAO_ATENDE` | `str` | `'nao_atende'` |
| `VEREDITOS_DE_CRITERIO` | `tuple[str, ...]` | `(VEREDITO_QUE_ATENDE, VEREDITO_PARCIAL, VEREDITO_NAO_ATENDE)` |
| `ESTADOS_DO_CRITERIO` | `tuple[str, ...]` | `(ESTADO_PENDENTE, *VEREDITOS_DE_CRITERIO)` |
| `CAMPO_TESTES_DE_ACEITE` | `str` | `'testes_de_aceite'` |
| `CAMPO_CHECAGEM` | `str` | `'checagem'` |
| `CAMPO_JA_ATENDIDO` | `str` | `'ja_atendido'` |
| `CAMPO_COMMIT_DO_ACEITE` | `str` | `'commit_do_aceite'` |
| `CAMPO_RETIRADO` | `str` | `'retirado'` |
| `PROPRIEDADES_DERIVADAS_DO_CRITERIO` | `frozenset[str]` | `frozenset({CAMPO_ESTADO, CAMPO_TESTES_DE_ACEITE, CAMPO_CHECAGEM, CAMPO_…` |
| `CAMPO_TIPO_DA_DECISION` | `str` | `'tipo'` |
| `TIPO_DECISAO` | `str` | `'decisao'` |
| `TIPO_RESTRICAO` | `str` | `'restricao'` |
| `TIPOS_DA_DECISION` | `tuple[str, ...]` | `(TIPO_DECISAO, TIPO_RESTRICAO)` |
| `CAMPO_FORA_DO_ESCOPO` | `str` | `'fora_do_escopo'` |
| `CAMPO_EM_ABERTO` | `str` | `'em_aberto'` |
| `CAMPO_GRAVIDADE` | `str` | `'gravidade'` |
| `GRAVIDADE_BLOQUEANTE` | `str` | `'bloqueante'` |
| `GRAVIDADE_ACOMPANHAMENTO` | `str` | `'acompanhamento'` |
| `GRAVIDADES` | `tuple[str, ...]` | `(GRAVIDADE_BLOQUEANTE, GRAVIDADE_ACOMPANHAMENTO)` |
| `ESTADO_ABERTO` | `str` | `'aberto'` |
| `ESTADO_CORRIGIDO` | `str` | `'corrigido'` |
| `ESTADO_RESOLVIDO` | `str` | `'resolvido'` |
| `ESTADO_DESCARTADO` | `str` | `'descartado'` |
| `ESTADO_DO_ACOMPANHAMENTO` | `str` | `'pendente'` |
| `ESTADOS_QUE_ENCERRAM_O_BLOQUEANTE` | `frozenset[str]` | `frozenset({ESTADO_RESOLVIDO, ESTADO_DESCARTADO})` |
| `ACAO_DA_REVISAO_DE_RISCO` | `str` | `'revisao_de_risco'` |
| `CAMPO_COMMIT_DA_CORRECAO` | `str` | `'commit_da_correcao'` |
| `CAMPO_MOTIVO_DO_DESCARTE` | `str` | `'motivo_do_descarte'` |
| `CAMPO_ACEITE` | `str` | `'aceite'` |
| `CAMPO_STATUS` | `str` | `'status'` |
| `CAMPO_INTEGRADO_EM` | `str` | `'integrado_em'` |
| `CAMPO_PEDIDOS_ATENDIDOS` | `str` | `'pedidos_atendidos'` |
| `CAMPO_PLANOS_RECUSADOS` | `str` | `'planos_recusados'` |
| `CAMPO_ACEITE_ANTES_DO_REBASE` | `str` | `'aceite_antes_do_rebase'` |
| `CAMPO_CANCELAMENTO_TARDIO` | `str` | `'cancelamento_tardio'` |
| `PROPRIEDADES_DO_ORQUESTRADOR_NO_GOAL` | `frozenset[str]` | `frozenset({CAMPO_PONTA_DO_RAMO, CAMPO_CONDUCAO, CAMPO_PLANO, CAMPO_ACEI…` |
| `CAMPO_ACAO_DO_HUMANO` | `str` | `'acao_do_humano'` |
| `CAMPO_GOAL_DO_PEDIDO` | `str` | `'goal'` |
| `CAMPO_ALVO_DO_PEDIDO` | `str` | `'alvo'` |
| `ACAO_RETIRAR_CRITERIO` | `str` | `'retirar_criterio'` |
| `ACAO_RECUSAR_PLANO` | `str` | `'recusar_plano'` |
| `STATUS_CONCLUIDO` | `str` | `'concluido'` |
| `STATUS_CANCELADO` | `str` | `'cancelado'` |
| `CAMPO_MOTIVO_DO_CANCELAMENTO` | `str` | `'motivo_do_cancelamento'` |

## `core/escopo.py`

Convenções do escopo governado que ainda têm leitor: o tipo do Constraint.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `CAMPO_TIPO_CONSTRAINT` | `str` | `'tipo'` |
| `CONSTRAINT_CRITERIO_ACEITE` | `str` | `'criterio_aceite'` |
| `CONSTRAINT_FRONTEIRA` | `str` | `'fronteira'` |

## `core/events.py`

Definições de eventos de log transacionais append-only do Graphow.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `CAMPO_ROTULO` | `str` | `'rotulo'` |
| `CAMPO_PROPRIEDADES` | `str` | `'propriedades'` |
| `CAMPO_PROPRIEDADES_REMOVIDAS` | `str` | `'propriedades_removidas'` |

### `DadosCriacaoEvento`

*DTO imutável* — DTO imutável para criação de novos eventos no log.

**Campos:** `seq: int`, `autor: str`, `papel: PapelAutor`, `tipo_evento: TipoEvento`, `payload: Mapping[str, Any]`, `origem: OrigemEvento`, `ramo_id: str`, `parent_evento_id: str | None`, `trace_id: str | None`, `versao_ontologia: str`

### `EventoLog`

*DTO imutável* — Evento imutável de log append-only para fonte de verdade determinística.

**Campos:** `id: str`, `seq: int`, `timestamp_utc: str`, `autor: str`, `papel: PapelAutor`, `origem: OrigemEvento`, `tipo_evento: TipoEvento`, `payload: Mapping[str, Any]`, `ramo_id: str`, `parent_evento_id: str | None`, `trace_id: str | None`, `versao_ontologia: str`

- `criar(dados: DadosCriacaoEvento) -> 'EventoLog'` — Fábrica com geração automática de UUID e timestamp ISO 8601 UTC via DTO.
- `serializar_payload_json() -> str` — Serializa o payload do evento em JSON ordenado determinístico.

### `TipoEvento` (str, Enum)

*serviço* — Tipos de eventos registráveis no log append-only.

## `core/exceptions.py`

Hierarquia de exceções de domínio cirúrgicas do Graphow.

### `ErroCicloDetectado` (ErroInvarianteGrafo)

*serviço* — Lançado quando uma aresta de dependência cria um ciclo proibido.

### `ErroConcorrenciaPersistente` (GraphowError)

*serviço* — Lançado quando as tentativas de resolver conflitos de escrita se esgotam.

### `ErroConflitoDeSequencia` (GraphowError)

*serviço* — Lançado quando dois escritores tentam ocupar a mesma posição do log.

### `ErroEntidadeNaoEncontrada` (GraphowError)

*serviço* — Lançado quando um nó, aresta ou evento solicitado não existe.

### `ErroInvarianteGrafo` (GraphowError)

*serviço* — Lançado quando uma mutação quebra uma regra de integridade relacional do grafo.

### `ErroLockConcorrencia` (GraphowError)

*serviço* — Lançado quando múltiplos escritores tentam adquirir lock sobre a mesma Task.

### `ErroNaoDeterminismo` (GraphowError)

*serviço* — Lançado quando uma projeção diverge em relação ao replay do log.

### `ErroOrcamentoExcedido` (GraphowError)

*serviço* — Lançado quando a materialização de contexto excede o orçamento estrito de tokens.

### `ErroPatchInvalido` (GraphowError)

*serviço* — Lançado quando a estrutura do JSON Patch é sintaticamente inválida.

### `ErroPermissaoPapel` (GraphowError)

*serviço* — Lançado quando um autor tenta executar uma ação não permitida para seu papel.

### `ErroSegurancaPatch` (GraphowError)

*serviço* — Lançado quando um patch tenta acessar campos protegidos (ex: prototype pollution).

### `ErroValidacaoOntologia` (GraphowError)

*serviço* — Lançado quando uma estrutura viola as regras da ontologia formal.

### `GraphowError` (Exception)

*serviço* — Exceção raiz para todas as falhas de domínio do Graphow.

- `formatar_para_llm() -> str` — Formata o erro de forma estruturada para autocorreção por agentes.

## `core/falhas.py`

Vocabulário de modos de falha, na taxonomia MAST (Cemri et al., 2025).

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `CATEGORIA_POR_MODO` | `Mapping[ModoFalhaMAST, CategoriaFalhaMAST]` | `{ModoFalhaMAST.VIOLACAO_PERMISSAO_PAPEL: CategoriaFalhaMAST.DESALINHAME…` |

### `CategoriaFalhaMAST` (str, Enum)

*serviço* — 3 macro-categorias de falha em sistemas multi-agente conforme MAST.

### `ModoFalhaMAST` (str, Enum)

*serviço* — Modos específicos de falha que os portões do kernel sabem recusar.

### Funções do módulo

- `categoria_de(modo: ModoFalhaMAST) -> CategoriaFalhaMAST` — Macro-categoria MAST à qual o modo pertence, sem consulta a texto.

## `core/models.py`

Modelos imutáveis do Grafo, Nós, Arestas e Metadados Temporais.

### `ArestaGrafo`

*DTO imutável* — Representação imutável de uma aresta direcionada e tipada.

**Campos:** `id: str`, `origem_id: str`, `destino_id: str`, `tipo: TipoAresta`, `metadados: MetadadosTemporais`

### `GrafoEstado`

*DTO imutável* — Estado integral imutável da projeção do grafo em memória.

**Campos:** `nos: Mapping[str, NoGrafo]`, `arestas: Mapping[str, ArestaGrafo]`, `versao_log: int`

- `contem_no(id_no: str) -> bool` — Verifica existência de um nó por ID.
- `contem_aresta(id_aresta: str) -> bool` — Verifica existência de uma aresta por ID.
- `serializar_para_json() -> str` — Serialização determinística ordenada por chaves para asserção de paridade.

### `MetadadosTemporais`

*DTO imutável* — Tempo de transação do nó: quando o log o registrou e quando o tocou por último.

**Campos:** `criado_em: str`, `atualizado_em: str | None`

- `com_atualizacao(momento: str) -> 'MetadadosTemporais'` — Registra quando o nó foi alterado, sem mexer em quando ele nasceu.
- `agora() -> 'MetadadosTemporais'` — Cria metadados temporais com timestamp UTC atual.

### `NoGrafo`

*DTO imutável* — Representação imutável de um nó do grafo de conhecimento.

**Campos:** `id: str`, `tipo: TipoNo`, `rotulo: str`, `propriedades: Mapping[str, Any]`, `metadados: MetadadosTemporais`, `proveniencia: ProvenienciaNo`, `ordem: OrdemNoLog`

- `obter_propriedade(chave: str, padrao: Any) -> Any` — Obtém o valor de uma propriedade com valor de fallback.
- `com_propriedades(novas_propriedades: Mapping[str, Any]) -> 'NoGrafo'` — Retorna uma nova instância com propriedades mescladas de forma imutável.
- `tocado_em(momento: str, seq: int) -> 'NoGrafo'` — Nova instância marcando quando e em que ponto do log o nó foi alterado.

### `OrdemNoLog`

*DTO imutável* — Onde o nó nasceu e onde foi tocado por último na ordem total do log.

**Campos:** `seq_criacao: int`, `seq_atualizacao: int`

- `foi_alterado() -> bool` `[property]` — Indica que o nó recebeu ao menos uma escrita depois da que o criou.
- `com_atualizacao(seq: int) -> 'OrdemNoLog'` — Marca a posição do último toque, preservando a de nascimento.

### `ProvenienciaNo`

*DTO imutável* — Quem escreveu o nó, sob qual papel e por qual origem.

**Campos:** `autor: str`, `papel: str`, `origem: str`, `atualizado_por: str`

- `eh_de_agente() -> bool` `[property]` — Indica conteúdo que não passou pela mão do humano ao ser criado.
- `descrever() -> str` — Assinatura curta para a linha da vista materializada.
- `com_atualizacao(autor: str) -> 'ProvenienciaNo'` — Registra quem tocou o nó por último, preservando quem o criou.

## `core/modo_do_projeto.py`

O modo de um Projeto e a conversão da governança antiga para ele.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `MODO_SUPERVISIONADO` | `str` | `'supervisionado'` |
| `MODO_AUTONOMO` | `str` | `'autonomo'` |
| `MODOS` | `tuple[str, ...]` | `(MODO_SUPERVISIONADO, MODO_AUTONOMO)` |
| `PROPRIEDADE_MODO_DO_PROJETO` | `str` | `'modo'` |
| `ID_DO_NO_GLOBAL_ANTIGO` | `str` | `'governanca-global'` |
| `PROPRIEDADE_GOVERNANCA_ANTIGA` | `str` | `'governanca'` |
| `CHAVE_DO_PRESET` | `str` | `'preset'` |
| `PRESET_QUE_VIRA_AUTONOMO` | `str` | `'arbitragem_maxima'` |
| `PRESET_QUE_HERDA` | `str` | `'herdar'` |
| `ORIGEM_DO_PEDIDO` | `str` | `'--modo'` |
| `ORIGEM_PADRAO` | `str` | `'padrao'` |
| `PREFIXO_DA_CONVERSAO` | `str` | `'convertido de '` |

### `ModoEscolhido`

*DTO imutável* — O modo que o laço usa e de onde ele veio, como fica gravado no Goal.

**Campos:** `modo: str`, `origem: str`

### Funções do módulo

- `validar_modo_do_projeto(valor: Any) -> list[str]` — Os problemas de um `modo` de Projeto; vazio quando é um dos dois.
- `escolher_modo(pedido: str | None, projeto: Mapping[str, Any] | None, no_global: Mapping[str, Any] | None) -> ModoEscolhido` — O modo do Goal novo: o `--modo` do pedido, o `modo` do Projeto, a conversão ou o padrão, nesta ordem.
- `converter_governanca(no_global: Mapping[str, Any] | None, projeto: Mapping[str, Any] | None) -> ModoEscolhido` — O modo equivalente à governança antiga, com a origem dita; `supervisionado` e `padrao` quando ela não diz preset.

## `core/ontologia.py`

Versão declarada do vocabulário da ontologia e a impressão digital que a checa.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `VERSAO_ONTOLOGIA` | `str` | `'2.0.0'` |
| `TIPOS_DA_ESCRITA` | `frozenset[TipoNo]` | `frozenset({TipoNo.PROJETO, TipoNo.GOAL, TipoNo.CRITERIO, TipoNo.DECISIO…` |
| `TIPOS_LEGADOS` | `frozenset[TipoNo]` | `frozenset(TipoNo) - TIPOS_DA_ESCRITA` |
| `USO_NO_LUGAR_DO_LEGADO` | `Mapping[TipoNo, str]` | `{TipoNo.SETOR: "o Projeto do repositorio, e a Sessao pende dele por 'co…` |
| `ARESTAS_DE_CONTENCAO` | `frozenset[TipoAresta]` | `frozenset({TipoAresta.CONTEM, TipoAresta.PRODUZ, TipoAresta.DECOMPOE})` |
| `VERSAO_ONTOLOGIA_DESCONHECIDA` | `str` | `'0'` |
| `TAMANHO_DA_ASSINATURA` | `int` | `12` |
| `ASSINATURA_DECLARADA` | `str` | `'2ab238f00215'` |

### Funções do módulo

- `calcular_assinatura_da_ontologia() -> str` — Impressão digital do vocabulário: muda quando um termo entra, sai ou muda.

## `core/orquestracao.py`

Propriedades que a orquestração grava na Task, no Goal, na Evidence de revisão e na Decision de aceite.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `CAMPO_MODELO` | `str` | `'modelo'` |
| `CAMPO_MOTIVO_DO_MODELO` | `str` | `'motivo_modelo'` |
| `CAMPO_ARQUIVOS_ALVO` | `str` | `'arquivos_alvo'` |
| `CAMPO_CORRIGE` | `str` | `'corrige'` |
| `CAMPO_CRITERIO_PRONTO` | `str` | `'criterio_pronto'` |
| `CAMPO_TRILHA` | `str` | `'trilha'` |
| `TRILHA_LEVE` | `str` | `'leve'` |
| `TRILHA_COMPLETA` | `str` | `'completa'` |
| `TRILHAS` | `frozenset[str]` | `frozenset({TRILHA_LEVE, TRILHA_COMPLETA})` |
| `CAMPO_ENTREGA` | `str` | `'entrega'` |
| `ENTREGA_ARTEFATO` | `str` | `'artefato'` |
| `ENTREGA_ACAO_EXTERNA` | `str` | `'acao_externa'` |
| `ENTREGAS` | `frozenset[str]` | `frozenset({ENTREGA_ARTEFATO, ENTREGA_ACAO_EXTERNA})` |
| `CAMPO_CONFIGURACAO` | `str` | `'configuracao'` |
| `CAMPO_ARQUIVOS` | `str` | `'arquivos'` |
| `CAMPO_VEREDITO` | `str` | `'veredito'` |
| `VEREDITO_APROVADO` | `str` | `'aprovado'` |
| `VEREDITO_REJEITADO` | `str` | `'rejeitado'` |
| `CAMPO_TRIAGEM` | `str` | `'triagem'` |
| `TRIAGEM_FORA_DA_TRILHA` | `str` | `'fora_da_trilha'` |
| `CAMPO_ACAO` | `str` | `'acao'` |
| `ACAO_ACEITE_APOS_REPROVACAO` | `str` | `'aceite_apos_reprovacao'` |
| `ACAO_DE_CONDENSAR` | `str` | `'condensar_sessao'` |
| `ACAO_DE_CONSOLIDAR` | `str` | `'consolidar_aprendizados'` |
| `ACOES_ABERTAS_PELO_GRAFO` | `frozenset[str]` | `frozenset({ACAO_DE_CONDENSAR, ACAO_DE_CONSOLIDAR})` |

### Funções do módulo

- `ler_textos(valor: object) -> tuple[str, ...]` — Lista de textos não vazios, sem repetição e na ordem dada; um texto solto vira lista de um.
- `ler_texto(propriedades: Mapping[str, Any], chave: str) -> str` — O valor textual da propriedade, sem espaços nas pontas; vazio quando ausente.

## `core/repositorio.py`

Onde um caminho mora: a raiz do repositório git, a chave que a identifica e o nome da pasta.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `MARCADOR_DO_GIT` | `str` | `'.git'` |
| `PREFIXO_DO_GITDIR` | `str` | `'gitdir:'` |
| `PASTA_DE_WORKTREES` | `str` | `'worktrees'` |
| `NOME_DE_PROJETO_RESERVA` | `str` | `'projeto'` |
| `CAMPO_REPOSITORIO` | `str` | `'repositorio'` |
| `SLUG_RESERVA` | `str` | `'projeto'` |
| `_NAO_ALFANUMERICO` | `re.Pattern[str]` | `re.compile('[^a-z0-9]+')` |

### Funções do módulo

- `localizar_raiz_do_repositorio(caminho: Path) -> Path` — A raiz do repositório que contém o caminho; sem git, o próprio caminho.
- `nome_da_raiz(raiz: Path) -> str` — O nome da pasta da raiz, que é o nome natural do projeto.
- `texto_da_raiz(raiz: Path) -> str` — A raiz como se grava: absoluta, com barras para a frente e o acento composto.
- `chave_do_caminho(caminho: Path | str) -> str` — A chave que iguala dois caminhos que dizem o mesmo lugar.
- `gerar_slug(texto: str) -> str` — Identificador estável a partir de um nome: minúsculas e hífens, sem acento nem espaço.

## `core/types.py`

Definições de enumerações e tipos de valor base para a ontologia do Graphow.

### `NivelAutonomiaProjeto` (str, Enum)

*serviço* — Níveis de permissividade e autonomia concedidos a agentes no escopo do projeto.

### `OrigemEvento` (str, Enum)

*serviço* — Origem do disparo de mutações no log.

### `PapelAutor` (str, Enum)

*serviço* — Papéis de autoria com contratos específicos de permissão de escrita.

### `StatusExecucao` (str, Enum)

*serviço* — Estados do ciclo de vida de execução de um agente (Run).

### `StatusQuestion` (str, Enum)

*serviço* — Estados de resolução de uma dúvida/questão.

### `StatusSessao` (str, Enum)

*serviço* — Estados de uma Sessao: aberta ao trabalho ou encerrada.

### `StatusTask` (str, Enum)

*serviço* — Estados do ciclo de vida de um nó Task.

### `TipoAresta` (str, Enum)

*serviço* — Tipos de arestas tipadas da ontologia.

### `TipoNo` (str, Enum)

*serviço* — Tipos de nós suportados pela ontologia de duas camadas.

