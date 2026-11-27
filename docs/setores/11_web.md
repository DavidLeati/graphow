# Setor 11 — Canvas e API REST

> Documento gerado a partir do código por `graphow docs-gerar`.
> Não edite à mão: a próxima geração sobrescreve. Para mudar o texto de missão
> da ala, edite `DEFINICOES_DE_SETOR` em `src/graphow/documentacao/setores.py`.

**Pacote:** `graphow.web`

Servidor HTTP, controladores REST por área e o canal de tempo real que leva cada commit ao canvas. Inclui a aba Configurações (governança global e por projeto, auditoria do árbitro) e as rotas que a servem, com o catálogo de gestos e presets lido da própria política.

## Inventário

31 módulos · 3810 linhas · 60 classes

| Módulo | Linhas | Papel |
| :--- | ---: | :--- |
| [`web/catalogo_governanca.py`](#webcatalogogovernanca) | 129 | O catálogo de governança publicado para a interface: gestos, valores aceitos e presets. |
| [`web/colapso_visual.py`](#webcolapsovisual) | 162 | Recorte do canvas no servidor: colapso em super-nós, escopo ativo e gargalos. |
| [`web/composicao.py`](#webcomposicao) | 24 | Raiz de composição do servidor web: quem escuta os commits do kernel. |
| [`web/conversao_requisicoes.py`](#webconversaorequisicoes) | 217 | Conversão pura de payloads JSON da interface nos DTOs de requisição. |
| [`web/desconexao_cliente.py`](#webdesconexaocliente) | 12 | Distinção entre o cliente HTTP ter ido embora e o servidor ter falhado. |
| [`web/dto.py`](#webdto) | 350 | Objetos de Transferência de Dados (DTOs) imutáveis para a interface Web do Graphow. |
| [`web/guarda_http.py`](#webguardahttp) | 91 | Guarda das requisições do canvas: de onde vêm, e se podem escrever como o humano. |
| [`web/identidade_web.py`](#webidentidadeweb) | 71 | Identidade da sessão web, fixada no servidor e nunca lida do corpo da requisição. |
| [`web/manipulador_base.py`](#webmanipuladorbase) | 55 | Base dos manipuladores HTTP do canvas: a guarda na entrada e o JSON de ida e volta. |
| [`web/mapeamento_escopo.py`](#webmapeamentoescopo) | 89 | Mapeamento de cada nó do grafo à Sessão, ao Setor e ao Projeto que o contêm. |
| [`web/memoria_do_projeto.py`](#webmemoriadoprojeto) | 91 | O recorte da tela de Memória por Projeto: o que é dele, o que é trabalho e o que está pendente. |
| [`web/observador_sse.py`](#webobservadorsse) | 24 | Adaptador que publica no canal SSE os eventos aceitos pelo kernel. |
| [`web/ontologia_publica.py`](#webontologiapublica) | 44 | Vocabulário da ontologia publicado para a interface, lido das tabelas do kernel. |
| [`web/rest_busca_controller.py`](#webrestbuscacontroller) | 119 | Controlador REST da busca textual da interface, na mesma ordem que o agente vê. |
| [`web/rest_canvas_controller.py`](#webrestcanvascontroller) | 396 | Controlador REST especializado para operações de leitura e mutação visual do Canvas. |
| [`web/rest_fork_controller.py`](#webrestforkcontroller) | 80 | Controlador REST especializado na gestão de ramos, criação de Forks e Diff estrutural. |
| [`web/rest_governanca_controller.py`](#webrestgovernancacontroller) | 205 | Controlador REST da governança: o que a tela de configurações lê e o que o humano grava nela. |
| [`web/rest_lineage_controller.py`](#webrestlineagecontroller) | 37 | Controlador REST especializado no rastreamento de linhagem causal e proveniência. |
| [`web/rest_memoria_controller.py`](#webrestmemoriacontroller) | 267 | Controlador REST da memória: o que o canvas mostra dela e o que o humano faz com ela. |
| [`web/rest_modo_controller.py`](#webrestmodocontroller) | 127 | Controlador REST do modo: o que a aba de configurações lê e o que o humano grava nela. |
| [`web/rest_simulation_controller.py`](#webrestsimulationcontroller) | 57 | Controlador REST especializado na simulação de orçamentos de tokens e visualização de contexto. |
| [`web/rest_timeline_controller.py`](#webresttimelinecontroller) | 76 | Controlador REST especializado na Timeline de eventos bitemporais e Replay Temporal. |
| [`web/rotas_governanca.py`](#webrotasgovernanca) | 122 | As rotas HTTP da governança, fora do roteador para ele continuar do tamanho de um roteador. |
| [`web/rotas_memoria.py`](#webrotasmemoria) | 62 | As rotas HTTP da memória, fora do roteador para ele continuar do tamanho de um roteador. |
| [`web/rotas_modo.py`](#webrotasmodo) | 80 | As rotas HTTP do modo, fora do roteador para ele continuar do tamanho de um roteador. |
| [`web/rotas_rastro.py`](#webrotasrastro) | 93 | A rota GET /api/rastro: o rastro dos critérios de um Goal, o mesmo dado do `graphow orquestrar --rastro`. |
| [`web/server.py`](#webserver) | 390 | Servidor HTTP integrado e despachante de rotas REST, SSE e Assets da interface do Graphow. |
| [`web/sse_controller.py`](#webssecontroller) | 123 | Controlador de Server-Sent Events para transmissão de eventos em tempo real para a UI. |
| [`web/static_assets_provider.py`](#webstaticassetsprovider) | 61 | Provedor seguro de arquivos estáticos para a Single-Page Application do Graphow. |
| [`web/vigia_do_log.py`](#webvigiadolog) | 129 | Vigia que leva ao canal SSE os eventos escritos por outros processos. |

## `web/catalogo_governanca.py`

O catálogo de governança publicado para a interface: gestos, valores aceitos e presets.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `MAIOR_DOMINIO_EM_LISTA` | `int` | `10` |
| `DESCRICOES_DOS_GESTOS` | `Mapping[Gesto, str]` | `MappingProxyType({Gesto.RESPONDER_QUESTAO: 'Responder ou descartar uma …` |
| `DESCRICOES_DOS_PRESETS` | `Mapping[str, str]` | `MappingProxyType({PresetGovernanca.GOVERNANCA_MAXIMA.value: 'Todos os g…` |
| `DESCRICOES_DA_OPERACAO` | `Mapping[str, str]` | `MappingProxyType({CAMPO_GRAVACAO_DO_GERENTE: 'Quando o gerente grava a …` |

### Funções do módulo

- `montar_catalogo_de_governanca() -> dict[str, Any]` — Gestos com os valores aceitos, presets com os valores fixos e o vocabulário operacional.

## `web/colapso_visual.py`

Recorte do canvas no servidor: colapso em super-nós, escopo ativo e gargalos.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `CAMADAS_POR_NIVEL` | `Mapping[str, tuple[TipoNo, ...]]` | `{'projeto': (TipoNo.PROJETO,), 'setor': (TipoNo.PROJETO, TipoNo.SETOR),…` |
| `NIVEIS_ACEITOS` | `tuple[str, ...]` | `tuple(CAMADAS_POR_NIVEL)` |

### `OpcoesDeRecorteVisual`

*DTO imutável* — Os três recortes que a tela pode pedir, combináveis entre si.

**Campos:** `colapsar_em: str`, `escopo_ativo: bool`, `raio: int`, `caminho_critico: bool`

- `nivel_de_colapso() -> str` `[property]` — Nível saneado, ou vazio quando o pedido não nomeia um nível conhecido.
- `pede_algum_recorte() -> bool` `[property]` — Indica se há qualquer filtro a aplicar sobre o grafo completo.

### `RecortadorVisual`

*serviço* — Aplica os recortes pedidos e devolve os identificadores que sobrevivem.

- `selecionar(opcoes: OpcoesDeRecorteVisual) -> SelecaoVisual` — Interseca os recortes pedidos sobre o conjunto de nós do grafo.

### `SelecaoVisual`

*DTO imutável* — Quais nós a tela deve receber, e a explicação do que ficou de fora.

**Campos:** `ids: frozenset[str]`, `total_no_grafo: int`, `filtros_aplicados: tuple[str, ...]`, `nos_orfaos: tuple[str, ...]`, `detalhes: Mapping[str, Any]`

- `total_oculto() -> int` `[property]` — Quantos nós do grafo não vão para a tela neste recorte.
- `em_dicionario() -> dict[str, Any]` — Bloco `recorte` da resposta, para a interface explicar o que escondeu.

## `web/composicao.py`

Raiz de composição do servidor web: quem escuta os commits do kernel.

### Funções do módulo

- `montar_tempo_real(kernel: WriteKernel, controlador_sse: SSEWebController) -> None` — Liga o canal de tempo real ao gancho pós-commit do kernel.
- `montar_vigia_do_log(kernel: WriteKernel, controlador_sse: SSEWebController) -> VigiaDoLogExterno` — Cria o vigia que publica no canvas o que outros processos escreveram no log.

## `web/conversao_requisicoes.py`

Conversão pura de payloads JSON da interface nos DTOs de requisição.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `RAMO_PADRAO` | `str` | `'main'` |
| `CAMPOS_DE_POSICAO` | `frozenset[str]` | `frozenset({'id_no', 'x', 'y'})` |
| `LIMITE_PADRAO_DA_BUSCA_WEB` | `int` | `20` |

### Funções do módulo

- `extrair_ramo(payload: Mapping[str, Any]) -> str` — Lê o ramo alvo do corpo, com o ramo principal como padrão.
- `converter_novo_no(payload: Mapping[str, Any]) -> RequisicaoNovoNo` — Monta o pedido de criação de nó a partir do corpo recebido.
- `converter_nova_aresta(payload: Mapping[str, Any]) -> RequisicaoNovaAresta` — Monta o pedido de criação de aresta tipada.
- `converter_edicao_no(payload: Mapping[str, Any]) -> RequisicaoEdicaoNo` — Monta o pedido de edição de rótulo e propriedades de um nó.
- `converter_criar_fork(payload: Mapping[str, Any]) -> RequisicaoCriarFork` — Monta o pedido de bifurcação a partir de um ponto de corte.
- `converter_simular_vista(payload: Mapping[str, Any]) -> RequisicaoSimularVista` — Monta o pedido do simulador de orçamento, onde o papel é uma pergunta.
- `converter_exclusao_lote(payload: Mapping[str, Any]) -> RequisicaoExclusaoLote` — Monta o pedido de exclusão atômica de vários elementos.
- `converter_exclusao_projeto(payload: Mapping[str, Any]) -> RequisicaoExclusaoProjeto` — Monta o pedido de exclusão em cascata de um projeto.
- `converter_salvar_layout(payload: Mapping[str, Any]) -> RequisicaoSalvarLayout` — Monta o pedido de persistência do arranjo visual do canvas.
- `converter_posicoes(posicoes_brutas: Any) -> tuple[PosicaoNoCanvas, ...]` — Converte a lista recebida do canvas em coordenadas tipadas.
- `converter_opcoes_de_recorte(params: Mapping[str, Any]) -> OpcoesDeRecorteVisual` — Lê da query os três recortes visuais do canvas.
- `converter_busca(params: Mapping[str, Any]) -> RequisicaoBusca` — Lê da query o termo, os tipos separados por vírgula e o limite da busca.
- `serializar_canvas(dados: DadosCanvasVisual) -> dict[str, Any]` — Converte o DTO do canvas no dicionário que a interface consome.
- `converter_registro_de_aprendizado(payload: Mapping[str, Any]) -> RequisicaoRegistroDeAprendizado` — Monta o registro de um aprendizado: origens sem vazios nem repetição, na ordem declarada.
- `converter_promocao_de_aprendizado(payload: Mapping[str, Any]) -> RequisicaoPromocaoDeAprendizado` — Monta a promoção: um contêiner alvo, a marca global, ou os dois.
- `serializar_memoria(resposta: RespostaMemoriaWeb) -> dict[str, Any]` — Converte a resposta do painel de memória, com os nós citados, em dicionário.

## `web/desconexao_cliente.py`

Distinção entre o cliente HTTP ter ido embora e o servidor ter falhado.

### Funções do módulo

- `eh_desconexao_do_cliente(erro: BaseException | None) -> bool` — Indica se a exceção é o cliente tendo ido embora, e não uma falha do servidor.

## `web/dto.py`

Objetos de Transferência de Dados (DTOs) imutáveis para a interface Web do Graphow.

### `AlcanceLotadoWeb`

*DTO imutável* — Um alcance acima do limite de vigentes: o Projeto (ou o global), o rótulo e quantos vigentes ele tem.

**Campos:** `id: str`, `rotulo: str`, `total: int`, `vigentes: Sequence[str]`

### `AprendizadoWeb`

*DTO imutável* — Um Aprendizado como o painel de memória o mostra: afirmação, origem, alcance e marcas.

**Campos:** `id: str`, `afirmacao: str`, `como_aplicar: str`, `sessao_id: str | None`, `alcances: Sequence[str]`, `origens: Sequence[NoCitadoWeb]`, `contradicoes: Sequence[NoCitadoWeb]`, `substituto: str | None`, `valido_ate: str`, `promovido: bool`, `vigente: bool`, `autor: str`, `papel: str`, `seq_criacao: int`, `promovido_por: str`, `promovido_por_papel: str`, `projetos: Sequence[str]`, `alcances_efetivos: Sequence[str]`, `promovido_na_sessao: str`

### `DadosArestaVisual`

*DTO imutável* — DTO imutável para representação de uma aresta no Canvas.

**Campos:** `id: str`, `origem_id: str`, `destino_id: str`, `tipo: str`, `propriedades: Mapping[str, Any]`

### `DadosCanvasVisual`

*DTO imutável* — DTO imutável contendo o estado do Canvas para renderização.

**Campos:** `ramo_id: str`, `versao_log: int`, `total_nos: int`, `total_arestas: int`, `nos: Sequence[DadosNoVisual]`, `arestas: Sequence[DadosArestaVisual]`, `recorte: Mapping[str, Any]`, `total_por_ambito: Mapping[str, int]`

### `DadosNoVisual`

*DTO imutável* — DTO imutável para representação de um nó no Canvas.

**Campos:** `id: str`, `tipo: str`, `rotulo: str`, `propriedades: Mapping[str, Any]`, `esta_bloqueado: bool`, `sessao_id: str | None`, `criado_em: str`, `atualizado_em: str | None`, `seq_criacao: int`, `seq_atualizacao: int`, `resumo: Mapping[str, Any] | None`, `ambito: str`, `conferencia: Mapping[str, Any] | None`

### `NoCitadoWeb`

*DTO imutável* — Um nó que a memória cita: a origem de um aprendizado ou a evidência que o contradiz.

**Campos:** `id: str`, `tipo: str`, `rotulo: str`, `seq: int`

### `PendenciasDeMemoriaWeb`

*DTO imutável* — O que a memória pede, calculado do estado: sessões por condensar, alcances por consolidar e aprendizados por promover.

**Campos:** `sessoes_por_condensar: Sequence[str]`, `alcances_por_consolidar: Sequence[AlcanceLotadoWeb]`, `aprendizados_por_promover: Sequence[str]`

### `PosicaoNoCanvas`

*DTO imutável* — Coordenada imutável de um nó na superfície do canvas.

**Campos:** `id_no: str`, `x: int`, `y: int`

### `RequisicaoBusca`

*DTO imutável* — DTO imutável de entrada da busca textual feita pela interface.

**Campos:** `termo: str`, `tipos: tuple[str, ...]`, `limite: int`, `ramo_id: str`

### `RequisicaoCriarFork`

*DTO imutável* — DTO imutável de entrada para criação de novo ramo a partir do log.

**Campos:** `novo_ramo: str`, `ramo_origem: str`, `evento_id_ponto_corte: str | None`

### `RequisicaoEdicaoNo`

*DTO imutável* — DTO imutável de entrada para modificação de atributos de um nó.

**Campos:** `id_no: str`, `novas_propriedades: Mapping[str, Any]`, `novo_rotulo: str | None`, `ramo_id: str`

### `RequisicaoExclusaoLote`

*DTO imutável* — DTO imutável de entrada para exclusão em lote de nós e arestas.

**Campos:** `ids_nos: Sequence[str]`, `ids_arestas: Sequence[str]`, `ramo_id: str`

### `RequisicaoExclusaoProjeto`

*DTO imutável* — DTO imutável de entrada para exclusão em cascata de um projeto inteiro.

**Campos:** `id_projeto: str`, `ramo_id: str`

### `RequisicaoGovernanca`

*DTO imutável* — DTO imutável de entrada da escrita de governança, global ou de um Projeto.

**Campos:** `preset: Any`, `personalizada: Any`, `operacao: Any`, `ramo_id: str`

### `RequisicaoModo`

*DTO imutável* — DTO imutável de entrada da escrita do modo de um Projeto.

**Campos:** `modo: Any`, `ramo_id: str`

### `RequisicaoNovaAresta`

*DTO imutável* — DTO imutável de entrada para criação de nova aresta via interface.

**Campos:** `origem_id: str`, `destino_id: str`, `tipo: str`, `id_aresta: str | None`, `propriedades: Mapping[str, Any]`, `ramo_id: str`

### `RequisicaoNovoNo`

*DTO imutável* — DTO imutável de entrada para criação de novo nó via interface.

**Campos:** `tipo: str`, `rotulo: str`, `id_no: str | None`, `sessao_id: str | None`, `propriedades: Mapping[str, Any]`, `ramo_id: str`, `contido_em: str | None`, `deriva_de: tuple[str, ...]`

### `RequisicaoPromocaoDeAprendizado`

*DTO imutável* — DTO imutável de entrada da promoção: alcance por contêiner, ou global.

**Campos:** `id_aprendizado: str`, `id_alvo: str`, `eh_global: bool`, `ramo_id: str`

### `RequisicaoRegistroDeAprendizado`

*DTO imutável* — DTO imutável de entrada do registro de um Aprendizado pela interface.

**Campos:** `afirmacao: str`, `id_sessao: str`, `origens: Sequence[str]`, `como_aplicar: str`, `id_aprendizado: str | None`, `ramo_id: str`

### `RequisicaoSalvarLayout`

*DTO imutável* — DTO imutável de entrada para persistir o arranjo visual do grafo.

**Campos:** `posicoes: tuple[PosicaoNoCanvas, ...]`, `ramo_id: str`

### `RequisicaoSimularVista`

*DTO imutável* — DTO imutável de entrada para simulação de orçamentos de tokens.

**Campos:** `id_alvo: str`, `papel: str`, `orcamento_tokens: int`, `ramo_id: str`

### `RespostaHttpWeb`

*DTO imutável* — Corpo e status HTTP de uma resposta que o controlador decide por inteiro.

**Campos:** `corpo: Mapping[str, Any]`, `status: HTTPStatus`

### `RespostaMemoriaWeb`

*DTO imutável* — DTO imutável de saída do painel de memória: os aprendizados e as sessões do ramo, ou do Projeto pedido.

**Campos:** `ramo_id: str`, `versao_log: int`, `aprendizados: Sequence[AprendizadoWeb]`, `sessoes: Sequence[SessaoDeMemoriaWeb]`, `sucesso: bool`, `projeto_id: str`, `sessoes_so_com_telemetria: int`, `pendencias: PendenciasDeMemoriaWeb`, `mensagem: str`

### `RespostaReciboWeb`

*DTO imutável* — DTO imutável de saída contendo recibo padronizado de mutação.

**Campos:** `sucesso: bool`, `mensagem: str`, `versao_log: int`, `eventos_gerados: Sequence[str]`, `diagnostico_mast: str | None`, `modo_de_falha: str | None`

### `SessaoDeMemoriaWeb`

*DTO imutável* — Uma Sessão vista pela memória: status, fechamento e o estado da condensação.

**Campos:** `id: str`, `rotulo: str`, `status: str`, `resumo: str`, `setor_id: str | None`, `fechamento: Sequence[str]`, `condensacao: str`, `id_condensacao: str | None`, `seq_criacao: int`

## `web/guarda_http.py`

Guarda das requisições do canvas: de onde vêm, e se podem escrever como o humano.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `CABECALHO_DO_TOKEN` | `str` | `'X-Graphow-Token'` |
| `METODOS_DE_ESCRITA` | `frozenset[str]` | `frozenset({'POST', 'PUT', 'DELETE'})` |
| `HOSTS_DE_LOOPBACK` | `frozenset[str]` | `frozenset({'127.0.0.1', 'localhost', '::1'})` |
| `HOSTS_DE_TODAS_AS_INTERFACES` | `frozenset[str]` | `frozenset({'0.0.0.0', '::', ''})` |
| `TIPO_JSON` | `str` | `'application/json'` |

### `GuardaHTTP`

*DTO imutável* — Confere Host, Origin e, na escrita, o token e o tipo do corpo.

**Campos:** `hosts_aceitos: frozenset[str]`, `aceita_qualquer_host: bool`, `token: str`

- `para_o_host(host: str) -> 'GuardaHTTP'` — A guarda do servidor aberto nesse host, com um token novo.
- `avaliar(metodo: str, cabecalhos: Mapping[str, str]) -> RecusaDaGuarda | None` — Devolve a recusa da requisição, ou None quando ela pode seguir.

### `RecusaDaGuarda`

*DTO imutável* — Por que a requisição não passou, com o status que a resposta leva.

**Campos:** `status: HTTPStatus`, `mensagem: str`

## `web/identidade_web.py`

Identidade da sessão web, fixada no servidor e nunca lida do corpo da requisição.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `AUTOR_PADRAO_DA_INTERFACE` | `str` | `'humano-ui'` |
| `CAMPOS_DE_IDENTIDADE_RECUSADOS` | `frozenset[str]` | `frozenset({'papel', 'autor'})` |

### `IdentidadeSessaoWeb`

*DTO imutável* — Autor e papel de toda escrita vinda do canvas nesta execução do servidor.

**Campos:** `autor: str`, `papel: PapelAutor`

- `do_usuario_local() -> 'IdentidadeSessaoWeb'` — Identifica quem abriu o servidor, caindo no autor genérico se não der.
- `papel_textual() -> str` `[property]` — Papel em texto, como os controladores REST o consomem.

### Funções do módulo

- `detectar_identidade_declarada(payload: Mapping[str, Any]) -> tuple[str, ...]` — Lista os campos de identidade que a requisição tentou declarar.
- `montar_recusa_de_identidade(campos: tuple[str, ...], identidade: IdentidadeSessaoWeb) -> dict[str, Any]` — Recusa explícita, no mesmo espírito da mensagem do servidor MCP.

## `web/manipulador_base.py`

Base dos manipuladores HTTP do canvas: a guarda na entrada e o JSON de ida e volta.

### `ManipuladorProtegido` (BaseHTTPRequestHandler)

*serviço* — Manipulador que só despacha a requisição que a guarda do servidor aprova.

- `parse_request() -> bool` — Lê a requisição e a submete à guarda antes de despachá-la.
- `log_message(format: str) -> None` — Silencia logs padrões do BaseHTTPRequestHandler para não poluir terminal.

## `web/mapeamento_escopo.py`

Mapeamento de cada nó do grafo à Sessão, ao Setor e ao Projeto que o contêm.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `ARESTAS_QUE_PROPAGAM_PROJETO` | `frozenset[TipoAresta]` | `frozenset({TipoAresta.CONTEM, TipoAresta.PRODUZ})` |

### `MapeadorEscopo`

*serviço* — Consultas puras que associam nós aos contêineres de navegação.

- `mapear_sessoes(view: GrafoView) -> Mapping[str, str]` — Associa cada nó de trabalho à Sessão que o produziu.
- `mapear_projetos(view: GrafoView) -> Mapping[str, str]` — Propaga a filiação a projeto por toda a cadeia, até o ponto fixo.
- `mapear_setores(view: GrafoView) -> Mapping[str, str]` — Propaga a filiação a setor pela subárvore de cada Setor, até o ponto fixo.
- `identificar_tasks_bloqueadas(view: GrafoView) -> frozenset[str]` — Coleta as Tasks travadas por alguma Question ainda aberta.
- `coletar_descendentes_do_projeto(id_projeto: str, view: GrafoView) -> tuple[str, ...]` — Lista o projeto e tudo que pende dele, em ordem estável.

## `web/memoria_do_projeto.py`

O recorte da tela de Memória por Projeto: o que é dele, o que é trabalho e o que está pendente.

### `RecorteDaMemoria`

*DTO imutável* — Os aprendizados e as sessões que a tela mostra, e quantas sessões só com telemetria ela escondeu.

**Campos:** `aprendizados: tuple[NoGrafo, ...]`, `sessoes: tuple[NoGrafo, ...]`, `escondidas: int`

### Funções do módulo

- `eh_projeto(id_projeto: str, view: GrafoView) -> bool` — O id nomeia um Projeto presente no grafo.
- `tem_trabalho_registrado(sessao: NoGrafo, view: GrafoView) -> bool` — A sessão produziu algo além do Run e das Tasks antigas de condensar e consolidar.
- `recortar(id_projeto: str, view: GrafoView) -> RecorteDaMemoria` — O ramo inteiro quando não há Projeto, e só o que é do Projeto quando há; sessões com trabalho, salvo pedido.
- `montar_pendencias(id_projeto: str, view: GrafoView) -> PendenciasDeMemoriaWeb` — As pendências do Projeto, ou de todos eles quando não há filtro, sem repetir nenhuma.

## `web/observador_sse.py`

Adaptador que publica no canal SSE os eventos aceitos pelo kernel.

### `ObservadorSSE` (ObservadorCommit)

*serviço* — Entrega ao canal de tempo real cada evento que os portões aprovaram.

- `nome() -> str` `[property]` — Nome identificador do observador.
- `notificar(eventos: Sequence[EventoLog]) -> None` — Publica o lote para todos os assinantes conectados.

## `web/ontologia_publica.py`

Vocabulário da ontologia publicado para a interface, lido das tabelas do kernel.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `STATUS_DO_GOAL` | `tuple[StatusTask, ...]` | `(StatusTask.PENDENTE, StatusTask.EM_ANDAMENTO, StatusTask.CONCLUIDO)` |

### Funções do módulo

- `montar_ontologia_publica() -> dict[str, Any]` — Tipos de nó, pares permitidos de cada aresta e os vocabulários de status.

## `web/rest_busca_controller.py`

Controlador REST da busca textual da interface, na mesma ordem que o agente vê.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `FOLGA_ANTES_DO_TERMO` | `int` | `60` |
| `FOLGA_DEPOIS_DO_TERMO` | `int` | `100` |
| `RETICENCIAS` | `str` | `'…'` |
| `CHAVES_FORA_DO_TRECHO` | `frozenset[str]` | `frozenset({'pos_x', 'pos_y'})` |

### `BuscaWebController`

*serviço* — Busca textual ranqueada sobre o grafo inteiro do ramo.

- `buscar(req: RequisicaoBusca) -> dict[str, Any]` — Ranqueia, corta no limite e diz quantos existem no total.

### Funções do módulo

- `tipos_visiveis(pedidos: tuple[TipoNo, ...]) -> tuple[TipoNo, ...]` — Os tipos que a busca pode devolver: o nó Governanca nunca, nem quando é pedido.
- `converter_tipos_de_no(brutos: Iterable[str]) -> tuple[tuple[TipoNo, ...], tuple[str, ...]]` — Separa os tipos textuais entre membros da ontologia e desconhecidos.
- `extrair_trecho(no: NoGrafo, termo: str) -> dict[str, str] | None` — Primeira propriedade em que o termo aparece, com uma janela de texto em volta.

## `web/rest_canvas_controller.py`

Controlador REST especializado para operações de leitura e mutação visual do Canvas.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `CHAVE_POS_X` | `str` | `'pos_x'` |
| `CHAVE_POS_Y` | `str` | `'pos_y'` |

### `CanvasWebController`

*serviço* — Controlador responsável por gerar a projeção do Canvas e processar mutações de nós/arestas.

- `obter_canvas(ramo_id: str, sessao_id: str | None, projeto_id: str | None) -> DadosCanvasVisual` — Gera a projeção visual do grafo, já recortada pelo que a tela pediu.
- `criar_no(req: RequisicaoNovoNo) -> RespostaReciboWeb` — Processa a criação de um novo nó com vinculação opcional à Sessão ou ao contêiner pai.
- `criar_aresta(req: RequisicaoNovaAresta) -> RespostaReciboWeb` — Processa a criação de uma nova aresta tipada entre dois nós.
- `editar_no(req: RequisicaoEdicaoNo) -> RespostaReciboWeb` — Processa alterações de rótulo e propriedades de um nó existente.
- `remover_elemento(tipo_elemento: str, id_elemento: str, ramo_id: str) -> RespostaReciboWeb` — Remove nó ou aresta gerando o respectivo patch de remoção.
- `remover_lote(req: RequisicaoExclusaoLote) -> RespostaReciboWeb` — Processa a remoção atômica de múltiplos nós e arestas.
- `salvar_layout(req: RequisicaoSalvarLayout) -> RespostaReciboWeb` — Persiste as coordenadas do canvas como propriedades dos nós.
- `remover_projeto_completo(req: RequisicaoExclusaoProjeto) -> RespostaReciboWeb` — Processa a remoção em cascata de um projeto e todos os seus descendentes.

### `ContextoFiltroVisual`

*DTO imutável* — DTO imutável para parâmetros de filtragem e mapeamento visual.

**Campos:** `mapa_sessoes: Mapping[str, str]`, `mapa_projetos: Mapping[str, str]`, `nos_bloqueados: frozenset[str]`, `sessao_id: str | None`, `projeto_id: str | None`, `selecao: SelecaoVisual | None`, `setor_id: str | None`, `mapa_setores: Mapping[str, str]`, `ambito: Ambito | None`, `ambientes_do_hook: frozenset[str]`, `conferencia: LeituraPorGoal | None`

- `foi_recortado(id_no: str) -> bool` — Indica que o recorte visual deixou este nó de fora da tela.
- `fora_do_setor(id_no: str) -> bool` — Indica que a tela abriu um Setor e este nó não pende dele.
- `ambito_de(id_no: str) -> Ambito` — Se o nó mora entre os projetos de trabalho ou nas sessões do hook.
- `fora_do_ambito(id_no: str) -> bool` — Indica que a tela pediu um âmbito e este nó mora no outro.

### `EscopoDoCanvas`

*DTO imutável* — Contêiner de navegação que a tela abriu: nenhum, um Projeto, um Setor ou uma Sessão.

**Campos:** `sessao_id: str | None`, `projeto_id: str | None`, `setor_id: str | None`, `ambito: Ambito | None`

### `MetadadosSubmissao`

*DTO imutável* — DTO imutável para metadados de autoria e justificativa de submissões.

**Campos:** `autor: str`, `papel: str`, `ramo_id: str`, `justificativa: str`

## `web/rest_fork_controller.py`

Controlador REST especializado na gestão de ramos, criação de Forks e Diff estrutural.

### `ForkWebController`

*serviço* — Controlador para bifurcação histórica e comparação visual de ramos.

- `criar_fork(req: RequisicaoCriarFork) -> RespostaReciboWeb` — Cria um novo ramo a partir de um evento de corte especificado.
- `calcular_diff_ramos(ramo_a: str, ramo_b: str) -> dict[str, Any]` — Calcula as discrepâncias estruturais entre dois ramos forkados.
- `listar_ramos() -> list[str]` — Lista todos os ramos existentes no repositório.

## `web/rest_governanca_controller.py`

Controlador REST da governança: o que a tela de configurações lê e o que o humano grava nela.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `LIMITE_PADRAO_DA_AUDITORIA` | `int` | `50` |
| `LIMITE_MAXIMO_DA_AUDITORIA` | `int` | `500` |
| `CAMPOS_DE_ID_TOCADO` | `tuple[str, ...]` | `('id', 'origem_id', 'destino_id')` |
| `MENSAGEM_SEM_CAMPOS` | `str` | `'Informe ao menos um de: preset, personalizada, operacao'` |
| `MENSAGEM_SEM_CAMPOS_GLOBAL` | `str` | `'Informe ao menos um de: preset, personalizada'` |

### `GovernancaWebController`

*serviço* — Lê a governança do ramo para a tela e recebe do humano a configuração, a auditoria e a liberação de posse.

- `obter_global(ramo_id: str) -> RespostaHttpWeb` — Catálogo, configuração global guardada e política global efetiva.
- `obter_projeto(id_projeto: str, ramo_id: str) -> RespostaHttpWeb` — Configuração do Projeto, política efetiva com a origem de cada gesto e propriedades operacionais.
- `gravar_global(req: RequisicaoGovernanca) -> RespostaHttpWeb` — Grava a política global; a personalizada é mesclada na guardada e nunca apagada.
- `gravar_projeto(id_projeto: str, req: RequisicaoGovernanca) -> RespostaHttpWeb` — Grava a política do Projeto e, no mesmo lote, as propriedades operacionais.
- `obter_auditoria(limite: int, ramo_id: str) -> RespostaHttpWeb` — Os eventos que o árbitro escreveu, os mais recentes primeiro, cortados no limite.

## `web/rest_lineage_controller.py`

Controlador REST especializado no rastreamento de linhagem causal e proveniência.

### `LineageWebController`

*serviço* — Controlador para expor trilhas causais do entregável até o objetivo raiz.

- `obter_linhagem(id_no: str, ramo_id: str) -> dict[str, Any]` — Rastreia passos causais e nós intermediários desde o nó alvo até o Goal raiz.

## `web/rest_memoria_controller.py`

Controlador REST da memória: o que o canvas mostra dela e o que o humano faz com ela.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `CONDENSACAO_FEITA` | `str` | `'feita'` |
| `CONDENSACAO_PENDENTE` | `str` | `'pendente'` |
| `CONDENSACAO_NENHUMA` | `str` | `'nenhuma'` |
| `CAMPO_STATUS` | `str` | `'status'` |
| `CAMPO_RESUMO` | `str` | `'resumo'` |
| `PREFIXO_DE_APRENDIZADO` | `str` | `'apr'` |
| `CAMPO_PROMOVIDO_POR` | `str` | `'promovido_por'` |
| `CAMPO_PROMOVIDO_POR_PAPEL` | `str` | `'promovido_por_papel'` |
| `CAMPO_PROMOVIDO_NA_SESSAO` | `str` | `'promovido_na_sessao'` |

### `MemoriaWebController`

*serviço* — Lê a memória do ramo para o painel e recebe do humano o registro e a promoção.

- `obter_memoria(ramo_id: str) -> RespostaMemoriaWeb` — Os aprendizados e as sessões do ramo, ou só os do Projeto, com as pendências calculadas do estado.
- `registrar_aprendizado(req: RequisicaoRegistroDeAprendizado) -> RespostaReciboWeb` — Cria o Aprendizado pendurado na sessão e derivado de cada origem, no mesmo lote.
- `promover_aprendizado(req: RequisicaoPromocaoDeAprendizado) -> RespostaReciboWeb` — Dá alcance ao Aprendizado: `vale_para` um Projeto, ou a marca global; o Setor é legado e é recusado.

### Funções do módulo

- `descrever_aprendizado(no: NoGrafo, view: GrafoView) -> AprendizadoWeb` — A mesma leitura do acervo de notas, mais a sessão de origem e as marcas resolvidas.
- `descrever_sessao(no: NoGrafo, view: GrafoView) -> SessaoDeMemoriaWeb` — A sessão como a memória a vê: status, fechamento do rollup e a condensação.
- `montar_operacoes_de_registro(id_aprendizado: str, req: RequisicaoRegistroDeAprendizado) -> tuple[ItemPatch, ...]` — O nó, o `produz` da sessão e uma aresta `deriva_de` por origem, como o MCP faz.
- `montar_operacoes_de_promocao(req: RequisicaoPromocaoDeAprendizado, ja_promovido: bool) -> tuple[ItemPatch, ...]` — A marca global como propriedade e o alcance por contêiner como aresta.

## `web/rest_modo_controller.py`

Controlador REST do modo: o que a aba de configurações lê e o que o humano grava nela.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `MENSAGEM_SEM_MODO` | `str` | `'Informe o modo: supervisionado ou autonomo'` |
| `MENSAGEM_GRAVADO` | `str` | `'Modo gravado'` |
| `MENSAGEM_NADA_A_GRAVAR` | `str` | `'Nada a gravar'` |

### `ModoWebController`

*serviço* — Lê o modo dos Projetos e dos Goals abertos do ramo para a tela, e grava o modo do Projeto pelo humano.

- `obter(ramo_id: str) -> RespostaHttpWeb` — Cada Projeto com o modo, a origem e os Goals abertos dele, pelo rótulo do Projeto.
- `gravar(id_projeto: str, req: RequisicaoModo) -> RespostaHttpWeb` — Grava `Projeto.modo`; repetir o que o Projeto já declara não escreve nada.

## `web/rest_simulation_controller.py`

Controlador REST especializado na simulação de orçamentos de tokens e visualização de contexto.

### `SimulationWebController`

*serviço* — Controlador para simular a visão materializada consumida por agentes de IA.

- `simular_vista(req: RequisicaoSimularVista) -> dict[str, Any]` — Gera a vista em Markdown e métricas de tokens para o papel e orçamento solicitados.
- `expandir_no(id_no: str, ramo_id: str) -> dict[str, Any]` — Executa a ferramenta expandir_no sob demanda revelando propriedades e arestas.

## `web/rest_timeline_controller.py`

Controlador REST especializado na Timeline de eventos bitemporais e Replay Temporal.

### `TimelineWebController`

*serviço* — Controlador para leitura cronológica do log e reconstrução de estado histórico.

- `obter_eventos(ramo_id: str, autor: str | None, papel: str | None) -> list[dict[str, Any]]` — Recupera lista cronológica de eventos com filtros opcionais por autor e papel.
- `obter_estado_na_versao(versao_alvo: int, ramo_id: str) -> DadosCanvasVisual` — Reconstrói o estado do grafo exatamente como existia na versão de log informada.

## `web/rotas_governanca.py`

As rotas HTTP da governança, fora do roteador para ele continuar do tamanho de um roteador.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `RAMO_PADRAO` | `str` | `'main'` |
| `CAMINHO_GLOBAL` | `str` | `'/api/governanca'` |
| `CAMINHO_GLOBAL_ESCRITA` | `str` | `'/api/governanca/global'` |
| `CAMINHO_AUDITORIA` | `str` | `'/api/governanca/auditoria'` |
| `ROTA_DO_PROJETO` | `re.Pattern[str]` | `re.compile('^/api/projetos/([^/]+)/governanca$')` |
| `CAMPOS_DA_ESCRITA_GLOBAL` | `frozenset[str]` | `frozenset({'preset', 'personalizada', 'ramo_id'})` |
| `CAMPOS_DA_ESCRITA_DO_PROJETO` | `frozenset[str]` | `CAMPOS_DA_ESCRITA_GLOBAL | {'operacao'}` |

### `ManipuladorComGovernanca` (Protocol)

*serviço* — O que estas rotas usam do manipulador HTTP: o servidor, o corpo e as respostas padrão.

**Campos:** `server: Any`

### Funções do módulo

- `tratar_get_governanca(manipulador: ManipuladorComGovernanca, caminho: str, params: Mapping[str, list[str]]) -> bool` — Atende as leituras de governança; False quando o caminho não é de nenhuma delas.
- `tratar_put_governanca(manipulador: ManipuladorComGovernanca, caminho: str) -> bool` — Atende as escritas de configuração; False quando o caminho não é de nenhuma delas.
- `converter_governanca(payload: Mapping[str, Any]) -> RequisicaoGovernanca` — Monta o pedido de escrita de governança a partir do corpo recebido.

## `web/rotas_memoria.py`

As rotas HTTP da memória, fora do roteador para ele continuar do tamanho de um roteador.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `RAMO_PADRAO` | `str` | `'main'` |
| `PEDIDO_DE_TODAS_AS_SESSOES` | `str` | `'todas'` |

### `ManipuladorComMemoria` (Protocol)

*serviço* — O que estas rotas usam do manipulador HTTP: o servidor e as duas respostas padrão.

**Campos:** `server: Any`

### Funções do módulo

- `tratar_get_memoria(manipulador: ManipuladorComMemoria, params: Mapping[str, list[str]]) -> None` — Publica os aprendizados e as sessões do ramo, ou do Projeto pedido, para o painel de memória.
- `tratar_post_aprendizado(manipulador: ManipuladorComMemoria, payload: Mapping[str, Any]) -> None` — Registra um aprendizado sob a identidade fixada no servidor.
- `tratar_post_promocao(manipulador: ManipuladorComMemoria, payload: Mapping[str, Any]) -> None` — Promove um aprendizado: o gesto humano que lhe dá alcance.

## `web/rotas_modo.py`

As rotas HTTP do modo, fora do roteador para ele continuar do tamanho de um roteador.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `CAMINHO_DA_LEITURA` | `str` | `'/api/modos'` |
| `ROTA_DO_PROJETO` | `re.Pattern[str]` | `re.compile('^/api/projetos/([^/]+)/modo$')` |
| `CAMPOS_DA_ESCRITA` | `frozenset[str]` | `frozenset({'modo', 'ramo_id'})` |
| `RAMO_PADRAO` | `str` | `'main'` |

### `ManipuladorComModo` (Protocol)

*serviço* — O que estas rotas usam do manipulador HTTP: o servidor, o corpo e as respostas padrão.

**Campos:** `server: Any`

### Funções do módulo

- `tratar_get_modo(manipulador: ManipuladorComModo, caminho: str, params: Mapping[str, list[str]]) -> bool` — Atende a leitura do modo; False quando o caminho não é dela.
- `tratar_put_modo(manipulador: ManipuladorComModo, caminho: str) -> bool` — Atende a escrita do modo do Projeto; False quando o caminho não é dela.

## `web/rotas_rastro.py`

A rota GET /api/rastro: o rastro dos critérios de um Goal, o mesmo dado do `graphow orquestrar --rastro`.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `RAMO_PADRAO` | `str` | `'main'` |

### `ManipuladorComRastro` (Protocol)

*serviço* — O que esta rota usa do manipulador HTTP: o servidor e a resposta JSON.

**Campos:** `server: Any`

### `RastroWebController`

*serviço* — Lê o rastro dos critérios de um Goal do ramo, com a conferência guardada entre pedidos.

- `ler(id_goal: str, id_criterio: str, ramo_id: str) -> RespostaHttpWeb` — O rastro do Goal (ou só do critério pedido); 400 sem alvo, 404 sem Goal.

### Funções do módulo

- `tratar_get_rastro(manipulador: ManipuladorComRastro, params: Mapping[str, list[str]]) -> None` — Publica o rastro pedido em `goal` ou `criterio`, no ramo de `ramo`.

## `web/server.py`

Servidor HTTP integrado e despachante de rotas REST, SSE e Assets da interface do Graphow.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `LIMITE_CORPO_DESCARTADO` | `int` | `65536` |
| `TEMPO_DRENAGEM_CORPO` | `float` | `0.5` |

### `EnderecoServidor`

*DTO imutável* — Host e porta em que a interface do canvas fica disponível.

**Campos:** `host: str`, `porta: int`

### `GraphowHTTPHandler` (ManipuladorProtegido)

*serviço* — Manipulador de requisições HTTP REST, SSE e arquivos estáticos.

**Campos:** `server: 'GraphowThreadingServer'`

- `parse_request() -> bool` — Lê a requisição e drena o corpo descartado quando a guarda recusa.
- `do_GET() -> None` — Despacha requisições GET para os controladores específicos.
- `do_POST() -> None` — Despacha requisições POST para controladores de mutação, simulação e memória.
- `do_PUT() -> None` — Despacha requisições PUT para edição de nós e persistência de layout.
- `do_DELETE() -> None` — Despacha requisições DELETE para remoção de nós ou arestas.

### `GraphowThreadingServer` (ThreadingHTTPServer)

*serviço* — Servidor HTTP multithread contendo instâncias injetadas dos controladores.

- `handle_error(request: Any, client_address: Any) -> None` — Descarta o ruído da desconexão e deixa passar todo o resto.
- `server_close() -> None` — Encerra a varredura do log antes de fechar os sockets.

### `GraphowWebServer`

*serviço* — Gerenciador de alto nível para inicialização e desligamento do servidor web.

- `iniciar(bloqueante: bool) -> None` — Inicializa o servidor HTTP na porta configurada.
- `parar() -> None` — Encerra o servidor e fecha os sockets.

## `web/sse_controller.py`

Controlador de Server-Sent Events para transmissão de eventos em tempo real para a UI.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `LIMITE_DE_IDS_LEMBRADOS` | `int` | `2000` |
| `LIMITE_DE_EVENTOS_EM_FILA` | `int` | `500` |
| `NOME_EVENTO_ABERTURA` | `str` | `'conexao_aberta'` |
| `NOME_EVENTO_DESCARTE` | `str` | `'assinante_descartado'` |
| `MOTIVO_DO_DESCARTE` | `str` | `'fila cheia: o cliente não acompanhou o ritmo do log'` |

### `SSEWebController`

*serviço* — Gerencia assinantes conectados e distribui eventos formatados para o Canvas via SSE.

- `registrar_assinante() -> queue.Queue[EventoLog]` — Registra um novo ouvinte de eventos em tempo real.
- `remover_assinante(fila: queue.Queue[EventoLog]) -> None` — Remove o ouvinte após desconexão do cliente HTTP.
- `esta_registrado(fila: queue.Queue[EventoLog]) -> bool` — Informa se a fila ainda pertence a um assinante ativo.
- `despachar_evento(evento: EventoLog) -> int` — Envia o evento para todas as filas ativas, uma única vez por identificador.
- `gerar_stream_para_fila(fila: queue.Queue[EventoLog], timeout_segundos: float) -> Iterator[str]` — Gera mensagens SSE com batimento cardíaco até o assinante deixar de existir.

### Funções do módulo

- `montar_mensagem_de_abertura() -> str` — Primeiro bloco do stream, que confirma ao cliente a assinatura aberta.
- `montar_mensagem_de_descarte() -> str` — Bloco SSE final que diz ao cliente por que o stream terminou.

## `web/static_assets_provider.py`

Provedor seguro de arquivos estáticos para a Single-Page Application do Graphow.

### `RecursoEstatico`

*DTO imutável* — Representação imutável de um asset estático lido do disco.

**Campos:** `conteudo: bytes`, `tipo_conteudo: str`, `status_code: int`

### `StaticAssetsProvider`

*serviço* — Localiza, valida segurança de path traversal e serve assets estáticos da interface web.

**Campos:** `MIME_MAPA: dict[str, str]`

- `obter_recurso(caminho_relativo: str) -> RecursoEstatico` — Resolve e carrega o arquivo estático com proteção estrita contra Directory Traversal.

## `web/vigia_do_log.py`

Vigia que leva ao canal SSE os eventos escritos por outros processos.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `INTERVALO_PADRAO_DE_VARREDURA` | `float` | `0.5` |
| `TEMPO_LIMITE_DE_PARADA` | `float` | `2.0` |
| `NOME_DA_THREAD` | `str` | `'graphow-vigia-do-log'` |
| `PREFIXO_DO_AVISO` | `str` | `'AVISO [vigia-do-log]:'` |

### `VigiaDoLogExterno`

*serviço* — Publica no canal de tempo real os eventos que entraram no log sem passar por aqui.

- `esta_ativo() -> bool` `[property]` — Informa se a varredura de segundo plano está em curso.
- `iniciar() -> None` — Adota o log atual como já visto e passa a varrer o delta em segundo plano.
- `parar(timeout_segundos: float) -> None` — Sinaliza a parada e espera a thread de varredura encerrar.
- `adotar_posicao_atual() -> None` — Marca tudo que já existe como visto, para não republicar o passado.
- `varrer() -> int` — Publica tudo que surgiu desde a última passada e devolve quantos eventos foram.

