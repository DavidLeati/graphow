# Graphow

> Um livro-razão para coordenar pessoas e agentes de IA: o que a pessoa quer, o que foi decidido, o que foi entregue e o que provou que está pronto. Um orquestrador em código conduz o trabalho até a prova.

Python 3.11 ou mais novo, sem dependência de execução (só a biblioteca padrão), licença MIT.

---

## Visão geral

O Graphow guarda, num log append-only, a intenção de uma pessoa (o `Goal`), os critérios que provam que ela foi atendida, as decisões com o motivo, as fatias de trabalho, os commits entregues e as verificações. Três coisas se ligam a esse log.

- **`graphow orquestrar`** conduz um Goal num laço em código: planeja, escreve os testes de aceite antes de qualquer implementação, executa fatia a fatia, verifica cada marco numa sessão nova e fecha, deixando no Projeto o que o Goal aprendeu. Os LLMs entram só onde há julgamento, cada um numa sessão `claude -p` nova que devolve JSON validado por schema. Nenhum agente escreve no grafo, e nenhum escreve no git do humano.
- **A sessão do humano**, o Claude Code com o servidor MCP `graphow`, alinha a demanda (o gerente), grava a memória (Evidence, Decision e Aprendizado) e decide nos portões.
- **A leitura** mostra o grafo: a vista sob orçamento de tokens, a web, `graphow print`, `graphow orquestrar --status` e `--rastro`.

Três ideias seguram o desenho:

1. **O aceite está no centro.** O que prova que o Goal está pronto é escrito antes da implementação, por quem não implementa, e atacado por um verificador em contexto novo. O kernel recusa fechar o Goal sem a verificação final limpa no commit atual.
2. **O git é o estado do trabalho.** Toda entrega é um `Artifact` com o commit. A `Evidence` sobre código guarda o commit em que o fato foi visto e é conferida a cada leitura. A base que andou ganha o rebase do orquestrador antes do fast-forward.
3. **A memória diz de onde veio.** O `Aprendizado` nasce apontando para a `Evidence`, a `Decision`, o `Artifact` ou a `Task` de onde saiu, e só vale além de onde nasceu quando é promovido: pelo humano, ou pelo fechamento de um Goal autônomo, ao Projeto dele.

O trabalho coordenado não precisa ser software. O `Goal` pode ser uma pesquisa, um relatório ou uma análise: as `Task`s entregam documentos ou dados, a `Evidence` diz de onde veio cada fato (um trecho de arquivo, uma URL, uma reunião), e o critério de `checagem` é provado por uma lista que o verificador executa, e não por teste. A tarefa que é um gesto no mundo, como enviar um e-mail, tem entrega própria (`entrega: acao_externa`): o `Artifact` dela dispensa o commit, e a prova é uma `Evidence` com `fonte` e `resultado`. Testes, `git diff`, o commit de cada fatia e o rebase entram quando a entrega é código.

### Os quatro pilares do substrato

1. **O log é a verdade.** Event store append-only em SQLite (ou em memória), com `UNIQUE(ramo_id, seq)` para a ordem total e `BEGIN IMMEDIATE` para gravar o lote inteiro ou nada. O grafo é uma projeção determinística, reconstruída do log por replay. Um instantâneo (tabela `instantaneos`) só acelera a abertura: é cache, e o log segue sendo a fonte.
2. **Caminho único de escrita.** O servidor MCP, a web, o orquestrador e os hooks entregam ao kernel um lote em JSON Patch ([RFC 6902](https://datatracker.ietf.org/doc/html/rfc6902)), que passa pelos quatro portões. O papel vem da conexão, nunca do corpo do pedido.
3. **Divulgação progressiva.** O agente lê um recorte do grafo sob um orçamento de tokens e pede os vizinhos que quiser (`expandir_no`).
4. **Linhagem e fork barato.** O `Artifact` se rastreia até o `Goal` pelo caminho mais curto, subindo por proveniência e decomposição e nunca por `depende_de`. Uma ramificação é o ponteiro `(ramo_base, seq_corte)`, sem cópia de prefixo.

---

## Arquitetura

```
  Sessão do humano      Web (canvas)       graphow orquestrar     Hooks (graphow harness)
  Claude Code + MCP     graphow web        laço em código         início e fim da sessão
  papel humano          papel humano       papel orquestrador     papel sistema
         \                   |                    |                      /
          '------------------+---- lote JSON Patch +--------------------'
                                        v
           KERNEL: SchemaGate > RoleGate > InvariantGate > WriteKernel
                                        v
                    LOG append-only (SQLite, tabela eventos)
                                        v
              PROJEÇÃO determinística (GrafoReducer, GrafoView)
                                        v
     vista sob orçamento | web | print | orquestrar --status e --rastro
```

Cada peça mora num pacote de `src/graphow/`: `core` (o vocabulário), `kernel` (os portões), `storage` (o log e a telemetria), `projection` (a projeção), `lineage` (forks e replay), `context` (a vista), `mcp`, `web`, `harness` (os hooks), `orquestrador`, `sessoes` (as sessões `claude -p`), `api` (a CLI), `observability` (os spans e a medida de escala), `notas`, `bancada` e `documentacao`. O catálogo gerado em [`docs/`](docs/) descreve cada um (ver "Documentação gerada").

---

## O livro-razão e a memória

A escrita aceita onze tipos de nó (`TIPOS_DA_ESCRITA`, em `core/ontologia.py`), na versão `2.0.0` do vocabulário (`VERSAO_ONTOLOGIA`). O vocabulário de produto usa outros nomes, e o que fica guardado é o da coluna da esquerda: a **Fatia** é uma `Task`, o **Commit** é um `Artifact`, a **Verificação** é uma `Evidence` e a **Dúvida** é uma `Question`.

| Tipo guardado | O que é |
| :--- | :--- |
| `Projeto` | A raiz, um por repositório. Guarda o `repositorio` e o `modo` |
| `Goal` | A intenção, com a spec, o `status`, o que fica `fora_do_escopo` e o que está `em_aberto`. O orquestrador grava nele o plano, o aceite, a ponta da branch e as pendências |
| `Criterio` | Critério de aceite do Goal (`C1`, `C2`...), com o texto inteiro, a `verificacao` (`teste` ou `checagem`) e o `estado` que as verificações lhe dão |
| `Decision` | Escolha com motivo. Com `tipo: restricao`, regra mandatória |
| `Task` | A fatia de trabalho, com `status`, critérios, arquivos, tentativas e commit |
| `Artifact` | A entrega ancorada: o commit de uma fatia, o dos testes de aceite, o do rebase |
| `Evidence` | Fato observado: a verificação do Goal, a revisão de risco de uma fatia, o rebase e a leitura localizada |
| `Achado` | Problema que uma verificação achou, com a gravidade que o código decide |
| `Question` | Dúvida que trava uma `Task` até alguém responder |
| `Sessao` | A sessão do humano que gravou memória. Pende do `Projeto` |
| `Aprendizado` | O que sobrevive à sessão, com origem obrigatória. Nasce de uma `Sessao` ou, quando é o laço que o propõe, de um `Goal` |

Os nove primeiros formam o livro-razão do Goal. `Sessao` e `Aprendizado` são a memória (ver "Memória em camadas"). Cinco tipos saíram de uso (`Setor`, `Note`, `Constraint`, `Run` e `Governanca`) e seguem lidos: só a criação é recusada (ver "Legado e banco antigo").

**Contenção.** O `Projeto` contém o `Goal` e a `Sessao` por `contem`. O livro-razão pende do `Goal` por `contem` (a `Task` também por `decompoe`). O que a sessão grava pende dela por `produz`. O `Aprendizado` que o laço propõe pende do `Goal` por `contem` e deriva (`deriva_de`) de um `Achado`, de um `Artifact` ou da `Evidence` de uma verificação do Goal. A escrita usa 13 tipos de aresta, dos 18 que o enum `TipoAresta` guarda, na tabela de pares do `SchemaGate`.

**O que o kernel recusa**, com o `modo_de_falha` no recibo:

- Nó fora da hierarquia (`no_fora_da_hierarquia`): todo nó novo, menos o `Projeto`, termina o lote com uma aresta de contenção chegando nele.
- `Aprendizado` sem origem (`aprendizado_sem_origem`).
- `Evidence` com ponteiro pela metade (`evidencia_sem_localizacao`) ou, sobre código, sem o `commit` ou o `sha256` (`evidencia_sem_ancora`). O ponteiro é inteiro, de arquivo (`arquivo`, `linhas`, `trecho`) ou de fonte (`fonte`, `local`, `trecho`).
- `Artifact` sem âncora (`artifact_sem_ancora`): o `commit` com os arquivos que o git diz que ele mudou, ou, fora de repositório git, o `sha256` com o `caminho`. O `Artifact` que deriva só de `Task` de `acao_externa` dispensa as duas.
- Fechar o `Goal` sem a verificação final limpa no commit atual (`fechamento_sem_verificacao_limpa`).
- Reescrever o livro do aceite (`alteracao_do_livro_do_aceite`): a verificação, o `Achado` e o `Criterio` só mudam pelas transições do livro.
- Criar um dos tipos legados (`tipo_legado`).

Nenhum nó nem aresta é apagado do log: o que muda vira evento, e o obsoleto se liga por `substitui` ou `contradiz`. Cada evento declara a `versao_ontologia` em que foi escrito (`0` para os de antes de a versão existir), e um teste compara o vocabulário em vigor com a assinatura declarada (`ASSINATURA_DECLARADA`): mudar um termo sem tocar nela derruba a suíte. A especificação inteira, com os pares de aresta, está em [`docs/ONTOLOGY.md`](docs/ONTOLOGY.md).

---

## Papéis, portões e identidade

Escrevem no grafo três papéis (`kernel/role_gate.py`):

| Papel | Quem o usa | O que escreve |
| :--- | :--- | :--- |
| `humano` | O servidor MCP e a web | O que a ontologia aceita. Só ele decide nos portões humanos |
| `orquestrador` | O laço do `graphow orquestrar` | O livro-razão do Goal que conduz, com os aprendizados que o Goal deixa (`kernel/papel_do_orquestrador.py`, `kernel/alcance_do_goal.py`, `kernel/portas_da_memoria.py`). Edita só o que criou e o Goal que conduz |
| `sistema` | Os hooks | Só o `status` e o `resumo` de uma `Sessao` que já existe |

Os quatro papéis de agente das fases anteriores saíram da escrita: o `RoleGate` recusa o lote deles com uma mensagem que diz isso, e o que o log guarda deles segue lido no replay.

**Portões humanos.** Estas escritas só o humano faz, e o portão as recusa a qualquer outro papel: o `modo` do Projeto, a promoção da memória, a aprovação do plano, responder a `Question`, descartar um `Achado`, retirar um `Criterio`, os pedidos ao laço (`Decision` com `acao_do_humano`), cancelar o Goal e remover nó ou aresta. A lista completa, com o motivo de cada uma, está em `docs/ONTOLOGY.md`, seção 5. O contrato abre ao laço três portas estreitas na memória: a promoção ao Projeto do Goal, no lote que fecha um Goal autônomo, e as duas da consolidação de vigentes (ver "Memória em camadas"). O `alcance` global nunca.

**Os quatro portões.** Todo lote passa por eles, em ordem: `SchemaGate` (forma, identidade, tipo de nó e par de aresta), `RoleGate` (quem escreve e o contrato do papel), `InvariantGate` (hierarquia, origem, âncoras, fechamento e aciclicidade) e `WriteKernel` (grava os eventos de uma vez, ou nenhum).

**Identidade.** Quem escreveu o quê é propriedade da conexão, nunca do corpo:

| Superfície | Onde a identidade é fixada | Se o corpo a declarar |
| :--- | :--- | :--- |
| MCP | `graphow mcp --papel humano --autor <autor>` | Recusado: o schema de cada ferramenta é fechado, e o campo a mais volta com o nome dele |
| Web | O servidor, na abertura do `graphow web` | `POST` ou `PUT` com `autor` ou `papel` volta `400` |
| Hooks | `IdentidadeHarness`, papel `sistema` | Só `sistema` ou `humano` são aceitos: outro papel é recusado na construção |

A web só aceita quem prova ser a própria página (`web/guarda_http.py`): o `Host` nomeia o servidor, o `Origin`, quando vem, é o da página, e toda escrita traz o token da sessão em `X-Graphow-Token` e o corpo em `application/json`. O token nasce com o servidor e chega à página por `/api/identity`.

**Leitura segura.** A vista marca como não confiável o conteúdo de `Evidence`, `Artifact` ou `Aprendizado` criado por agente, e todo texto do grafo entra numa linha só (`em_uma_linha`, em `context/secoes.py`): um rótulo não abre seção nem finge ser outro item. Cada linha da vista diz o autor e o papel, e o `log #N` do evento que a criou.

**Diagnóstico.** O portão que recusa declara o modo de falha (`core/falhas.py`), agrupado nas três categorias da taxonomia MAST (Cemri et al., 2025): `design_do_sistema`, `desalinhamento_de_agente` e `verificacao_de_tarefa`. O Graphow não embarca o SDK do OpenTelemetry nem fala OTLP. Com `--spans <arquivo>`, o kernel escreve um span por submissão (aceita ou recusada) em NDJSON, com atributos `gen_ai.*`, `agent.role`, `graphow.autor`, `graphow.patch.id`, `graphow.no.id`, `graphow.ramo.id` e, na recusa, `graphow.portao` e `graphow.modo_de_falha`. Sem a opção, a telemetria não custa nada.

---

## Dois modos: supervisionado e autônomo

O `modo` é uma propriedade do `Projeto` que só o humano escreve (na aba Configurações da web), e diz se o laço espera o humano nos portões.

| | `supervisionado` (o padrão) | `autonomo` |
| :--- | :--- | :--- |
| `graphow orquestrar` | Para depois do autor de aceite e espera `--aprovar-plano`; para de novo em "pronto para integrar" | Segue direto e integra na base por fast-forward |
| Dúvida do executor | Vira uma `Question` e pausa só aquela fatia | O schema do executor não oferece `duvida`: o que ele resolve pela spec vira `Decision` "decidida pelo agente", que o `--status` mostra |
| `promover_aprendizado` | A ferramenta recusa; o dono promove na tela de Memória | Outra sessão promove ao Projeto o que a primeira registrou; quem registrou não promove o próprio |
| Aprendizados que o Goal propõe | A parada "pronto para integrar" os lista, e a promoção é do dono, na tela de Memória | O lote que fecha o Goal os promove ao Projeto |

O modo do Goal novo sai, nesta ordem, do `--modo` da chamada, do `modo` do Projeto, da conversão da governança antiga (a de arbitragem máxima vira `autonomo`, o resto `supervisionado`) e, sem nenhum dos três, de `supervisionado`. Fica gravado no Goal, com a origem (`core/modo_do_projeto.py`). A promoção para o alcance global é sempre da tela, em qualquer modo, e o laço nunca a faz.

---

## O gerente e as doze ferramentas MCP

A orquestração começa num `Goal`, e o `Goal` é do humano: ele diz o que quer, os agentes decidem como. A skill `graphow-gerente` ([`.agents/skills/graphow-gerente`](.agents/skills/graphow-gerente/SKILL.md)) faz com ele, na sessão principal, o que vem antes:

1. **Triar.** Entra no grafo o que tem entrega verificável. Melhoria mexe em poucos pontos e vira um Goal; projeto mexe em muitos e vira vários Goals no mesmo Projeto.
2. **Alinhar.** Pergunta só o que muda a conclusão, separa fato de hipótese e não avança sem o sim do humano.
3. **Propor.** Mostra o rascunho inteiro: o Goal, os critérios (cada um verificável, `teste` ou `checagem`), as decisões com o motivo, o que está em aberto e o que fica fora.
4. **Gravar**, só depois do sim, com `definir_goal` e `registrar_decisao`. O orquestrador monta a spec dos nós gravados, com o texto inteiro de cada critério e decisão, e o planejador não reescreve o critério do humano.
5. **Entregar** ao `graphow orquestrar --goal <id> --repo <pasta>` e, ao fim, **revisar** a entrega contra o que foi decidido.

O servidor expõe 12 ferramentas, todas com schema completo e nenhuma com JSON Patch. Ele abre só com o papel `humano` (`graphow mcp --papel humano`), e os agentes do `graphow orquestrar` rodam sem MCP.

## As doze ferramentas MCP

| Ferramenta | Para quê |
| :--- | :--- |
| `ler_vista` | O contexto de um Projeto, Goal, Task ou Sessao sob orçamento de tokens. Na Sessao traz os Aprendizados Aplicaveis |
| `expandir_no` | A ficha completa de um nó e as arestas que chegam e saem dele |
| `buscar` | Busca textual ranqueada em rótulos e propriedades, que devolve `total` e `truncado` |
| `questoes` | As dúvidas de um Goal ou de um repositório. Com `aguardar_segundos`, espera uma aberta |
| `responder_questao` | Responde uma `Question` e destrava a `Task` que ela bloqueia |
| `definir_goal` | Cria ou atualiza um Goal sob o Projeto do repositório, com critérios, decisões e restrições |
| `registrar_decisao` | Grava uma `Decision` (ou restrição) num Goal ou na sessão |
| `aprovar_plano` | Aprova o plano e os testes de aceite do Goal, no commit deles: o portão do `graphow orquestrar` |
| `registrar_evidencia` | Registra um fato observado como `Evidence` da sessão, com o ponteiro inteiro |
| `registrar_aprendizado` | Registra o que vale além da sessão: afirmação, como aplicar e origens. Consolida com `substitui` |
| `condensar_sessao` | Guarda na Sessao o resumo em prosa: o que decidiu, o que ficou aberto e onde parou |
| `promover_aprendizado` | Dá ao Aprendizado alcance sobre o Projeto dele, conforme o modo |

Os campos de cada uma estão em [`.agents/skills/graphow-mcp/references/ferramentas.md`](.agents/skills/graphow-mcp/references/ferramentas.md), e o protocolo de memória que o agente segue, em [`.agents/skills/graphow-mcp/SKILL.md`](.agents/skills/graphow-mcp/SKILL.md). O mesmo protocolo, em seis passos, chega ao agente pelo hook de início e pelo `instructions` do servidor. A conexão em outros ambientes (Cursor, Claude Desktop, Antigravity) está em [`mcp_setup_guide.md`](.agents/skills/graphow-mcp/references/mcp_setup_guide.md).

---

## `graphow orquestrar`

A coordenação é um laço em código (`src/graphow/orquestrador/`). Uma só chamada conduz cada Goal, e rodar de novo retoma de onde parou.

### O laço

1. **Área de trabalho.** O Goal trabalha num clone local só dele (`git clone --local`), numa branch do Goal (`--ramo`, padrão `graphow/<slug>`) criada da base (`--base`, padrão a branch atual). O clone não tem remoto nem tag e só leva a branch do Goal e a base, então o agente não enxerga ref, configuração nem hook do humano. A branch do Goal no repositório do humano é só do orquestrador: ela anda por fast-forward depois de cada commit dele. O checkout do humano só é tocado na integração. Todo commit leva o trailer `Graphow-Goal` e, o da fatia, `Graphow-Task`. Só a fatia muda código, e só com a suíte verde; o commit que pode deixar a suíte vermelha leva `Graphow-Aceite: vermelho` (os testes de aceite e o que vem antes da primeira fatia). Uma branch que já tem commit que não é do Goal é recusada, a menos que a chamada diga `--adotar-ramo`.
2. **Plano.** Uma sessão do planejador lê a spec e o código e devolve os critérios C1..Cn, as decisões com o motivo, o comando da suíte, as fatias verticais (com a marca de `risco` quando pedem julgamento de domínio) e os marcos que agrupam as fatias. O orquestrador grava `Criterio`, `Decision` e `Task` e commita `docs/goals/<slug>.md`. No Goal que o gerente gravou, o critério vale como o humano o escreveu.
3. **Aceite primeiro.** Uma sessão nova do autor de aceite, que não é o executor, escreve em arquivos novos de `aceite/` os testes de cada critério `teste` e a lista de checagem de cada critério `checagem`. O orquestrador roda cada teste e lê a saída do runner (`orquestrador/resultado_de_teste.py`: pytest, unittest, node:test, jest, vitest e mocha). Antes da implementação, cada teste tem de falhar numa asserção dele. Erro de import ou de coleta, comando que não existe e teste pulado voltam ao autor; o teste que já passa precisa de `ja_atendido`. O que não confere volta à mesma sessão até duas vezes, e esgotadas a parada indica `--refazer-aceite`.
4. **Portão do plano.** No modo supervisionado, o laço para e espera `--aprovar-plano` (ou a ferramenta `aprovar_plano`). A aprovação vale para o commit dos testes de aceite.
5. **Execução, marco a marco.** Para cada fatia pronta, uma sessão nova do executor recebe um briefing montado por código: a spec, o texto inteiro dos critérios (com os testes que os provam) e das decisões, os arquivos e os commits anteriores. A fatia de correção recebe também cada achado com a prova e as chamadas que o reproduzem, e o pedido de escrever antes o teste de regressão. O executor devolve `pronto`, `duvida` ou `falhou`. Antes do commit, o orquestrador confere a entrega, e **o aceite fica intocado** (`orquestrador/aceite_intocado.py`): é recusada a fatia que mexe em `aceite/`, cria arquivo com o nome do runner de teste, define hook de pytest que decide o resultado ou usa `skip-worktree` ou `assume-unchanged`. Depois roda a suíte do plano, sem os testes de aceite. A fatia de risco passa por uma sessão nova de revisão. Aprovada, a fatia vira um commit, e o commit vira `Artifact`. O que não vira commit vai a um `.patch` e sai da área.
6. **Verificação por marco.** Com as fatias do marco concluídas, uma sessão nova verifica o commit, sem nada de quem implementou. Há três tipos (`orquestrador/tipo_da_verificacao.py`): **marco** (`--modelo-marco`), a primeira verificação de um marco intermediário, que confere só os critérios dele; **caçada** (`--modelo-verificador`), a primeira verificação final, adversarial, que sonda as bordas que os critérios e as decisões implicam; e **conferência** (`--modelo-conferencia`), depois de cada ciclo de correção, que reproduz cada achado tratado e procura regressão. A sessão dá um parecer por critério, com prova (o comando e o que viu), e os achados. Os comandos rodados ela não declara: o orquestrador os tira do stream da sessão (`orquestrador/comandos_do_stream.py`).
7. **Fechamento.** O Goal só fecha com a verificação final limpa no commit atual, `atende` em cada critério e nenhum bloqueante aberto. Quem recusa o resto é o kernel. No modo autônomo, o orquestrador integra por fast-forward na base e, no mesmo lote que fecha o Goal, promove ao Projeto os aprendizados que o Goal propôs; no supervisionado, para com "pronto para integrar", que lista as propostas que houver (a promoção delas é do dono), e a chamada seguinte vê a branch integrada e fecha.

### Verificação, gravidade e correção

- **O orquestrador roda o aceite ele mesmo**, no commit verificado, com `aceite/` de volta ao commit do aceite. O teste que não passa (o pulado e o xfail inclusive) reprova o critério, diga o verificador o que disser, e a suíte vermelha é bloqueante. Se a configuração de teste mudou, o aceite roda também com a do commit do aceite (`orquestrador/configuracao_do_aceite.py`).
- **A gravidade é do código.** O verificador diz, por achado, os critérios e as decisões que ele toca e o `alcance` da entrada: `uso_previsto` ou `extremo`. O achado de uso previsto que toca critério ou decisão é bloqueante, mesmo o defeito que já existia. O que fica sem citação, ou é julgado extremo, passa por uma segunda opinião (uma sessão curta, sem ferramentas). Sem resposta, é bloqueante.
- **O teto.** Uma verificação abre no máximo 5 bloqueantes novos (`TETO_DE_BLOQUEANTES`). O resto vira acompanhamento marcado "excedeu o teto do ciclo", visível nas pendências.
- **A conferência.** Cada achado conferido ganha `corrigido` ou `persiste`, com a prova. Só `corrigido` o resolve. A regra que decide `atende` mora num ponto só (`orquestrador/regra_da_conferencia.py`).
- **Propostas de aprendizado.** Só a caçada e a conferência do marco final podem propor, em `aprendizados`, até 3 aprendizados por verificação (`afirmacao`, `como_aplicar` e `origem`), e a conferência pode retirar, em `retirados`, a proposta pendente que as correções tornaram falsa. O marco intermediário não tem o campo. Antes de o kernel ver o lote, o código recusa e devolve à mesma sessão a proposta com campo vazio, com origem fora do Goal, repetida ou além da terceira (`orquestrador/conferencia_das_propostas.py`). O que acontece com as aprovadas está em "Memória em camadas".
- **Correção.** Os bloqueantes do ciclo viram uma fatia de correção só. São até dois ciclos por marco (`--ciclos-de-correcao`), e a segunda falha da correção a divide numa fatia por achado. O acompanhamento fica como pendência do Goal, no documento e no `--status`.

### Integração e rebase

Antes de fechar, o orquestrador confere no git a ponta real da branch: o commit que o humano fez nela depois da verificação impede o fechamento. A integração leva a base a um commit dado, e não ao que o nome da branch aponta, com `git update-ref <base> <ponta> <antigo>`, que o git recusa se a base andou no meio (`orquestrador/refs_do_humano.py`).

Se a base andou desde que a branch do Goal saiu dela, o orquestrador faz o rebase da branch no clone e roda a suíte e, com ela verde, os testes de aceite de todos os critérios. Verde, o rebase vai ao livro-razão antes de as refs andarem, numa `Evidence` `rebase_do_goal` com as duas bases, as duas pontas e o commit novo de cada antigo. Se o rebase não mudou arquivo que um critério cobre, a verificação final segue valendo (a ponta guarda o commit verificado em `equivalente_a`); se mudou, ela roda de novo. Com conflito, suíte vermelha ou aceite vermelho, o supervisionado desfaz o rebase e para em `conflito_com_a_base`; o autônomo abre uma fatia de conflito no marco final.

**O arquivo de conhecimento.** Com a base em dia, e antes de integrar (ou de parar em "pronto para integrar"), o orquestrador gera o arquivo de conhecimento do repositório (`<repo>/docs/conhecimento.md`) e o commita sozinho na branch do Goal, com o trailer `Graphow-Conhecimento: docs/conhecimento.md`, se o conteúdo mudou (`orquestrador/commit_do_conhecimento.py`). Esse commit não conta como código, como o documento do Goal (`orquestrador/fora_do_codigo.py`), e a verificação final segue valendo para a ponta. Antes do rebase, os commits do arquivo saem do topo da branch, e o arquivo é gerado de novo sobre a base nova. Sem aprendizado e sem o arquivo no repositório, o laço não cria nada, e o repositório que ignora o caminho no `.gitignore` não o recebe: a parada ou o fechamento avisa.

### Saídas do humano

O Goal parado tem saída. Cada uma é uma `Decision` do humano (`orquestrador/pedidos_do_humano.py`), sempre com `--motivo`: `--recusar-plano` (o planejador refaz o plano), `--refazer-aceite C3` (o autor reescreve os testes de C3), `--descartar-achado ID`, `--retirar-criterio C2` (sai da conta do fechamento), `--mais-ciclos N` e `--cancelar`. Descartar um achado não aprova um critério: o Goal com critério `nao_atende` ou `parcial` não fecha por descarte, e a parada indica `--retirar-criterio`, `--refazer-aceite` ou `--cancelar`.

### Erros, retomada e estado

- **API.** O limite de uso (`usage_limit_reached`) não é falha da fatia: o laço para com `limite_de_uso`, retomável. O erro passageiro (429 sem limite de uso, 529, 5xx) repete a invocação depois de 30 s, 2 min e 5 min. O 4xx é permanente e falha na hora, com o erro da API no motivo.
- **Retomada.** O estado sai do livro-razão e do git. O plano e os testes de aceite não se pagam de novo, e a fatia cujo commit já está na branch fecha pelo trailer, sem outro executor.
- **Parada.** Toda falha de domínio vira parada com o motivo, nunca exceção. A chamada sai com 0 quando o Goal fecha, 1 em falha e 3 nas demais paradas (como `ocupado` e `somente_leitura`).
- **Uma chamada por Goal.** A trava `orquestrar.trava` (`orquestrador/trava_do_goal.py`) é criada com `O_CREAT | O_EXCL` e guarda o PID, a máquina e o início. A segunda chamada para em `ocupado`. A trava de um PID que morreu nesta máquina é liberada na chamada seguinte, e a de outra máquina só o humano libera. `--status` e `--rastro` não pedem a trava.
- **Estado em disco.** `<pasta do banco>/orquestrar/<goal>/` guarda o clone, os streams das sessões, os patches, o settings do hook, a salvaguarda e a trava. O clone sai quando o Goal fecha, e a branch do Goal fica no repositório do humano.
- **Custo.** Cada invocação vira uma linha de telemetria (ver "Hooks e telemetria"). O orçamento por Goal é `--orcamento-usd` (padrão 30) e vai a cada sessão como `--max-budget-usd`.

### Modelos e sessões de papel

Cada papel tem a sua flag: `--modelo-planejador`, `--modelo-aceite`, `--modelo-executor`, `--modelo-revisor`, `--modelo-verificador`, `--modelo-marco`, `--modelo-conferencia` e `--modelo-segunda_opiniao`. O padrão é `opus`, menos o aceite, o marco, a conferência e a segunda opinião, que são `sonnet`. A fatia que corrige um bloqueante tem a flag dela, `--modelo-correcao` (padrão `opus`), e não segue o `--modelo-executor`. A sessão roda com o prompt do papel (`orquestrador/prompts/`, cada um abaixo de 5 KB) em `--append-system-prompt-file`, o schema em `--json-schema` (conferido de novo em código, e a saída que não confere volta à mesma sessão por `--resume`, uma vez), sem servidor MCP (`--strict-mcp-config`) e sem os hooks, skills e subagentes do usuário (`--setting-sources project`). O modo de permissão é `--permissao` (padrão `bypassPermissions`), e os limites são `--tempo-limite` (60 min por sessão) e `--tempo-limite-suite` (30 min).

### Saber onde está

- `--status` mostra onde o Goal está, o modo e de onde ele veio, o custo, as pendências e os aprendizados do Goal.
- `--rastro` responde, por critério: que testes de aceite o provam e em que commit do aceite, que fatias o cobrem, que verificação o julgou por último (com a marca de conferência) e que `Achado` o fere (`orquestrador/rastro.py`). Quando o Goal tem aprendizado, os dois trazem "Aprendizados do Goal: N", um por linha, com o id, a afirmação e o estado (`promovido`, ao Projeto; `retirado`, na verificação que o retirou; ou `por promover`). A rota `/api/rastro` da web devolve o mesmo dado, com a chave `aprendizados`.
- **A `Evidence` é conferida na leitura** (`orquestrador/conferencia_da_evidencia.py`). A verificação, a revisão de risco e o rebase afirmam o que o código era num commit. Quem as lê pergunta ao git se os arquivos afirmados mudaram até a ponta da branch: `vigente`, `desatualizada` (com os arquivos), `sem_ancora` ou `nao_conferida` (sem repositório à mão, como a `Evidence` das sessões MCP). A marca aparece no `--status`, no `--rastro`, na vista e na web, e o briefing da conferência entrega os pareceres que não valem mais como histórico.

### A trava do git

O agente não escreve no git: quem commita é o orquestrador, no clone, depois da suíte. São cinco camadas (`orquestrador/trava_do_git.py`):

1. **O hook PreToolUse** (`orquestrador/hook_do_git.py`), que a sessão recebe por `--settings`. Ele lê o comando Bash inteiro e acha o git depois de `&&`, `;` e `|`, em subshell, dentro de `bash -c`, atrás de `env`, `xargs` ou `timeout` e pelo caminho absoluto. Passam só as 16 leituras de `LEITURAS_DO_GIT` (`status`, `diff`, `log`, `show`, `blame`, `ls-files`, `rev-parse`, `grep` e outras oito), além do `branch` e do `tag` que listam, `stash list/show`, `remote -v` e `config --get/--get-all/--get-regexp/--get-urlmatch/--list` (ou `-l`). O resto sai com código 2 e o motivo no stderr.
2. **As regras de ferramenta** (`--disallowedTools`) negam o git de escrita pelo prefixo do comando. O disfarce escapa delas, e é o hook que o pega.
3. **O ambiente da sessão** aponta `core.hooksPath` para hooks `reference-transaction` e `pre-push` que abortam toda atualização de ref e todo push.
4. **A restauração do clone.** Antes de cada sessão o orquestrador guarda as refs e a configuração do clone, e depois a devolve como era. O commit que escapou volta à árvore com `reset --soft`, a ref criada some e a apagada volta.
5. **A foto do repositório do humano** (`orquestrador/foto_do_humano.py`), que não depende do texto do comando. Antes de cada sessão o orquestrador fotografa o repositório de onde o clone saiu e guarda fora dele o que a sessão poderia apagar (`orquestrador/salvaguarda_do_humano.py`); depois, separa a perda do avanço. A perda para o laço em falha, com o motivo `repositorio_do_humano_mexido` e os comandos que trazem o trabalho de volta. O avanço (o humano trabalhando ao lado) vira uma `Evidence`, e o laço segue.

O hook não se desliga por dentro da sessão: o settings é regravado antes de cada invocação, e o `.claude/` e os `CLAUDE.md` do clone voltam ao que o commit traz.

**Contra quem a trava existe.** Ela existe contra o agente que erra sem querer, o que commita por conta própria ou roda `checkout -- .` para "limpar" a área. Não é fronteira de segurança contra um agente que age de propósito: as sessões rodam com `bypassPermissions`, no usuário de quem chamou, e quem roda `python -c` roda qualquer coisa. Contra esse agente a resposta é isolar no sistema operacional, e o Graphow não faz isso. O hook não lê o git chamado por interpretador, script, `make` ou teste. Para esses casos ficam o ambiente da sessão, a restauração do clone e a foto. O que só dispara com intenção de burlar, ou com duas falhas independentes na mesma janela, é limite conhecido e não ganha código.

---

## Memória em camadas

O grafo guarda a memória em três camadas, e a Sessao é onde ela nasce.

| Camada | O que é | Como chega ao agente |
| :--- | :--- | :--- |
| Curto prazo | A vista sob orçamento: alvo, decisões, dúvidas, vizinhança | `ler_vista`, `expandir_no`, `buscar` |
| Médio prazo | O fechamento da sessão encerrada, ou do Goal que o laço integrou (decisões vigentes, dúvidas abertas, último artefato ou commit), e a condensação em prosa | `ler_vista` numa Sessao encerrada ou num Goal fechado abre pelo fechamento |
| Longo prazo | O `Aprendizado`, com origem obrigatória e alcance | A seção Aprendizados Aplicáveis da vista, e o SessionStart |

**A Sessao nasce na primeira escrita.** O hook não cria nó. A primeira ferramenta de memória que a sessão chama para gravar (`registrar_evidencia`, `registrar_aprendizado` ou `registrar_decisao`) cria a `Sessao`, com o papel humano, no mesmo lote, pendurada por `contem` no `Projeto` do repositório (que nasce no lote se ainda não existe). A sessão que só lê, ou que não grava, fica só na telemetria. O que a sessão grava pende dela por `produz`. O hook de fim marca `concluida` na `Sessao` que existir, e o de início a reabre na retomada.

**Um Projeto por repositório.** O Projeto que o hook criou para uma pasta é o Projeto do repositório (`projection/projeto_do_repositorio.py`: `GRAPHOW_PROJETO`, depois a propriedade `repositorio`), e um worktree do git conta como o repositório principal. A memória e os Goals ficam nele.

**Alcance: Projeto e global.** O `Aprendizado` vale onde nasceu. Promovido, passa a valer para todo Goal e sessão do Projeto (`vale_para`). O alcance `global` só o humano escreve, na tela. O `vale_para` que o banco antigo guarda para um `Setor` continua lido e vale para o Projeto que o contém (`context/alcance_do_aprendizado.py`). A escrita nova só aceita o Projeto.

**Promoção.** Depende do modo (ver "Dois modos"): no autônomo, outra sessão promove com `promover_aprendizado`; no supervisionado, o dono promove na tela de Memória. A promoção grava `promovido_por`, `promovido_por_papel` e `promovido_na_sessao`. O laço também promove, mas só ao Projeto do Goal e só no autônomo (ver "O laço e a memória").

**Condensação e consolidação são projeção.** Nenhuma `Task` nasce para pedir memória, e o motor reativo que as abria saiu. O pedido é calculado do estado (`context/pendencias_de_memoria.py`) e aparece no SessionStart e na tela de Memória:

- **Sessão por condensar:** uma `Sessao` `concluida`, com trabalho registrado e sem condensação. `condensar_sessao` guarda o corpo em prosa e as origens na própria `Sessao`. Uma condensação nova vira a que a vista mostra, e a anterior fica no log.
- **Alcance por consolidar:** o Projeto, ou o global, com mais de 12 aprendizados vigentes (`LIMITE_DE_VIGENTES_POR_ALCANCE`). Quem consolida registra um aprendizado por tema, com `substitui` apontando os absorvidos.
- **Aprendizados por promover:** os vigentes que ainda esperam promoção, com a regra do modo. `graphow aprendizados-por-promover [--projeto <id>]` lista, por Projeto, o que a tela de Memória mostra como por promover, com a origem de cada um e quem o registrou, e diz como promover. Só lê. Não há gesto de descartar proposta: a conferência a retira (`retirado_na_verificacao`), ou a tela a vence pelo `valido_ate` no passado.

**O laço e a memória.** Nenhum agente escreve no grafo: o verificador propõe e o orquestrador grava.

- **Propor.** As propostas da caçada e da conferência do marco final (ver "Verificação, gravidade e correção") viram `Aprendizado` que o Goal contém, derivado da origem citada, no lote da verificação. Fora do marco final são descartadas, e a `Evidence` guarda quantas foram.
- **Ler.** Toda sessão de papel recebe, depois do briefing e só na primeira invocação, o bloco "Aprendizados que alcançam o Goal": os vigentes promovidos ao Projeto do Goal (o promovido a um `Setor` legado conta como o Projeto que o contém) e os globais, do mais novo para o mais antigo, cada um com o id. Até 4.000 caracteres vão com o "como aplicar", e o resto só com a afirmação. Um Projeto nunca recebe o aprendizado de outro sem a promoção global, e o bloco diz que o pedido do humano vence o que o contradiz (`orquestrador/aprendizados_do_goal.py`).
- **Promover.** No autônomo, o lote que fecha o Goal leva um `vale_para` de cada proposta ao Projeto do Goal, com `promovido_por`, `promovido_por_papel` e `promovido_no_goal` (`orquestrador/promocao_do_goal.py`). O kernel só o aceita nesse lote, do aprendizado do próprio Goal ao Projeto acima dele (`kernel/portas_da_memoria.py`), e o laço nunca escreve `alcance`. A proposta retirada pela conferência não é promovida. No supervisionado o fechamento não promove, e o Goal cancelado ou parado em falha também não: as propostas esperam o dono.
- **Consolidar.** Na caçada, se o Projeto do Goal passa de 12 vigentes ou se o arquivo de conhecimento passaria de 8 KB, e nenhum vigente tem substituto à espera de promoção, o briefing pede a consolidação e lista os vigentes. A proposta com `substitui` absorve ao menos dois vigentes do Projeto (nunca o global nem o de outro Projeto), e o kernel abre duas portas estreitas para ela: o `substitui` ao vigente e o `deriva_de` às origens dele. O gatilho conta os vigentes de antes do fechamento: um Projeto pode passar do limite num Goal e só consolidar no seguinte. No supervisionado o absorvido vale até o dono promover.
- **O arquivo.** O arquivo de conhecimento do repositório é projeção: ninguém o edita à mão, e o próximo fechamento o regrava. Leva os vigentes promovidos ao Projeto, do mais novo para o mais antigo, com o "como aplicar" até 8 KB (8.192 bytes), depois só a afirmação, e no fim "e mais N aprendizados". O commit do fechamento, no autônomo, leva também o que o fechamento vai promover. O briefing do laço lê o grafo, e não o arquivo. `graphow conhecimento-gerar [--repo <pasta>]` o grava a partir do Projeto do repositório e recusa, sem criar nada, o repositório sem Projeto. Com `--conferir` não grava: diz se está em dia e sai com 1 se não (a edição à mão aparece como diferença). O `notas-gerar`, ao contrário, escreve um diretório com tudo que foi promovido, de todos os alcances.

**A vista leva a memória.** A seção Aprendizados Aplicáveis (`context/aprendizados_aplicaveis.py`) junta, do mais barato ao mais caro: a herança pela hierarquia, o casamento léxico (em ao menos duas palavras, dentro do mesmo Projeto) e, se injetado, um índice semântico (nulo por padrão, sem dependência). Só o que casa com o alvo vai inteiro, até cinco por herança; o resto vai só com a afirmação, e `expandir_no` traz o resto. Sob aperto de orçamento, a memória encolhe antes do que governa a tarefa.

**Esquecer é marcar.** `substitui` entre aprendizados deixa o antigo no grafo, marcado, e a vista carrega só o vigente. Enquanto o substituto não é promovido, o antigo segue valendo. Uma `Evidence` nova que `contradiz` o aprendizado o marca como contradito, e `valido_ate` tira o vencido.

**O acervo de notas é projeção.** `graphow notas-gerar` renderiza um diretório de Markdown a partir dos aprendizados promovidos, uma nota por aprendizado, com a origem lida das arestas `deriva_de`. O grafo é a fonte, e `--conferir` acusa a nota escrita à mão.

---

## Hooks e telemetria

`graphow harness` é a porta pela qual os hooks do ambiente falam com o grafo. O hook não cria nó.

- **`SessionStart`** (`--fase inicio`) abre, em `telemetria_de_sessoes`, a linha da sessão do humano e imprime a **vista de retomada** (`harness/retomada.py`), que o ambiente injeta no contexto do agente: o Projeto do repositório e o id da sessão, os Goals e as dúvidas abertos, os aprendizados que valem para o Projeto, o que a sessão anterior com trabalho deixou, o que a memória pede (sessões por condensar, alcances por consolidar, aprendizados por promover) e o protocolo de memória. Num repositório sem Projeto, imprime só o id da sessão e o protocolo.
- **`SessionEnd`** (`--fase fim`) fecha a linha da telemetria com os tokens, o modelo e os turnos lidos da transcrição, e marca `concluida` na `Sessao` que existir.

O id da sessão chega no JSON da entrada padrão, nunca por variável de ambiente: `--entrada-hook` o lê. Fora de um hook, `--sessao` o declara à mão (os dois são exclusivos, e um é obrigatório). A fiação está em [`.agents/hooks/graphow_harness_hooks.json`](.agents/hooks/graphow_harness_hooks.json), e `graphow setup --escrever-settings` a grava no `~/.claude/settings.json` com o caminho absoluto do executável.

**Telemetria.** A tabela `telemetria_de_sessoes`, no mesmo banco e fora do grafo, tem uma linha por sessão: o Goal, o papel, a fatia, a tentativa, o modelo, os instantes, o custo, os tokens, os turnos, o estado e, nas sessões do humano, a raiz do repositório. As sessões `claude -p` do orquestrador usam a mesma tabela: a linha nasce `em_andamento` antes de a sessão abrir e fecha com o resultado, e a que ficou aberta porque o processo caiu é recuperada do stream na chamada seguinte. O total do Goal soma, por sessão, o último custo declarado, porque o `--resume` traz o acumulado.

---

## Interface web

`graphow web` escuta em `127.0.0.1:8000` por padrão (`--host`, `--port`). O canvas fica no centro, com a moldura em volta.

- **Explorador** (lateral esquerda): a árvore Projeto, Goal e sessão, com a raiz **Legado** à parte; a **busca**, os **marcadores** e a **Memória**.
- **Abas** no centro: cada uma abre o grafo num escopo (tudo, um Projeto, um Goal, uma Sessao), no modo Grafo ou Quadro (as tarefas por objetivo e status). O cartão de cada nó mostra o estado do tipo dele.
- **Lateral direita:** propriedades, conexões, impacto, linhagem e a vista do nó com um orçamento de tokens à escolha; embaixo, o **histórico** do log, com o calendário e a viagem no tempo em modo somente leitura. Numa `Evidence`, a conferência dela na ponta da branch do Goal; num `Criterio`, o bloco Rastro.
- **Memória:** os aprendizados do Projeto, com origem, alcance e as marcas de substituído e contradito; as sessões; e as pendências (sessões por condensar, alcances por consolidar, aprendizados por promover). Promover fica a um clique, e a tela promove como o dono, inclusive para o global.
- **Configurações:** o `modo` de cada Projeto e o modo gravado em cada Goal aberto, com a origem dele.
- Ainda: o console de patch do humano, a comparação de ramos e forks, e o auto-layout em blocos (testado em `tests/web/js`, por `node --test`).

| Rota | Para quê |
| :--- | :--- |
| `GET /api/canvas` | O grafo num escopo (`projeto`, `goal`, `sessao`, `setor`), com os recortes `colapsar`, `escopo=ativo&raio=` e `vista=caminho_critico`. O livro-razão é o padrão, e o legado só vem com `legado=1` |
| `GET /api/busca` | Busca ranqueada sobre o ramo, na mesma ordem do `buscar` do MCP |
| `GET /api/ontologia` | Os tipos da escrita (`tipos_no`) e os legados (`tipos_legados`), lidos do `SchemaGate` |
| `GET /api/memoria`, `POST /api/memoria/aprendizados`, `POST /api/memoria/promocoes` | A memória por Projeto (`projeto_id`), o registro e a promoção pelo humano |
| `GET /api/modos`, `PUT /api/projetos/<id>/modo` | O modo de cada Projeto e a escrita dele |
| `GET /api/rastro?goal=<id>` | O rastro de cada critério, o mesmo dado do `--rastro` |
| `GET /api/timeline`, `/api/lineage`, `/api/diff`, `/api/branches` | O histórico, a linhagem causal, a diferença entre ramos e os ramos |
| `GET /api/sse` | O tempo real: os eventos que o kernel aceita |
| `POST /api/nodes`, `/api/edges`, `/api/forks`; `PUT /api/nodes`, `/api/layout`; `DELETE /api/elements` | A escrita do humano, sempre pelo kernel, sob a identidade do servidor |

---

## Leitura sob orçamento

O agente não recebe o grafo inteiro. `ler_vista` devolve um recorte do alvo sob `orcamento_tokens`: no Projeto, os Goals e as sessões com memória; no Goal, os critérios com o estado, as decisões, as fatias com o commit, a última verificação (com a conferência dela), os achados abertos e as dúvidas abertas; numa Sessao encerrada, o fechamento; num Goal que o laço fechou, a seção de fechamento dele, que abre a vista: o balanço, as decisões vigentes, as dúvidas abertas, as restrições, o último commit, a verificação final e os aprendizados que o Goal deixou, cada um com `promovido a <Projeto>` ou `espera promocao`. Na vista do Projeto, cada Goal fechado ganha uma linha recuada com a data, o commit, a verificação final e a contagem de aprendizados (`context/fechamento_do_goal.py`). Quando o orçamento aperta, uma escada de degradação (`context/corte.py`) tira primeiro o contexto, encolhe a memória para a afirmação, depois o apoio e só no fim a vizinhança, e a resposta traz `vizinhos_expansiveis` para o agente pedir o que faltou.

Três recortes, todos resolvidos no servidor, deixam o grafo caber na tela e no orçamento: o **rollup** de subárvore (`projection/rollup.py`, calculado uma vez por commit), o **escopo ativo** (`escopo="ativo"`, o que está perto de tarefa aberta ou dúvida aberta) e o **caminho crítico** (quem participa de dependência declarada). A resposta do canvas diz quantos nós ficaram de fora e por qual filtro. `graphow medir-escala` mede, no banco aberto, o peso do canvas por recorte, o custo de achar trabalho aberto e o custo de uma busca.

---

## Instalação

**Pré-requisitos:** Python 3.11 ou mais novo e o [Claude Code](https://claude.com/claude-code), para a memória, o gerente e as sessões `claude -p` do `graphow orquestrar` (o executável vem de `GRAPHOW_CLAUDE` e, depois, do PATH).

**1. Instalar o pacote.** A instalação é editável e a partir de um checkout, porque o `graphow setup` copia as skills de `.agents/`, que não vão dentro do pacote. Os prompts do orquestrador vão dentro dele.

```bash
git clone https://github.com/DavidLeati/graphow.git
cd graphow
python -m venv .venv
.venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"         # [dev] traz o pytest; sem testes, basta "pip install -e ."
```

**2. Ligar o graphow ao Claude Code.**

```bash
graphow setup --escrever-settings
```

| O quê | Para onde |
| :--- | :--- |
| As skills `graphow-mcp` e `graphow-gerente` | `~/.claude/skills/` |
| Remove as cópias obsoletas da orquestração por subagentes: a skill e os sete subagentes `graphow-*.md` | `~/.claude/skills/`, `~/.claude/agents/` |
| Os hooks `SessionStart` e `SessionEnd`, com o caminho absoluto; tira o `SubagentStop` antigo | `~/.claude/settings.json` |
| As permissões de leitura do servidor da sessão (`ler_vista`, `expandir_no`, `buscar`, `questoes`) | `~/.claude/settings.json` |

O caminho absoluto torna o setup confiável: com o pacote num venv, o `graphow` só está no PATH de quem ativou o venv, e o app desktop não o acha. A mescla preserva o que já está no `settings.json`, troca o hook do harness em vez de duplicá-lo e guarda o anterior em `settings.json.graphow.bak`. Sem `--escrever-settings`, o setup não toca no arquivo e imprime o bloco para colar.

**3. O que segue manual.** Registrar o servidor MCP da sessão principal, uma vez por usuário (o setup imprime o comando pronto): `claude mcp add --scope user graphow -- "<executável>" mcp --papel humano --autor <você>`. Depois, reiniciar o Claude Code e conferir a linha `Banco:` que o hook de início imprime: a sessão, os hooks e o `graphow orquestrar` precisam usar o mesmo banco (`graphow banco-info`). Nada precisa existir no grafo antes.

**4. Atualizar.** As cópias em `~/.claude` não se atualizam sozinhas. Depois de cada `git pull`, rode o setup de novo; `graphow setup --conferir` diz se envelheceram (sai com 1 se sim). Para casos fora do padrão há `--claude-dir`, `--executavel`, `--autor` e `--origem`.

**O banco.** Por padrão fica no diretório de dados do usuário, e `--db` ou `GRAPHOW_DB` o trocam (a precedência é o argumento, a variável e o diretório de dados). O localizador (`storage/localizador_banco.py`) marca o caminho que cai numa pasta de sincronizador de nuvem, que não conhece transação e pode corromper o log. `GRAPHOW_PROJETO=<id>` declara o Projeto de um repositório, e `GRAPHOW_SHELL` escolhe o bash que roda a suíte do Goal.

---

## Guia de uso

### Linha de comando

```bash
# Onde o banco vive, e inicializar
graphow banco-info
graphow init

# Resumo do grafo (--legado lista também os tipos legados)
graphow print
graphow print --legado

# Abrir o servidor MCP da sessão do humano (o único papel que abre servidor)
graphow mcp --papel humano --autor david

# Conduzir um Goal de uma spec num repositório (supervisionado por padrão)
graphow orquestrar --spec docs/pedido.md --repo .
graphow orquestrar --spec docs/pedido.md --repo . --modo autonomo --orcamento-usd 10

# A branch do Goal que já existe com commit que não é dele é recusada; --adotar-ramo a aceita
graphow orquestrar --spec docs/pedido.md --repo . --ramo graphow/relatorio --adotar-ramo

# Conduzir o Goal que o gerente gravou, aprovar o plano e ver onde ele está
graphow orquestrar --goal goal-relatorio --repo .
graphow orquestrar --goal goal-relatorio --aprovar-plano
graphow orquestrar --goal goal-relatorio --status

# Por critério: os testes e o commit do aceite, as fatias, a verificação que o atestou e os achados
graphow orquestrar --goal goal-relatorio --rastro

# As saídas do humano, cada uma uma Decision dele, sempre com o motivo
graphow orquestrar --goal goal-relatorio --recusar-plano --motivo "o README fica para outro Goal"
graphow orquestrar --goal goal-relatorio --refazer-aceite C3 --motivo "o teste exige ponto, a spec aceita virgula"
graphow orquestrar --goal goal-relatorio --descartar-achado achado-goal-relatorio-v4-1 --motivo "aceito o risco"
graphow orquestrar --goal goal-relatorio --mais-ciclos 1 --motivo "falta so a borda do CRLF"
graphow orquestrar --goal goal-relatorio --retirar-criterio C4 --motivo "o CSV fica para o proximo Goal"
graphow orquestrar --goal goal-relatorio --cancelar --motivo "o pedido mudou"

# Ciclos de correção por marco (padrão 2) e o modelo de cada tipo de verificação
graphow orquestrar --spec docs/pedido.md --repo . --modo autonomo --ciclos-de-correcao 0
graphow orquestrar --goal goal-relatorio --modelo-verificador opus --modelo-marco sonnet --modelo-conferencia sonnet
graphow orquestrar --goal goal-relatorio --modelo-correcao sonnet

# Os hooks de sessão (chamados pelo ambiente)
graphow harness --fase inicio --entrada-hook
graphow harness --fase fim --sessao sess-01 --resumo "3 tarefas concluidas"

# Instalar skills, hooks e permissões no Claude Code, e conferir se estão em dia
graphow setup --escrever-settings
graphow setup --conferir

# Instalar só as skills, em outro diretório
graphow skill-instalar --destino ~/.claude/skills

# Projetar os aprendizados promovidos em notas Markdown, e conferir o acervo
graphow notas-gerar --destino notas
graphow notas-gerar --destino notas --conferir

# O que espera promoção, por Projeto (só lê), e o arquivo de conhecimento do repositório
graphow aprendizados-por-promover
graphow aprendizados-por-promover --projeto proj-relatorio
graphow conhecimento-gerar --repo .
graphow conhecimento-gerar --repo . --conferir

# Medir o peso do grafo que está no banco
graphow medir-escala

# O catálogo gerado do código
graphow docs-gerar
graphow docs-gerar --conferir

# Trazer um banco antigo, preservando a origem intacta, e reparar sequências repetidas no log
graphow migrar-banco --origem "C:/caminho/antigo/graphow.db"
graphow reparar-sequencias

# A interface web
graphow web --port 8000
graphow --spans spans/graphow.ndjson web
```

### Uso programático

```python
from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.kernel.composicao import abrir_kernel_sqlite
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.mcp.identidade_sessao import IdentidadeSessaoMCP
from graphow.mcp.server import GraphowMCPServer

# O kernel pela raiz de composição
store, kernel = abrir_kernel_sqlite("graphow.db")

# O humano cria o Projeto e o Goal sob ele: o Goal precisa da aresta de contenção
proposta = PropostaPatch.criar(DadosPropostaPatch(
    autor="david",
    papel=PapelAutor.HUMANO,
    operacoes=[
        ItemPatch(op=OperacaoPatch.ADD, path="/nos/proj-1", value={"id": "proj-1", "tipo": TipoNo.PROJETO.value, "rotulo": "Repositorio"}),
        ItemPatch(op=OperacaoPatch.ADD, path="/nos/goal-1", value={"id": "goal-1", "tipo": TipoNo.GOAL.value, "rotulo": "Somar"}),
        ItemPatch(op=OperacaoPatch.ADD, path="/arestas/e-1", value={"id": "e-1", "origem_id": "proj-1", "destino_id": "goal-1", "tipo": TipoAresta.CONTEM.value}),
    ],
    justificativa="Primeiro Goal do repositorio",
))
assert kernel.submeter_patch(proposta).sucesso is True

# A vista sob orçamento de tokens; o papel vem da identidade da sessão
servidor = GraphowMCPServer(kernel, IdentidadeSessaoMCP.criar("david", "humano"))
vista = servidor.executar_ferramenta("ler_vista", {"id_alvo": "goal-1", "orcamento_tokens": 1000})
print(vista["conteudo"])
```

Um lote que cria um tipo legado, como `Setor`, volta recusado com o modo de falha `tipo_legado`.

---

## Legado e banco antigo

A fase 4 tirou da escrita cinco tipos de nó e o que girava em torno deles, e nenhum banco precisa de migração para abrir. O replay não passa pelos portões e converte o texto gravado nos enums, então nenhum enum perdeu membro, nenhuma tabela foi apagada e nenhum evento foi reescrito. O banco antigo segue abrindo.

| Tipo legado | Use no lugar |
| :--- | :--- |
| `Setor` | O `Projeto` do repositório. A `Sessao` pende dele por `contem`, e o `vale_para` gravado para um Setor vale para o Projeto que o contém |
| `Note` | `Evidence` para o fato, `Decision` para a escolha e `condensar_sessao` para o resumo. A `Note` de condensação antiga segue lida |
| `Constraint` | Um `Criterio` sob o Goal, ou uma `Decision` com `tipo: restricao`. A `Constraint` dos Goals antigos segue legível |
| `Run` | A telemetria da sessão, que não é nó do grafo |
| `Governanca` | A propriedade `modo` do Projeto. O nó e a propriedade antigos seguem lidos, e a conversão vive em `core/modo_do_projeto.py` |

Sobre eles, o que vale:

- **Criar é recusado** a todo papel, com `tipo_legado` e a mensagem que diz o que usar. Ler, editar uma propriedade e remover seguem aceitos, e o humano apaga o Projeto antigo em cascata.
- **Fora do caminho comum.** O canvas, a busca e a vista deixam o legado de fora e o mostram à parte (`legado=1`, a raiz Legado, `graphow print --legado`).
- **O servidor MCP** perdeu 17 ferramentas: as de JSON Patch, de tarefa, de criar e excluir Projeto, Setor e Sessao, e as de governança. O log antigo as cita, e o servidor não as conhece mais (`tests/compat/ferramentas_removidas.py` guarda os nomes).
- **A governança configurável, o papel de arbitragem, o escopo governado e o motor reativo** saíram. O que gravaram segue no log e é lido.
- **Goal conduzido nas fases 1 a 3** (tem a `Sessao` `orq-sessao-<goal>`) fica só para leitura: `--status` e `--rastro` valem, e a chamada que escreveria nele para com `somente_leitura`.

`tests/compat` prova isso sobre um recorte anonimizado de um banco real (`tests/compat/dados`): a abertura não grava evento, as 52 promoções para Setor do recorte seguem valendo para o Projeto, a vista, o canvas e a memória leem o legado, e os Goals das fases anteriores seguem legíveis.

---

## Bancada

`graphow bancada` mede defeito entregue, que a vista não mede. Ela roda do zero as três demandas do laboratório de 10/10/2026 (uma CLI de reservas, uma CLI de estoque e uma API em Node) por uma arquitetura, audita cada entrega com o mesmo prompt e as mesmas sondas, e compara com a linha de base. As arquiteturas registradas são a `enxuta` (o controle: uma sessão com o processo fixo) e a `orquestrar` (o `graphow orquestrar` em modo autônomo). Custo, tokens e minutos saem do stream-json e das transcrições; critérios, sondas e bloqueantes saem da linha `PLACAR:` do auditor.

```bash
graphow bancada rodar --arquitetura enxuta --projeto estoque-loja --saida ../bancada-saida
graphow bancada rodar --arquitetura orquestrar --projeto todos --saida ../bancada-saida
graphow bancada rodar --arquitetura orquestrar --projeto estoque-loja --saida ../bancada-saida --memoria-de ../bancada-saida/orquestrar-estoque-loja-20261011-153000
graphow bancada auditar --execucao ../bancada-saida/enxuta-estoque-loja-20261011-153000
graphow bancada historico --execucao ../bancada-saida/orquestrar-estoque-loja-20261011-153000
graphow bancada placar --saida ../bancada-saida
graphow bancada medir-laboratorio --laboratorio ../graphow-lab
```

**Memória entre execuções.** `--memoria-de <pasta da execução anterior>` (só na arquitetura `orquestrar`, repetível, uma pasta por projeto) copia o banco dessa execução para a nova antes do laço, sem abrir o original, e roda o Goal novo no mesmo Projeto dela: o id do Projeto chega ao laço por argumento, porque as execuções de uma rodada correm em threads do mesmo processo. A pasta tem de ser de uma execução `orquestrar` do mesmo projeto, com o banco e o `orquestrar.json`, ou a bancada recusa a rodada antes de criar qualquer pasta. Com `--projeto todos`, só herdam os projetos que têm pasta. As sessões e o custo contados são só os do Goal novo. A execução registra `memoria` (a pasta, o projeto e os vigentes do começo) em `execucao.json`, e a CLI imprime uma linha com isso. A bancada não aceita `--modelo-*`.

O `rodar` mede também o **histórico** da entrega (`bancada/historico.py`): num clone, faz checkout de cada commit que a branch ganhou depois da semente e roda a suíte do plano. Cada commit conta como verde, como vermelho esperado (o do trailer `Graphow-Aceite: vermelho`) ou como vermelho inesperado. O histórico verde commit a commit se mede aqui, porque o rebase roda a suíte só na ponta refeita. As sessões `claude -p` passam por `graphow.sessoes`, o caminho único que acha o executável e dá a cada execução um banco próprio: os hooks nunca escrevem no banco do usuário. Os dados (sementes, specs, sondas, prompts e a linha de base) vivem em [`bancada/`](bancada/), e o [`bancada/README.md`](bancada/README.md) diz o que cada número significa, quanto uma rodada custa e como ler o placar.

---

## Documentação gerada

O catálogo técnico em [`docs/`](docs/) não é mantido à mão: `graphow docs-gerar` o deriva da árvore sintática do código, e `graphow docs-gerar --conferir` sai com 1 se estiver desatualizado. Documentação escrita à mão diverge do código em silêncio: o projeto já teve três contagens diferentes de ferramentas MCP.

- [`docs/INDEX.md`](docs/INDEX.md): o mapa, com os pilares, o roteamento por intenção, as regras de engenharia e o inventário das alas.
- [`docs/setores/`](docs/setores/): um dossiê por pacote, com os módulos, as classes, as assinaturas e as constantes.
- [`docs/ONTOLOGY.md`](docs/ONTOLOGY.md): a especificação da ontologia, escrita à mão: princípios, tipos, arestas, papéis, portões humanos e legado.

A única parte escrita à mão do catálogo é o texto de missão de cada ala, em `DEFINICOES_DE_SETOR` ([`src/graphow/documentacao/setores.py`](src/graphow/documentacao/setores.py)). O verificador de guias passa todo comando `graphow` das skills, dos hooks e deste README pelo analisador real da CLI e recusa o exemplo que não roda. `tests/qualidade/test_documentacao_alinhada.py` compara `docs/` com o que o código produziria agora e confere este README: a contagem e os nomes das ferramentas, os arquivos e links que ele cita, e que ele não volte a descrever o que a fase 4 tirou.

---

## Qualidade e testes

O código segue regras que testes em `tests/qualidade/` conferem por AST: até 400 linhas por arquivo e 30 por função, aninhamento até 2, até 3 parâmetros posicionais, 100% tipado, nenhum `except Exception` e dataclasses imutáveis (`frozen=True`).

```bash
# A suíte inteira (longa: o grosso está em tests/orquestrador)
pytest tests/

# A qualidade do código e a documentação alinhada
pytest tests/qualidade tests/documentacao

# O recorte do banco real e a compatibilidade com o legado
pytest tests/compat

# O JavaScript da web
node --test tests/web/js/*.test.mjs

# O catálogo gerado em dia
graphow docs-gerar --conferir
```

Rode uma suíte por vez na máquina.

---

## O que sobra depois da fase 5

A memória em camadas está ligada ao laço: o verificador propõe, o fechamento promove no autônomo, as sessões de papel leem os aprendizados e o repositório leva o arquivo de conhecimento. O que não existe ou não foi medido:

- **A utilidade dos aprendizados.** O caminho existe, da proposta ao briefing do Goal seguinte, e os testes o provam com o `claude` falso. Nenhuma sessão real nem rodada da bancada com `--memoria-de` mediu se eles ajudam, e o bloco que cada sessão recebe custa tokens que ninguém mediu.
- **O supervisionado não promove no fechamento.** A promoção é do dono, na tela, e a promoção global é sempre dele.
- **Não há gesto de descartar proposta.** A conferência retira a pendente que as correções tornaram falsa, mas a que passa vai promovida no autônomo, e só a curadoria ou uma consolidação a corrige depois.
- **A consolidação chega um Goal depois.** O gatilho conta os vigentes de antes do fechamento, e sem proposta válida do verificador nada sai.
- **A bancada herda o banco, não o arquivo.** Não há `--conhecimento <arquivo>`, e a bancada não aceita `--modelo-*`.

---

## Licença

Distribuído sob a licença MIT. Consulte `LICENSE`.
