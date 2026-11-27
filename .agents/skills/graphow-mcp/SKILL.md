---
name: graphow-mcp
description: Protocolo de operação do grafo agêntico bilateral do Graphow via Model Context Protocol (MCP). Use esta skill para escolher o que fazer numa sessão (proximas_tarefas), tomar posse de uma tarefa antes de mexer nela (assumir_tarefa, liberar_tarefa), ler contexto sob orçamento de tokens (ler_vista, expandir_no), propor mutações em JSON Patch RFC 6902 (propor_patch), escalar dúvida ao humano e esperar a resposta (abrir_questao, aguardar_resposta, minhas_questoes) ou pesquisar nós (buscar). Cobre a ontologia formal, os 4 portões de governança (SchemaGate, RoleGate, InvariantGate, WriteKernel), a política de governança que decide quem faz cada gesto antes só do humano e os contratos de papel que o kernel aplica (o servidor abre só com o papel humano; os agentes do graphow orquestrar não usam MCP). Cobre também a memória, que é registrar Evidence e Decision durante o trabalho, destilar Aprendizado antes de terminar (registrar_aprendizado), condensar a sessão encerrada e ler os Aprendizados Aplicáveis. Instale ou atualize com graphow skill-instalar.
---

# Graphow MCP: operação do grafo agêntico

O grafo do Graphow é projeção determinística de um log append-only bitemporal. Você não edita o grafo. Você propõe mutações, e o Kernel de 4 Portões aceita ou recusa o lote inteiro.

## Regras que o kernel aplica

Cada item abaixo é recusa em tempo de execução, não recomendação de estilo.

**1. Só se escreve pelo PatchBoard.** Não abra o SQLite (`graphow.db`) por SQL nem por ferramenta de arquivo. Toda mutação passa pelas ferramentas MCP de ação ou por `propor_patch`; não existe caminho alternativo.

**2. Contexto sob orçamento.** Nunca peça o grafo inteiro. Chame `ler_vista` com `orcamento_tokens` proporcional à fase: 1500 para entrar numa tarefa, 500 para acompanhar, 200 para conferir. Quando a resposta trouxer `vizinhos_expansiveis`, use `expandir_no` no nó que interessa em vez de subir o orçamento.

**3. O papel pertence à sessão, não à chamada.** O campo do papel é recusado em qualquer ferramenta: quem o fixa é a pessoa ao abrir o servidor (`graphow mcp --papel humano`), e ele não muda enquanto a conexão viver. Leia o seu em `serverInfo.papelDaSessao`, na resposta de `initialize`. Desde a fase 1 o servidor só abre com o papel `humano`: os agentes do `graphow orquestrar` (planejador, executor e verificador) rodam sem MCP do graphow, recebem o briefing montado por código e devolvem JSON, e quem grava no grafo é o orquestrador, com o papel `orquestrador`, de contrato próprio e que nenhum servidor alcança. Os papéis de agente abaixo seguem como contratos do kernel, para o log antigo e para quem escreve em processo, até a fase 4 reduzi-los.

- `planejador`: cria `Task`, `Decision`, `Question`, `Note` e a `Evidence` do que leu (código, documento, planilha, página, conversa), sempre localizada por uma das duas formas de ponteiro (regra 5).
- `executor`: cria `Artifact`, `Evidence`, `Decision`, `Question`, `Note` e move o status da tarefa que detém; a Task de `entrega: acao_externa` só é dele quando a política lhe entrega o gesto `acao_externa` (regra 7).
- `revisor`: cria `Evidence`, `Question`, `Note` e registra o que auditou. Não produz artefato executivo.
- Executor e revisor também registram `Aprendizado`, porque são os donos de `deriva_de`, a origem que ele exige.
- Fechar uma `Task` não é reservado a papel nenhum desde a fase 1, quando saiu a regra do RoleGate que recusava planejador e revisor: o agente que detém a posse grava `concluido` só com veredito vigente `aprovado` (regra 10) e sem `Question` aberta que a bloqueie (regra 5). O `orquestrador` fecha a fatia do Goal que conduz sem posse nem veredito por Task: o portão dele é a verificação do Goal.
- `arbitro`: cria `Evidence`, `Decision` e `Note`, e mais nada por si só. O que a política de governança do projeto do alvo entrega a ele, ele exerce no lugar do humano: responder ou descartar `Question`, criar `Constraint`, promover `Aprendizado` ao Setor ou Projeto, fechar `Goal`, encerrar sessão, liberar posse alheia, excluir. Nunca promove global nem altera a governança, e não encerra a `Question` que abriu nem promove o `Aprendizado` que registrou. Não julga entrega por padrão: o veredito é do revisor.

**4. As arestas também têm dono.** `contem` é exclusiva do humano, e de todo agente sob estrutura `ilimitado`. `escopa`, a remoção de `bloqueia` e `vale_para` (a promoção ao Setor ou Projeto) são do humano, ou do árbitro quando a política lhe entrega o gesto (`constraint`, `responder_questao`, `promover_aprendizado`). `decompoe`, `depende_de` e `substitui`: planejador e humano; `substitui` entre `Aprendizado`s, que é como se consolida memória, também executor e revisor. `orienta` (a `Decision` que vale para uma `Task` ou um `Goal`, herdada pela decomposição): planejador e humano. `motivada_por` (a `Task` ou `Decision` diz de que `Decision`, `Evidence`, `Task` ou `Question` nasceu), `acompanha` (`Task` → `Evidence` rejeitada), `integra` (`Task` → `Task`) e `desfaz` (`Task` → `Decision` já substituída): planejador e humano criam, e só o humano remove, porque retirar o vínculo apagaria a prova de que o trabalho nasceu de algo. `justifica`: planejador, executor, revisor, árbitro e humano. `deriva_de` e `contradiz`: executor, revisor e humano. `produz` e a criação de `bloqueia` ficam abertas a qualquer papel. A matriz completa, com a coluna de remoção e o que muda sob autonomia ilimitada, está em [ontology_matrix.md](./references/ontology_matrix.md).

**5. Invariantes estruturais.** Todo nó novo, exceto `Projeto`, nasce pendurado na hierarquia: o mesmo lote que o cria traz a aresta de contenção que chega nele — `produz` vinda da `Sessao` para nós de trabalho, `decompoe` vinda de um `Goal` ou `Task` para subtarefas. `deriva_de` não conta. Sem isso o lote inteiro é recusado com `no_fora_da_hierarquia`, inclusive para o humano. As arestas `depende_de` formam um DAG, e o patch que fecha ciclo é rejeitado por inteiro. Uma `Task` não transiciona para `concluido` enquanto existir `Question` aberta ligada a ela por aresta `bloqueia`. A `Evidence` do planejador, e toda `Evidence` que cite `linhas`, `local` ou `trecho`, carrega o ponteiro inteiro, numa de duas formas. Arquivo: `arquivo`, `linhas` (`120` ou `120-135`) e o `trecho` literal, que cabe na faixa (código, ata em Markdown, CSV). Fonte genérica: `fonte` (URL, documento, conversa com data e participantes), `local` opcional e livre (página, seção, minuto) e o `trecho` literal. Sem isso, na criação ou na edição, o lote cai com `evidencia_sem_localizacao`. `arquivo` ou `fonte` sozinhos seguem livres, como no log de verificação ou no registro de um envio. A `Evidence` lida num arquivo (`arquivo` e `linhas`), de qualquer papel, é sobre código e leva também o `commit` em que foi lida (`git rev-parse HEAD`, 40 caracteres hexadecimais) ou, fora de repositório git, o `sha256` do conteúdo do arquivo: é o que deixa quem a lê depois conferir se o arquivo mudou. Sem um dos dois, `evidencia_sem_ancora`.

**6. Quem encerra a dúvida é a pessoa, ou o árbitro que a política autoriza.** `configurar_governanca` e `configurar_autonomia_projeto` exigem sessão humana, sempre. `responder_questao`, `excluir_projeto`, `excluir_em_lote`, `encerrar_sessao` e `promover_aprendizado` dependem da política de governança do projeto do alvo: o humano as usa sempre, o papel `arbitro` quando a política lhe entrega o gesto, e planejador, executor e revisor são recusados. Sempre do humano, em qualquer política: a promoção global de aprendizado, a configuração da governança (o nó `Governanca` e as propriedades `governanca` e `nivel_autonomia` do Projeto) e o push. A política tem quinze chaves. Nove são gestos por papel, cada um `humano` ou `arbitro`: `responder_questao`, `promover_aprendizado`, `constraint`, `excluir`, `fechar_goal`, `encerrar_sessao`, `liberar_posse_alheia`, `aprovar_plano` e `responder_desvio`. As outras seis têm leitura própria: `estrutura` é `estrito` ou `ilimitado`, `acao_externa` é `humano` ou `executor`, e quatro são inteiros, `max_correcoes` (0 a 5) e as três leituras do escopo governado, `limiar_desvio_por_raiz` (K, 1 a 50, padrão 3), `limiar_desvio_por_goal` (M, 1 a 200, padrão 5) e `teto_expansao` (0 a 500, padrão 0, que desliga o teto). `max_correcoes` era lido pela orquestração por LLM, que saiu na fase 1; os limiares e o teto, pelo kernel e pelas projeções do placar de desvio (regra 11). Sem escolha do humano vale a `governanca_maxima`, em que tudo isso é só dele; `arbitragem_maxima` entrega ao árbitro tudo o que a política pode delegar, `aprovar_plano` inclusive, e a `acao_externa` ao executor, mas `responder_desvio` segue com o humano nos dois presets fixos: só a política personalizada o põe com o árbitro. No composto de Projetos vale o menor valor dos inteiros (no `teto_expansao`, o menor positivo). A política mora em dois níveis, o global (o nó `governanca-global`) e o do Projeto, que herda o global gesto a gesto; um nó contido por mais de um Projeto, como o Goal de outro Projeto decomposto por um planejador, segue a política mais restritiva entre eles: o humano vence o árbitro e o executor, `estrito` vence `ilimitado` e vale o menor `max_correcoes`. A seção `Governanca` da vista do Goal, da Task e da Sessao diz a política vigente. O árbitro não encerra a `Question` que ele abriu nem promove o `Aprendizado` que ele registrou: o kernel compara o autor sem o sufixo `#xxxxxx` da conexão. O RoleGate barra o mesmo efeito por qualquer caminho, `propor_patch` incluído: escrever na `Question` um status que não seja `aberta`, remover uma `Question`, remover uma aresta `bloqueia` (também pela cascata de remover a `Task`), escrever `nivel_autonomia` no `Projeto`. Depois de `abrir_questao`, espere em `aguardar_resposta` em vez de sondar com `expandir_no`.

**7. Posse antes de status.** Chame `assumir_tarefa` antes de mexer no status de uma `Task`; o kernel recusa a escrita de quem não é dono e devolve o nome de quem é. Se parar no meio, `liberar_tarefa`, para não travar a fila dos outros. A Task de `entrega: acao_externa` (enviar e-mail, marcar reunião, publicar) segue o gesto `acao_externa`: com ele no humano, o RoleGate recusa o executor que a assume ou a move para `em_andamento` ou `pronto_para_revisao`, e em qualquer política recusa o executor que troca a `entrega`. Fechar a Task já aprovada continua livre ao executor. A seção `Governanca` da vista traz a linha `- acao_externa com o executor: ...` quando o gesto está com ele; sem a linha, é do humano.

**8. Ambiguidade vira questão, não chute.** Especificação vaga, dependência faltando, contrato em conflito: `abrir_questao` suspende a tarefa e chama o humano.

**9. Memória diz de onde veio.** Um `Aprendizado` nasce com `deriva_de` no mesmo lote para cada nó de onde saiu; sem isso o lote cai com `aprendizado_sem_origem`. Registrar é do executor e do revisor, os donos de `deriva_de` (`registrar_aprendizado`); promover, isto é, dar alcance por `vale_para` ou pela marca `alcance: global`, é do humano ou, conforme a política, do árbitro, ao Setor ou Projeto (`promover_aprendizado`); a promoção global é sempre do humano, e um agente que escrevesse `alcance` é recusado. Os aprendizados promovidos chegam à sua vista na seção `Aprendizados Aplicaveis`, cada um com a origem. Só os vigentes chegam, e a linha de um aprendizado que substitui outros diz quem ele absorveu. A marca `CONTRADITO` pede revisão, e `SUBSTITUTO PENDENTE` avisa que há um substituto à espera de promoção: siga o que está na vista e não reabra o que já foi decidido.

**10. Fechar a Task exige veredito.** Em todo preset de governança, a proposta de um agente que escreve `concluido` numa `Task` cai com `fechamento_sem_veredito_aprovado` se a Task não tem veredito vigente `aprovado`: a `Evidence` mais recente com a propriedade `veredito`, de revisor, humano ou árbitro, ligada por `deriva_de` ao `Artifact` ou à Task. A correção aprovada supera a rejeição da original. A propriedade `veredito` é reservada a quem julga: o executor que a escrevesse aprovaria a si mesmo. O aceite pelo teto de correções é a outra porta, e vale só como `Decision` com `acao: aceite_apos_reprovacao`, criada por planejador, humano ou árbitro, que `orienta` a Task e é justificada (`justifica`) pela `Evidence` do veredito vigente de cada `Task` da cadeia. São isentos o humano e as Tasks de manutenção de memória que o grafo abre sem revisor (condensar a sessão e consolidar aprendizados).

**11. O escopo do Goal é dado, não prosa.** O que o humano aprovou para um `Goal` mora em `Constraint` ligadas a ele por `escopa`: cada critério de aceite é uma com `tipo: criterio_aceite`, e o fora do escopo é uma só, com `tipo: fronteira`. Elas sobem a toda vista de Task do Goal, na seção `Restricoes Inviolaveis`, cada uma com o id e o `tipo`, os critérios primeiro. Uma descoberta que não atende a critério nenhum não vira Task nem `Question`: vira proposta, uma `Note` com `acao: proposta_fora_do_goal` e `status: aberta`, que só o humano vê (seção `Propostas Fora Do Goal` da vista de Projeto e de Goal, caixa de propostas do `graphow web`) e que ele fecha com `status: aceita` ou `descartada`. A `Task` que nasce depois do plano aprovado diz de que nasceu por uma aresta de origem, e a emergente cita também o critério que atende. A ontologia `1.5.0` trouxe as arestas `motivada_por`, `acompanha`, `integra` e `desfaz` (regra 4), e as recusas `ligacao_de_escopo_ausente`, `plano_nao_aprovado` e `orcamento_de_escopo_esgotado`. Classes de Task sob um Goal: `plano`; subdivisão (`decompoe` vindo de Task do plano); correção (`corrige` uma `Evidence` rejeitada); acompanhamento (`acompanha` essa `Evidence`, com o aceite `aceite_apos_reprovacao`); integração (`integra` uma Task do mesmo Goal com `Artifact`); reversão (`desfaz` uma `Decision` substituída ou revogada); emergente (`motivada_por` mais `atende_criterio`). O plano aprovado é a propriedade `planos` do Goal, que só cresce, e o desvio conta Tasks emergentes por raiz de cadeia (K) e por Goal (M). Com plano aprovado, o `criar_tarefa` recusa a Task sem uma dessas ligações (`ligacao_de_escopo_ausente`, de qualquer autor, o humano inclusive; o Goal sem plano segue livre), e a `Decision` do planejador que orienta o Goal ou uma Task dele também leva `motivada_por`. Trabalho que o plano não previu se resolve replanejando, isto é, pedindo nova versão do plano com `aprovar_plano`, nunca pendurando a Task como subdivisão falsa. Com o `teto_expansao` ligado pelo humano, a emergente de agente acima do teto volta `orcamento_de_escopo_esgotado`: devolva à raiz com uma `Question`, e só um `responder_desvio` ou `aprovar_plano` do humano reabre. O patch de cada caso está no [cookbook](./references/patch_cookbook.md), em "planejador: Task emergente com a ligação de escopo" e "planejador: proposta fora do Goal".

## O que chega sem pedir

Duas coisas alcançam o agente antes de ele ler esta skill, e dizem o mesmo que ela. O hook de início de sessão (`graphow harness --fase inicio --entrada-hook`) imprime a **vista de retomada**, que o ambiente injeta no contexto: onde a sessão mora (Projeto, Setor e o `id_sessao` que as ferramentas pedem), a seção `Governanca` (o preset efetivo, os gestos com o árbitro e o que segue humano), os `Aprendizados aplicaveis` (e a `Task` de consolidar aprendizados pendente do alcance, quando o grafo a abriu), o que a sessão anterior deixou (balanço, fechamento, condensação ou a `Task` de condensar pendente, com o id para `assumir_tarefa`) e o protocolo de memória. E a resposta de `initialize` do servidor MCP traz `instructions` com esse protocolo e o que o papel da conexão pode criar. Esta skill é o detalhe: o cookbook de patches, a matriz de papéis e o roteiro completo.

## As 29 ferramentas do servidor

As quatro novas, do gerente, têm schema fechado e o servidor recusa o campo desconhecido com o nome dele: `definir_goal` (o Goal e o que pende dele num lote, sob o Projeto do repositório), `registrar_decisao`, `questoes` (as dúvidas do Goal, com espera opcional) e `aprovar_plano` (o portão do plano, como `graphow orquestrar --aprovar-plano`). A reescrita desta skill é da T4l1.

### Leitura

| Ferramenta | Argumentos | O que faz |
| :--- | :--- | :--- |
| `ler_vista` | `id_alvo`, `orcamento_tokens` (1500), `escopo` (`tudo`\|`ativo`), `raio_do_escopo` | Devolve o subgrafo focal em Markdown dentro do orçamento. Em contêiner (Projeto, Setor, Sessao) devolve o panorama dos filhos, quantas tarefas fecharam, quantas seguem abertas, quantas dúvidas esperam, em vez da subárvore. |
| `expandir_no` | `id_no`, `ramo_id` | Propriedades e arestas incidentes de um nó, sem corte. |
| `buscar` | `termo`, `tipos_no`, `limite` (5, teto 50), `escopo`, `ramo_id` | Busca ranqueada: rótulo vence propriedade, palavra inteira vence prefixo, aberto vence encerrado. Se voltar `truncado`, refine o termo em vez de subir o `limite`. |
| `proximas_tarefas` | `id_sessao` (ou o id de um Goal), `ramo_id` | Fila ordenada por urgência com o que está livre para pegar, com `modelo`, `trilha`, `entrega` e `arquivos_alvo` de cada tarefa. Traz também `impedidas`, com o motivo de cada exclusão (`duvida_aberta`, `dependencia_pendente`, `posse_de_outro`, `concluida`), que é o que dizer quando a fila volta vazia. |

### Posse e escalação

| Ferramenta | Argumentos | O que faz |
| :--- | :--- | :--- |
| `assumir_tarefa` | `id_task` | Toma a posse exclusiva e move a tarefa para `em_andamento`. No papel executor, numa tarefa cujo veredito vigente é `aprovado`, retoma a posse órfã de outro autor e diz de quem em `posse_retomada_de`. |
| `liberar_tarefa` | `id_task` | Devolve a posse sem tocar no status. Em sessão humana, devolve a de qualquer autor; em sessão de árbitro, também, quando a política lhe entrega `liberar_posse_alheia`. |
| `minhas_questoes` | `status` | Lista as dúvidas abertas por esta sessão, com a resposta humana quando já houver. |
| `aguardar_resposta` | `id_questao`, `timeout_segundos` (30, teto 300) | Bloqueia até a pessoa encerrar a dúvida ou o prazo expirar, e diz como retomar. |

### Ação e governança

| Ferramenta | Argumentos | O que faz |
| :--- | :--- | :--- |
| `criar_projeto` | `rotulo`, `nivel_autonomia`, `descricao` | Cria o Projeto raiz e define a autonomia dos agentes nele. |
| `criar_setor` | `rotulo`, `id_projeto` | Cria o Setor e a aresta `contem`. |
| `criar_sessao` | `rotulo`, `id_setor` | Cria a Sessao e a aresta `contem`. |
| `criar_tarefa` | `titulo`, `id_sessao`, `descricao`, `criterio_pronto`, `id_tarefa_pai`, `depende_de`, `modelo`, `motivo_modelo`, `trilha`, `entrega`, `arquivos_alvo`, `decisoes`, `corrige`, `motivada_por`, `atende_criterio`, `acompanha`, `integra`, `desfaz` | Cria a Task com aresta `produz` e as hierarquias opcionais. `entrega` é `artefato` (o padrão: arquivo, documento, dado) ou `acao_externa` (um gesto no mundo que não deixa arquivo); a de ação externa não leva `arquivos_alvo`. `modelo` exige `motivo_modelo`; `trilha` é `leve` ou `completa` (ausente vale `completa`), e a `leve` é recusada com `modelo: opus`; cada id de `decisoes` vira aresta `orienta` para a tarefa; com `corrige` e `id_tarefa_pai`, a tarefa corrigida passa a depender da correção. Com plano aprovado no Goal a Task precisa de uma ligação de escopo, e o pai Goal sozinho não basta: `id_tarefa_pai` numa Task do plano, `corrige`, `acompanha`, `integra`, `desfaz`, ou `motivada_por` (lista de ids) mais `atende_criterio` (lista de ids de Constraint `criterio_aceite`); sem ela vem `ligacao_de_escopo_ausente`. |
| `abrir_questao` | `pergunta`, `id_no_bloqueado`, `id_sessao`, `titulo` | Abre a Question e a aresta `bloqueia`, travando a conclusão da tarefa. `titulo` é a chamada de uma linha que o card exibe; `pergunta` é o corpo por extenso. Omitido o `titulo`, ele é derivado do começo da pergunta. |
| `responder_questao` | `id_questao`, `resposta` *(humano ou árbitro, conforme a política)* | Registra a resposta, move a Question para `respondida` e destrava a Task. |
| `concluir_tarefa` | `id_task`, `justificativa` | Move a Task para `concluido`, se destravada. O agente precisa de veredito vigente `aprovado` ou de aceite legítimo pelo teto (regra 10), ou volta `fechamento_sem_veredito_aprovado`. |
| `configurar_autonomia_projeto` | `id_projeto`, `nivel_autonomia` (`estrito`\|`ilimitado`) *(só humano, sempre)* | Legado: muda o `nivel_autonomia` do projeto. O caminho novo é `configurar_governanca`. |
| `configurar_governanca` | `escopo` (`global` ou id de Projeto), `preset`, `personalizada` *(só humano, sempre: nem o árbitro a usa)* | Grava a política de governança: quem exerce cada gesto, o humano ou o árbitro (na `acao_externa`, o humano ou o executor). A `personalizada` é mesclada e nunca apagada ao trocar de preset; no projeto, `herdar` apaga a sobrescrita do gesto. Devolve a política efetiva e a origem de cada gesto. |
| `encerrar_sessao` | `id_sessao`, `resumo` *(humano ou árbitro, conforme a política)* | Encerra a Sessao: status `concluida` e resumo opcional. A vista da sessão passa a abrir pelo fechamento, e `ler_vista` numa sessão encerrada é o jeito barato de retomá-la. |
| `registrar_evidencia` | `id_sessao`, `repositorio`, `afirmacao`, e o ponteiro inteiro: `arquivo`, `linhas`, `trecho`, `commit` (ou `sha256`); ou `fonte`, `trecho`, `local` | Registra um fato observado como Evidence produzida pela sessão. A Sessao nasce neste lote, sob o Projeto do `repositorio`, se ainda não existe. Meio ponteiro volta recusado com o campo que falta. |
| `registrar_aprendizado` | `id_sessao`, `repositorio`, `afirmacao`, `como_aplicar`, `origens`, `evidencias`, `substitui` | Cria o Aprendizado produzido pela sessão e ligado por `deriva_de` a cada id de `origens` e a cada Evidence nova de `evidencias` (mesmo ponteiro de `registrar_evidencia`). A Sessao nasce neste lote se não existe. Sem nenhuma origem nas duas listas, ou com id que não existe, volta recusado com o campo. Com `substitui`, consolida: a aresta para cada absorvido nasce no mesmo lote. |
| `promover_aprendizado` | `id_aprendizado`, `id_alvo` ou `global` *(humano ou árbitro, conforme a política; `global` é sempre do humano)* | Dá alcance ao Aprendizado: `vale_para` um Projeto ou Setor, ou `alcance: global`. Sem os dois, o Setor da sessão de origem. É o que o faz chegar à vista das tarefas sob esse alcance. |
| `excluir_em_lote` | `ids_nos`, `ids_arestas`, `justificativa` *(humano ou árbitro, conforme a política)* | Remove atomicamente uma coleção de nós e arestas. |
| `excluir_projeto` | `id_projeto`, `cascata` (true) *(humano ou árbitro, conforme a política)* | Remove o projeto e, em cascata, setores, sessões e tarefas. |
| `propor_patch` | `operacoes` (RFC 6902), `justificativa`, `ramo_id` | Submete um lote atômico livre aos 4 portões. |

## Roteiro padrão

1. **Retomar e escolher.** Comece por `minhas_questoes`, para não reabrir dúvida já respondida. Desça do Projeto pelo panorama de `ler_vista` e abra só o filho marcado com trabalho aberto; varrer todos os contêineres custa uma ordem de grandeza a mais e chega na mesma resposta. Peça a fila com `proximas_tarefas(id_sessao)` e pegue o topo com `assumir_tarefa(id_task)`.
2. **Orientar-se na tarefa.** `ler_vista` na Task assumida e, se faltar detalhe de vizinho, `expandir_no` no nó específico. Leia primeiro `Aprendizados Aplicaveis`, quando a seção vier: é o que outras sessões e outros projetos já aprenderam sobre isto, com a origem de cada afirmação. As linhas que casam com o texto da tarefa vêm inteiras, com `como aplicar` e origem; as demais trazem só a afirmação, e `expandir_no` no id traz o resto. `Decisoes Que Governam Esta Tarefa` traz as decisões ligadas por `orienta` à tarefa ou a quem a contém; o que a sessão registrou para outras tarefas não entra na vista.
3. **Checar bloqueio.** Havendo requisito vago ou impedimento, `abrir_questao` e depois `aguardar_resposta`. Se o prazo expirar, `liberar_tarefa` e encerre limpo.
4. **Executar.** O trabalho acontece fora do grafo: no código, no documento, na planilha ou, na Task de ação externa, no mundo (o e-mail enviado, a reunião marcada). Ao terminar, monte o lote JSON Patch.
5. **Registrar.** Submeta `propor_patch` e confira `sucesso` no recibo; se vier recusa, leia `modo_de_falha` e corrija a proposta. Depois `concluir_tarefa` e `liberar_tarefa`.

## Condensar uma sessão encerrada

Quando uma Sessão é encerrada, o grafo abre nela uma Task com `acao: condensar_sessao` (autor `comportamento-condensador`). Ela aparece em `proximas_tarefas(id_sessao)` da sessão encerrada, e o panorama do Setor marca essa sessão com trabalho aberto. Quem condensa é o revisor ou o executor, os donos de `deriva_de`.

1. `assumir_tarefa` na Task de condensar e `ler_vista(id_sessao)`. A vista de uma sessão encerrada abre pelo fechamento determinístico: decisões vigentes, dúvidas abertas, restrições e o último artefato, cada linha com a proveniência.
2. Escreva uma `Note` produzida pela sessão (`produz`), com `acao: "condensacao_de_sessao"`, `id_alvo` igual ao id da sessão e o texto em `corpo`. O corpo diz, nesta ordem: as decisões vigentes com o motivo, os achados que mudaram uma decisão, o que ficou aberto e o que não fazer de novo.
3. Cada afirmação do corpo carrega uma aresta `deriva_de` da Note para o nó de onde saiu: `Decision`, `Evidence`, `Artifact` ou `Task`. Condensação sem `deriva_de` é opinião, não memória.
4. O revisor move a Task para `pronto_para_revisao` e libera a posse; o executor pode `concluir_tarefa`. A partir daí `ler_vista` na sessão abre pela condensação, marcada como não confiável enquanto for de agente.
5. Se uma frase da condensação vale além desta sessão, registre-a como `Aprendizado` (abaixo). A promoção fica com o humano ou, conforme a política, com o árbitro.

O patch pronto está no [cookbook](./references/patch_cookbook.md), em "revisor: condensar a sessão encerrada".

## Registrar e promover aprendizados

Um `Aprendizado` é o que sobrevive ao projeto: a lição em uma linha, como aplicá-la e de onde ela saiu. Registre com a ferramenta dedicada, não por patch; ela monta o `produz` e os `deriva_de` no mesmo lote.

```json
{
  "afirmacao": "Lote com no novo sem aresta de contencao e recusado inteiro; deriva_de nao conta",
  "como_aplicar": "Traga o produz ou o decompoe no mesmo lote que cria o no",
  "id_sessao": "sess-sprint-01",
  "origens": ["dec-hierarquia-obrigatoria", "evi-nos-orfaos-no-canvas"]
}
```

Até ser promovido, o aprendizado vale só onde nasceu. A promoção é gesto do humano ou, quando a política do projeto o entrega, do árbitro, que promove só ao Setor ou ao Projeto: `promover_aprendizado` com `id_alvo` (um Projeto ou Setor) cria `vale_para`, e com `global: true`, só do humano, grava `alcance: global`. Sem `id_alvo` nem `global`, promove ao Setor da sessão de origem, que é o alcance padrão: o Projeto fica para o que vale em toda tarefa dele, e o global para o que vale em qualquer projeto. A partir daí ele entra em `Aprendizados Aplicaveis` na vista de toda tarefa sob esse alcance, por herança pela hierarquia; tarefas de outros projetos o recebem quando o texto delas casa com o dele. Um aprendizado que deixou de valer é substituído (`substitui`: planejador ou humano; entre Aprendizados, também executor e revisor, que consolidam) ou contradito por uma `Evidence` nova (`contradiz`); ele continua no grafo, marcado, e só o humano o remove. A vista carrega só o vigente: o substituído por um aprendizado promovido sai dela, e a linha do substituto diz quem ele absorveu; enquanto o substituto não é promovido, o antigo segue valendo, com a marca `SUBSTITUTO PENDENTE`.

## Consolidar aprendizados acumulados

Quando um alcance (Setor, Projeto ou global) passa de doze aprendizados vigentes, o grafo abre, na sessão que abre nele, uma Task com `acao: consolidar_aprendizados` (autor `comportamento-consolidador`), com os ids vigentes na descrição. Ela aparece em `proximas_tarefas(id_sessao)` e na vista de retomada. Quem consolida é o revisor ou o executor, que registram `Aprendizado` e, entre Aprendizados, escrevem `substitui`.

1. `assumir_tarefa` na Task e `expandir_no` em cada aprendizado listado; agrupe por tema.
2. Para cada grupo, `registrar_aprendizado` com a afirmação geral, `como_aplicar` que funde os dos absorvidos, `origens` = a união das origens deles e `substitui` = os ids absorvidos. A ferramenta cria o `produz`, os `deriva_de` e os `substitui` no mesmo lote.
3. Nada é apagado. O absorvido fica no grafo, com a marca `SUBSTITUTO PENDENTE` na vista, até o humano, ou o árbitro quando a política lhe entrega `promover_aprendizado`, promover o consolidado; só então ele sai da vista, e a linha do consolidado diz quem ele substitui. A Task termina pedindo essa promoção a quem a política indica; sem servidor de árbitro desde a fase 1, quem promove na prática é o humano. A promoção ao global segue do humano.
4. O revisor deixa a Task em `pronto_para_revisao` e libera a posse; o executor pode `concluir_tarefa`.

O exemplo dos argumentos está no [cookbook](./references/patch_cookbook.md), em "revisor: consolidar aprendizados acumulados".

## Recusas que a política e o veredito acrescentaram

Cada recusa volta com o `modo_de_falha` e uma mensagem que diz o gesto e o caminho. Leia-a antes de repetir por outro caminho: o RoleGate barra o mesmo efeito por `propor_patch`, e insistir só gasta a rodada.

| Recusa | O que diz | O que fazer |
| :--- | :--- | :--- |
| `violacao_permissao_papel`, "reserva o gesto 'x' ao humano" | O gesto está com o humano na política deste projeto. | `abrir_questao` e siga com o resto. |
| `violacao_permissao_papel`, "reserva o gesto 'acao_externa' ao humano" | O executor tentou assumir ou entregar a Task de ação externa com o gesto no humano. | Devolva a tarefa sem contornar: a pessoa faz o gesto e a sessão humana registra a prova. |
| `violacao_permissao_papel`, "nao pode alterar a entrega" | O executor tentou trocar a `entrega` de uma Task. | Quem desenha a tarefa é o planejador. |
| `violacao_permissao_papel`, "Peça ao árbitro" | O gesto está com o árbitro e o seu papel não o exerce. | Leve ao humano: desde a fase 1 nenhum servidor abre como árbitro. |
| `violacao_permissao_papel`, "causa própria" | O árbitro tentou encerrar a `Question` que abriu, retirar o `bloqueia` dela ou promover o `Aprendizado` que registrou. | Outro decide: deixe aberta e escale ao humano. |
| `violacao_permissao_papel`, "promoção global" | O árbitro tentou `global: true` ou escrever `alcance`. | É sempre do humano. |
| `violacao_permissao_papel`, "veredito" | Um papel que não julga escreveu a propriedade `veredito`. | Execução entrega e espera: o veredito é do revisor. |
| `fechamento_sem_veredito_aprovado` | Falta a `Evidence` de revisão aprovada vigente, ou o aceite legítimo pelo teto. | Não concluir: deixe `pronto_para_revisao` e espere a revisão. |
| `estrutura_incompleta` no SchemaGate de governança | Valor fora do domínio do gesto, preset inválido ou um segundo nó `Governanca`. | Corrija o valor; é meta-portão e só o humano escreve. |

Um nó contido por mais de um Projeto segue a política mais restritiva entre eles, gesto a gesto. Por isso o mesmo gesto pode passar num Projeto e ser recusado no Goal que outro Projeto decompôs: a mensagem aponta o Projeto que restringiu (`projeto:<id>` na origem do gesto).

## JSON Patch (RFC 6902)

Formas aceitas (o kernel recusa o resto com `caminho_invalido`):

- `/nos/<id>`: `add` cria o nó; `remove` o apaga junto com as arestas que tocam nele.
- `/nos/<id>/rotulo`: `add` ou `replace` do rótulo.
- `/nos/<id>/propriedades/<chave>`: `add`, `replace` ou `remove` de uma propriedade.
- `/arestas/<id>`: `add` cria a aresta; `remove` a apaga. Aresta não se edita: remova e crie outra com id novo.

`add` só cria. O id do caminho precisa ser o do campo `id` do valor e ainda não existir, nem no grafo nem antes no mesmo lote; do contrário o lote volta com `elemento_ja_existente`. Para mudar um nó, use `replace` no rótulo ou numa propriedade. `test`, `move` e `copy` não são aceitos.

### Criar tarefa e aresta estrutural (planejador)

```json
{
  "justificativa": "Decomposição da funcionalidade de autenticação JWT",
  "operacoes": [
    {
      "op": "add",
      "path": "/nos/task-auth-jwt",
      "value": {
        "id": "task-auth-jwt",
        "tipo": "Task",
        "rotulo": "Implementar middleware de validação JWT",
        "propriedades": {
          "status": "pendente",
          "complexidade": "media"
        }
      }
    },
    {
      "op": "add",
      "path": "/arestas/prod-task-auth",
      "value": {
        "id": "prod-task-auth",
        "origem_id": "sess-01",
        "destino_id": "task-auth-jwt",
        "tipo": "produz"
      }
    }
  ]
}
```

Um executor receberia recusa do RoleGate já na criação da Task, e nenhum papel de agente consegue acrescentar uma aresta `escopa` ligando uma `Constraint` a essa tarefa.

### Registrar artefato e atualizar a tarefa (executor)

```json
{
  "justificativa": "Entrega do módulo de autenticação e solicitação de revisão",
  "operacoes": [
    {
      "op": "add",
      "path": "/nos/art-jwt-py",
      "value": {
        "id": "art-jwt-py",
        "tipo": "Artifact",
        "rotulo": "src/security/jwt_auth.py",
        "propriedades": {
          "commit": "8d1f0c3a5e7b9d2f4a6c8e0b2d4f6a8c0e2b4d6f",
          "arquivos": ["src/security/jwt_auth.py"],
          "resumo": "autenticacao JWT com expiracao e testes"
        }
      }
    },
    {
      "op": "add",
      "path": "/arestas/prod-art-jwt",
      "value": {
        "id": "prod-art-jwt",
        "origem_id": "sess-01",
        "destino_id": "art-jwt-py",
        "tipo": "produz"
      }
    },
    {
      "op": "add",
      "path": "/arestas/deriv-art-jwt",
      "value": {
        "id": "deriv-art-jwt",
        "origem_id": "art-jwt-py",
        "destino_id": "task-auth-jwt",
        "tipo": "deriva_de"
      }
    },
    {
      "op": "replace",
      "path": "/nos/task-auth-jwt/propriedades/status",
      "value": "pronto_para_revisao"
    }
  ]
}
```

O `commit` é a âncora da entrega: o hash de 40 caracteres do commit que a traz (`git rev-parse HEAD`), com os `arquivos` que ele mudou. Sem âncora, o InvariantGate recusa com `artifact_sem_ancora`. Este lote só passa com a posse de `task-auth-jwt`. Sem `assumir_tarefa` antes, o InvariantGate recusa a última operação e devolve o nome de quem detém a tarefa. Sem o `produz`, o `Artifact` nasceria fora da hierarquia e o lote cairia com `no_fora_da_hierarquia`: o `deriva_de` liga o artefato à tarefa, mas não o põe dentro de sessão nenhuma.

Fora do código o lote é o mesmo, e só o `Artifact` muda: sem repositório git, a âncora é o `sha256` do conteúdo do documento (`sha256sum`, ou `Get-FileHash` no Windows) com o `caminho` dele. Um relatório:

```json
{
  "op": "add",
  "path": "/nos/art-relatorio-fechamento",
  "value": {
    "id": "art-relatorio-fechamento",
    "tipo": "Artifact",
    "rotulo": "Relatório de fechamento de setembro",
    "propriedades": {
      "sha256": "5e884898da28047151d0e56f8dc6292773603d0d6aabbdd62a11ef721d1542d8",
      "caminho": "relatorios/2026-09-fechamento.md",
      "arquivos": ["relatorios/2026-09-fechamento.md"],
      "resumo": "apuração do mês com as três divergências conciliadas"
    }
  }
}
```

Na Task de ação externa o `Artifact` vai sem `arquivos` e sem âncora, só com o `resumo` do que foi feito, e a prova é uma `Evidence` com `fonte` e `resultado`; o lote está no [cookbook](./references/patch_cookbook.md), em "executor: registrar a ação externa".

## Referências

- [Matriz ontológica e regras de aresta](./references/ontology_matrix.md): os 16 tipos de nó, as 18 arestas, os pares de tipo válidos, o papel `arbitro` e a sanitização de dados.
- [Cookbook de JSON Patch](./references/patch_cookbook.md): patches prontos por papel e finalidade.
- [Guia de conexão MCP](./references/mcp_setup_guide.md): como configurar e testar o servidor stdio em Antigravity, Cursor, Claude Desktop e Arena.
