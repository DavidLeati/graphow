# Graphow 🌐

> **Substrato Bilateral de Grafo Agêntico para Coordenação Humano-IA**  
> *Common Ground compartilhado, governança em 4 portões (PatchBoard), log append-only determinístico (ActiveGraph) e divulgação progressiva com orçamento de tokens.*

---

## 📌 Visão Geral

O **Graphow** é uma plataforma de estado compartilhado (*common ground*) que atua como substrato bilateral para coordenação estruturada entre pessoas e agentes autônomos de Inteligência Artificial.

Desde a fase 1 da reestruturação, **quem coordena é código**: `graphow orquestrar` conduz um `Goal` num laço que planeja, escreve os testes de aceite, executa, verifica e fecha, e os LLMs entram só onde há julgamento, cada um numa sessão `claude -p` nova (o planejador, o autor de aceite, um executor por fatia, o revisor da fatia de risco e o verificador adversarial de cada marco). Desde a fase 2, **o aceite está no centro**: o que prova que o Goal está pronto é escrito antes da implementação, por quem não implementa, atacado por um verificador em contexto novo a cada marco, e o kernel recusa fechar o Goal sem essa prova no commit atual. Desde a fase 3, **o git é o estado do trabalho**: toda entrega é um `Artifact` com o commit, a `Evidence` sobre código guarda o commit em que o fato foi visto e é conferida a cada leitura, e a base que andou ganha o rebase do orquestrador antes do fast-forward. Nenhum agente escreve no grafo: cada um devolve JSON validado por schema, e o orquestrador grava o livro-razão (com o papel `orquestrador`) e commita cada fatia numa branch do Goal. O grafo é o livro-razão da intenção do humano, das decisões e das verificações; o MCP fica para a sessão do humano, onde o gerente alinha a demanda.

O trabalho coordenado não precisa ser software. O mesmo grafo serve a uma pesquisa, a um relatório, a uma análise, a um planejamento ou a uma operação: o `Goal` é a intenção, as `Task`s entregam documentos, dados ou código, a `Evidence` diz de onde veio cada fato (um trecho de arquivo, uma URL, uma reunião) e a verificação confere a entrega contra os critérios de aceite (o critério de `checagem` é provado por uma lista que o verificador executa, e não por teste). A tarefa que é um gesto no mundo, como enviar um e-mail ou marcar uma reunião, tem entrega própria (`acao_externa`), e a política de governança diz se ela é da pessoa ou do agente. O que é próprio de código (testes, `git diff`, o commit de cada fatia, o rebase sobre a base que andou) entra como caso, quando a entrega é código.

A arquitetura do Graphow é fundamentada em quatro pilares inegociáveis:
1. **O Log é a Verdade (*ActiveGraph*):** Event store *append-only* (SQLite local-first ou memória), com o tempo do log como único eixo temporal; o grafo é uma projeção puramente determinística e reconstruível do zero absoluto via *event replay*.
2. **Caminho Único de Escrita (*PatchBoard*):** Humanos e IAs submetem mutações utilizando o mesmo protocolo JSON Patch ([RFC 6902](https://datatracker.ietf.org/doc/html/rfc6902)), avaliado rigorosamente por um **Kernel de 4 Portões**.
3. **Divulgação Progressiva (*Progressive Disclosure*):** Agentes de IA consom recortes de contexto otimizados sob orçamento estrito de tokens, expandindo nós vizinhos sob demanda.
4. **Linhagem Causal e Reversibilidade:** Rastreabilidade reversa do `Artifact` até a intenção raiz (`Goal`) pelo caminho mais curto, subindo por proveniência e decomposição e nunca por `depende_de` (pré-requisito não diz a que objetivo a tarefa pertence), com ramificações históricas (*forks*) registradas como ponteiro `(ramo_base, seq_corte)`, sem cópia de prefixo.

---

## 🏛️ Arquitetura do Sistema

```
  ┌────────────────────────────────────────────────────────┐
  │                 HUMANO (Canvas / REST / CLI)            │
  └──────────────────────────┬─────────────────────────────┘
                             │ Proposta JSON Patch (RFC 6902)
                             ▼
  ┌────────────────────────────────────────────────────────┐
  │   ORQUESTRADOR EM CÓDIGO (graphow orquestrar) e MCP    │
  │   da sessão do humano. Planejador, executor e          │
  │   verificador devolvem JSON; o orquestrador grava      │
  └──────────────────────────┬─────────────────────────────┘
                             │
                             ▼
  ┌────────────────────────────────────────────────────────┐
  │             KERNEL DE ESCRITA EM 4 PORTÕES             │
  │  1. SchemaGate     -> Validação Ontológica e Tipos     │
  │  2. RoleGate       -> Contratos de Permissão por Papel │
  │  3. InvariantGate  -> Ciclos DAG, Locks e Bloqueios    │
  │  4. WriteKernel    -> Transação Atômica & Commit       │
  └──────────────────────────┬─────────────────────────────┘
                             │
                             ▼
  ┌────────────────────────────────────────────────────────┐
  │            EVENT STORE APPEND-ONLY (SQLite)            │
  └──────────────────────────┬─────────────────────────────┘
                             │
                 ┌───────────┴───────────┐
                 ▼                       ▼
   ┌───────────────────────────┐   ┌───────────────────────────┐
   │    PROJEÇÃO EM MEMÓRIA    │   │      MOTOR REATIVO        │
   │  (GrafoReducer & View)    │   │  (Revisões, Alertas, Run) │
   └───────────────────────────┘   └───────────────────────────┘
```

---

## 🧩 Ontologia Formal em Duas Camadas

O Graphow adota uma ontologia formal rígida (detalhada na [Especificação Ontológica](docs/ONTOLOGY.md)) que separa navegação espacial do trabalho executivo:

### 1. Camada de Navegação (Containers Hierárquicos)
- **`Projeto`**: Raiz macro da iniciativa.
- **`Setor`**: Domínio ou subsistema técnico/funcional.
- **`Sessao`**: Janela de contexto temporal e transacional.
- **`Governanca`**: O singleton `governanca-global`, com a política de governança global (`preset` e `personalizada`). Raiz como o `Projeto`, sem arestas, e só o humano o cria, edita ou remove. A política de cada projeto mora na propriedade `governanca` do próprio `Projeto` (veja a seção Governança Configurável, abaixo).

### 2. Camada de Trabalho (Grafo de Intenção e Execução)
- **`Goal`**: Intenção ou objetivo de alto nível.
- **`Task`**: Unidade atômica de trabalho técnico.
- **`Decision`**: Decisão arquitetural ou técnica aprovada.
- **`Question`**: Dúvida ou ambiguidade que **bloqueia** uma tarefa.
- **`Constraint`**: Restrição inviolável que escopa objetivos e tarefas.
- **`Criterio`**: Critério de aceite do `Goal` (ontologia 1.7.0): código (`C1`), texto completo, tipo de verificação (`teste` ou `checagem`) e o estado que as verificações lhe dão (`pendente`, `atende`, `parcial`, `nao_atende`), com os testes de aceite que o provam.
- **`Achado`**: Problema que uma verificação achou, com a prova, o local e os critérios ou decisões que ele fere (`fere`). A gravidade é decidida por código: bloqueante quando fere algo com entrada de uso previsto, acompanhamento quando não fere nada ou quando a entrada é extrema e a segunda opinião concorda. Nunca vira `Note`.
- **`Artifact`**: Entregável concreto de código, documento ou configuração.
- **`Evidence`**: Dado empírico, benchmark ou prova que justifica decisões.
- **`Run`**: Registro de execução e telemetria de um modelo de IA.
- **`Note`**: Anotação livre, aviso reativo ou contexto efêmero. Com `acao: condensacao_de_sessao`, a condensação em prosa de uma sessão encerrada.
- **`Aprendizado`**: Memória de longo prazo, o que sobrevive ao projeto. Nasce com origem obrigatória (`deriva_de`) e só alcança outros projetos quando é promovido (`vale_para`, pelo humano ou pelo árbitro conforme a política; `alcance: global`, sempre pelo humano).

### 3. Matriz de Arestas Permitidas (14 Tipos)

Cada tipo de aresta tem **dono declarado**, e criar não é o mesmo poder que
remover: qualquer agente abre uma escalação com `bloqueia`, e só o humano a
retira. A tabela vive em `kernel/matriz_papeis.py`, o `RoleGate` a aplica no
portão, e um teste de estrutura confere que nenhum tipo ficou sem dono.

| Tipo de Aresta | Par Permitido (Origem $\rightarrow$ Destino) | Quem cria / quem remove | Semântica |
| :--- | :--- | :--- | :--- |
| **`contem`** | `Projeto` $\rightarrow$ `Setor`, `Setor` $\rightarrow$ `Sessao` | humano, sistema / humano | Hierarquia estrutural de navegação. |
| **`produz`** | `Sessao` $\rightarrow$ Nós de Trabalho | todos / humano | Criação de itens de trabalho no escopo da sessão. |
| **`ocorreu_em`** | `Run` $\rightarrow$ `Sessao` | humano, sistema / humano, sistema | Associação de execução agêntica à sessão. |
| **`decompoe`** | `Goal` $\rightarrow$ `Task`, `Task` $\rightarrow$ `Task` | humano, planejador | Decomposição hierárquica de tarefas. |
| **`depende_de`** | `Task` $\rightarrow$ `Task` | humano, planejador | Pré-requisito de execução (DAG acíclico estrito). |
| **`bloqueia`** | `Question` $\rightarrow$ `Task` | todos / **humano**, ou o árbitro com `responder_questao` | Bloqueia a conclusão da tarefa até a resolução do humano ou, conforme a política, do árbitro. |
| **`justifica`** | `Evidence` $\rightarrow$ `Decision` | humano, planejador, executor, revisor | Fundamentação empírica de decisões. |
| **`contradiz`** | `Evidence` $\rightarrow$ `Decision` / `Evidence` / `Aprendizado` | humano, executor, revisor | Registro de evidência conflitante; num `Aprendizado`, pedido de revisão. |
| **`substitui`** | `Decision` $\rightarrow$ `Decision`, `Task` $\rightarrow$ `Task`, `Aprendizado` $\rightarrow$ `Aprendizado` | humano, planejador; entre `Aprendizado`s também executor e revisor | Evolução e invalidação histórica. Entre aprendizados é consolidação: um que substitui vários. O substituído fica no grafo, marcado; a vista carrega só o vigente, e a linha do substituto diz quem ele absorveu. |
| **`escopa`** | `Constraint` $\rightarrow$ `Goal` / `Task`; `Criterio` $\rightarrow$ `Goal` | **humano**, ou o árbitro com `constraint` | Restrição mandatória sobre a execução; do `Criterio`, o critério de aceite do Goal. |
| **`fere`** | `Achado` $\rightarrow$ `Criterio` / `Decision` | **humano** (e o orquestrador, pelo contrato dele) | O critério ou a decisão que o achado toca: é por ela que o código o faz bloqueante. Nem a estrutura ilimitada a abre a agentes. |
| **`deriva_de`** | `Artifact` $\rightarrow$ `Task` / `Artifact`; `Evidence` $\rightarrow$ `Artifact` / `Task`; `Note` $\rightarrow$ `Task` / `Decision` / `Evidence` / `Artifact`; `Aprendizado` $\rightarrow$ `Evidence` / `Decision` / `Note` / `Artifact` / `Task`; `Achado` $\rightarrow$ `Evidence`; `Task` $\rightarrow$ `Achado`; `Artifact` $\rightarrow$ `Criterio` | humano, executor, revisor | Proveniência de artefatos, do achado (a verificação que o achou), da fatia de correção (o achado que ela corrige), do commit dos testes de aceite (o critério que eles provam), da evidência que avalia um trabalho, de notas reativas, da condensação de uma sessão e da origem de um aprendizado. |
| **`vale_para`** | `Aprendizado` $\rightarrow$ `Projeto` / `Setor` | **humano**, ou o árbitro com `promover_aprendizado` | Alcance de um aprendizado promovido: entra na vista de toda tarefa sob esse contêiner. Nem a estrutura ilimitada a abre a agentes comuns. |
| **`orienta`** | `Decision` $\rightarrow$ `Task` / `Goal` | humano, planejador | A decisão que vale para a tarefa ou o objetivo, herdada pela decomposição. Chega à vista de quem executa e de quem revisa mesmo tomada noutra sessão. O executor não a cria nem a remove: não mexe no que governa a própria tarefa. |

---

## 🛡️ Os 4 Portões de Governança (PatchBoard)

Toda mutação no grafo (seja humana ou de IA) é submetida via JSON Patch RFC 6902 e processada sequencialmente:

1. **Portão 1 — `SchemaGate`:** Sanitização estrita contra *prototype pollution* (`__proto__`, `constructor`, `__class__`), checagem de tipos e validação da tabela ontológica de pares válidos de arestas. Só aceita as formas que o conversor grava como elas são (`add`/`remove` em `/nos/<id>` e `/arestas/<id>`, `add`/`replace` em `/nos/<id>/rotulo`, `add`/`replace`/`remove` em `/nos/<id>/propriedades/<chave>`), sem segmento vazio (`//` ou `/` no final), e todo `add` cria um id novo, o mesmo do campo `id` do valor. Também confere a política de governança declarada (`preset` e `personalizada` do nó `Governanca` e da propriedade `governanca` do `Projeto`): preset ou gesto desconhecido, valor fora do domínio do gesto e um segundo nó `Governanca` com id diferente de `governanca-global` caem com `estrutura_incompleta`, e nenhuma aresta toca o `Governanca`. Antes disso, uma barra no final de `.../propriedades/status/` escapava da regra do RoleGate e encerrava a `Question`, um `test` no status concluía uma `Task` com dúvida bloqueante aberta, um `add` sobre id existente transformava uma `Constraint` em `Note`, e um `add` em `/arestas/<id>/...` gravava um evento que quebrava toda leitura do ramo.
2. **Portão 2 — `RoleGate`:** Matriz de permissões por papel, aplicada sobre a identidade da *conexão*, nunca sobre um campo do payload:
   - **`humano`**: Acesso irrestrito. Só ele faz, em qualquer preset, a promoção global, a configuração da governança e o push; os demais gestos (encerrar uma `Question`, criar/editar `Constraint`, excluir, fechar `Goal`, encerrar `Sessao`, liberar posse alheia, estruturar a camada de navegação) são dele a menos que a política os entregue ao árbitro, e a `Task` de ação externa é dele a menos que a política a entregue ao executor.
   - **`orquestrador`**: O laço do `graphow orquestrar`, único escritor do Goal que conduz, com contrato próprio (`kernel/papel_do_orquestrador.py`): cria a hierarquia do Goal, o Goal, os critérios (`Criterio`), os achados (`Achado`), as decisões, as fatias (`Task`), as dúvidas (`Question` aberta), os commits (`Artifact`), as verificações (`Evidence` ligada ao Goal) e as notas; conclui fatia e fecha o Goal sem posse nem veredito por `Task`. Cada lote dele diz o Goal que conduz e fica preso a ele (o Goal, a Sessao `orq-sessao-<id>`, o que ela produz e a contenção acima dela): não escreve noutro Goal, não liga nó dele a nó do humano ou de outro Goal e não edita aresta. Nunca cria `Governanca` nem `Aprendizado`, não escreve a política, o plano aprovado nem a resposta de uma `Question`, não remove nada, e nenhum servidor MCP abre com ele.
   - Os papéis de agente abaixo (planejador, executor, revisor, árbitro) seguem como contratos do kernel, para o log antigo e para quem escreve em processo; desde a fase 1 nenhum servidor abre com eles, e a fase 4 os reduz.
   - **`planejador`**: Cria `Task`, `Decision`, `Question`, `Note` e a `Evidence` do que leu, sempre localizada (no arquivo ou na fonte); decompõe, ordena e diz com `orienta` onde cada decisão vale. Concluir `Task` exige veredito aprovado, como para todo agente.
   - **`executor`**: Cria `Artifact`, `Evidence`, `Question`, `Note`, `Aprendizado`; assume tarefas e trabalha nelas; proibido de criar tarefas, alterar constraints, trocar a `entrega` de uma `Task` e, salvo quando a política lhe entrega o gesto `acao_externa`, assumir ou entregar a `Task` de ação externa.
   - **`revisor`**: Cria `Evidence`, `Question`, `Note`, `Aprendizado`; valida artefatos. Registra `Aprendizado` quem detém `deriva_de`: executor e revisor.
   - **`arbitro`**: O papel a quem a política de governança do projeto entrega os gestos que tira do humano. Por si só cria só `Evidence`, `Decision` e `Note`; o resto vem da política do projeto do alvo e é recusado onde ela o deixa com o humano. Nunca promove a global, nunca altera a governança, não encerra a `Question` que abriu nem promove o `Aprendizado` que registrou. O subagente e o servidor dele saíram na fase 1: nenhum agente roda com este papel.
   - **`sistema`**: Telemetria (`Run`), a `Sessao` em que o harness roda e, quando o humano não configurou um Setor, o **ambiente padrão da memória**: o `Projeto` com o nome do repositório e o `Setor` `Memoria` dentro dele. Nada do grafo de trabalho, e nenhum papel de agente alcança `sistema`.

   Estas regras valem para **todo** papel não humano, e valem no kernel, não no
   nome da ferramenta: escrever na `Question` um status que não seja `aberta`
   (ou remover o status), remover uma `Question`, remover a aresta `bloqueia`,
   escrever `alcance` num `Aprendizado` ou criar `vale_para`, remover um
   `Aprendizado` exigem o humano, ou o árbitro quando a política do projeto
   lhe entrega o gesto (`responder_questao`, `promover_aprendizado`, `excluir`);
   escrever `nivel_autonomia` ou `governanca` num `Projeto`, mexer no nó
   `Governanca` e promover à global exigem o humano, sempre. Sem as três
   primeiras, um agente encerrava a própria escalação com um `propor_patch` e
   concluía a tarefa em seguida; sem as duas seguintes, promoveria a própria
   memória a memória de todos; sem a última, se daria autonomia ilimitada ou
   desligaria todos os portões pela política.

   A remoção é julgada pelo que está no grafo, nunca pelo valor enviado: o tipo
   e as pontas de uma aresta removida vêm do estado, e um agente remove só o
   tipo de nó que pode criar, desde que cada aresta que sai com ele na cascata
   seja uma que ele também poderia remover. Antes, `remove` com
   `"tipo": "justifica"` tirava a `bloqueia`, e remover a `Task` levava junto a
   `bloqueia` e a `escopa` dela.
3. **Portão 3 — `InvariantGate`:**
   - **Hierarquia Obrigatória:** Todo nó novo, exceto `Projeto`, termina o lote que o cria com uma aresta de contenção chegando nele (`contem`, `produz` ou `decompoe`). Vale para todo papel, humano incluído: o nó solto só aparecia na pasta "Fora da hierarquia" e sumia de qualquer visão colapsada. A regra lê o estado depois do lote, com remoções e cascata aplicadas (`kernel/estrutura_apos_lote.py`): criar a contenção e removê-la no mesmo lote não pendura nada, e um agente não solta da hierarquia um nó que já existia.
   - **Memória com Origem:** Todo `Aprendizado` novo termina o lote com ao menos uma aresta `deriva_de` partindo dele; sem ela o lote cai com `aprendizado_sem_origem`. Um agente também não tira a última origem de um `Aprendizado` existente. Memória sem origem é opinião com autoridade de memória.
   - **Leitura Localizada:** A `Evidence` do planejador, e qualquer `Evidence` que cite `linhas`, `local` ou `trecho`, carrega o ponteiro inteiro, numa de duas formas: `arquivo`, `linhas` (`120` ou `120-135`) e o `trecho` literal, que cabe na faixa; ou, quando o fato não mora num arquivo com linhas, `fonte` (URL, documento, conversa com data e participantes), `local` livre opcional (página, seção, minuto) e o `trecho` literal. Vale na criação e na edição; sem isso o lote cai com `evidencia_sem_localizacao`. Uma interpretação sem o trecho que a sustenta não ganha autoridade de fato registrado.
   - **Fato sobre Código com Âncora:** A `Evidence` sobre código nasce com o `commit` em que o fato foi visto (40 caracteres hexadecimais, ou 64 no repositório sha256). É sobre código toda `Evidence` do papel `orquestrador` (a verificação, a revisão de risco, o rebase), que leva também os `arquivos` que afirma, e a de qualquer papel que cite `arquivo` e `linhas`; a lida num arquivo fora de repositório git ancora no `sha256` do conteúdo dele. Sem âncora o lote cai com `evidencia_sem_ancora`, e a ancorada não a perde. A gravada antes da regra segue editável e aparece na leitura como "sem âncora" (`kernel/ancora_da_evidencia.py`). Na auditoria de 10/10/2026, 8 de 10 `Evidence` de um dos projetos já não batiam com os arquivos 20 minutos depois, e o grafo não tinha como saber.
   - **Entrega com Âncora:** O `Artifact` novo nasce com o `commit` que traz a entrega e os `arquivos` que o git diz que ele mudou ou, fora de repositório git, com o `sha256` do conteúdo do documento e o `caminho` dele. Sem nenhuma das duas formas o lote cai com `artifact_sem_ancora`, para qualquer papel. Fica isento só o `Artifact` cujos `deriva_de` vão todos a `Task` de ação externa, que não deixa conteúdo para trás (`kernel/ancora_do_artifact.py`).
   - **Detecção de Ciclos:** DFS iterativa impedindo ciclos em `depende_de`.
   - **Bloqueio por Dúvidas:** Impede que uma `Task` passe para `concluido` enquanto houver `Question` aberta com aresta `bloqueia`, inclusive a que o próprio lote cria. Responder e concluir seguem sendo dois lotes.
   - **Veredito para Concluir:** Um papel não humano só escreve `concluido` numa `Task` cujo veredito de revisão efetivo é `aprovado`, em todo preset; sem isso o lote cai com `fechamento_sem_veredito_aprovado`. Só conta o veredito de uma `Evidence` de `revisor`, `humano` ou `arbitro` (o executor não aprova a própria entrega); uma correção aprovada supera a rejeição que a motivou; e o aceite pelo teto de correções, uma `Decision` de `acao: aceite_apos_reprovacao` do planejador, do humano ou do árbitro, justificada pela `Evidence` do veredito vigente, é a outra porta. Ficam isentos o humano, o orquestrador (cujo Goal só fecha com a verificação do Goal limpa no commit atual) e as `Task`s de condensar a sessão e consolidar aprendizados, que o próprio grafo abre sem revisor (`kernel/veredito_de_fechamento.py`).
   - **Fechamento com a Prova:** O `Goal` conduzido pelo orquestrador, ou com `Criterio` ligado, só vai para `concluido` quando a última verificação dele é a final (sobre o Goal inteiro), limpa, feita no commit do código que o Goal grava como ponta da branch (`ponta_do_ramo`; o commit que só muda o documento do Goal não conta), com parecer `atende` para cada critério e nenhum `Achado` bloqueante sem resolver; sem isso o lote cai com `fechamento_sem_verificacao_limpa`. Vale para todo papel, o humano inclusive (`kernel/fechamento_do_goal.py`).
   - **Posse de Tarefa:** Nenhum agente move o status de uma `Task` sem deter o lock dela. Sem isso, dois executores na mesma tarefa não colidiam e o segundo sobrescrevia o primeiro em silêncio. O humano e o orquestrador, único escritor do Goal que conduz, ficam fora da regra.
   - **Locks Exclusivos:** Impede mutações em tarefas travadas por outro escritor, e isso inclui criar ou remover as arestas que redefinem a tarefa (`depende_de`, `decompoe`, `orienta`, `escopa`, `substitui`). `bloqueia` e `deriva_de` seguem livres: a escalação e a proveniência continuam chegando à tarefa travada.
4. **Portão 4 — `WriteKernel`:** Geração dos `EventoLog` e projeção do lote **antes** de gravá-lo (o lote que o acumulador não consegue aplicar volta recusado, e o log fica intacto), persistência do lote inteiro em uma única transação (`BEGIN IMMEDIATE`/`ROLLBACK`, com `UNIQUE(ramo_id, seq)`) e notificação dos observadores — canal SSE e motor reativo.

   Quando outro processo ocupa a posição entre a validação e o commit, o kernel revalida contra o log atualizado, dobrando só o que o outro gravou, e tenta de novo depois de uma espera sorteada que dobra a cada perda, até dez vezes. Com quatro tentativas coladas, três processos gravando juntos perdiam de 2% a 7% dos lotes; no mesmo cenário, agora, nenhum de 900. Ler o que outro processo gravou custa a janela nova, lida pelo SQL (0,6 ms num log de 14 mil eventos), e não o ramo inteiro (117 ms).

   Abrir o banco parte do último **instantâneo** da projeção (`projection/instantaneo.py`), guardado no mesmo arquivo, e dobra só o que veio depois dele: 55 a 80 ms num log de 14 mil eventos, contra 200 ms do replay completo. O instantâneo é cache, não verdade. Ele só vale se o evento na posição do corte for o mesmo de quando foi gravado e se a impressão digital do código de projeção for a de agora; qualquer divergência cai no replay, e `reparar-sequencias` apaga todos.

---

## ⚖️ Governança Configurável

Quem faz cada gesto que antes era sempre do humano deixou de ser fixo: é uma
**política**, em dois níveis (global e por projeto), guardada no próprio grafo
para o replay dar o mesmo veredito. São quinze gestos e leituras: `responder_questao`,
`promover_aprendizado`, `constraint`, `estrutura`, `excluir`, `fechar_goal`,
`encerrar_sessao`, `liberar_posse_alheia`, `max_correcoes`,
`acao_externa` e, do escopo governado, `aprovar_plano`, `responder_desvio`,
`limiar_desvio_por_raiz`, `limiar_desvio_por_goal` e `teto_expansao` (o
`responder_desvio` é do humano até na `arbitragem_maxima`). Cada um vale `humano` (só o humano faz) ou `arbitro` (o humano e o papel
`arbitro` fazem); `estrutura` vale `estrito` ou `ilimitado`, `max_correcoes` é
um inteiro de 0 a 5, as reprovações em cadeia antes do teto (a de ordem N escala; 2 = a original e a primeira correção), e
`acao_externa` vale `humano` ou `executor`: quem assume e entrega a `Task` cuja
entrega é um gesto no mundo, sem arquivo (enviar um e-mail, marcar uma reunião).
A `governanca_maxima` a deixa com o humano, a `arbitragem_maxima` a entrega ao
executor, e a `personalizada` escolhe. A tabela completa está na
[Especificação Ontológica](docs/ONTOLOGY.md#5-governança-configurável).

**Três presets.** `governanca_maxima` (todos os gestos com o humano, estrutura
estrita, `max_correcoes` 2) é o padrão, e vale sem nó `Governanca`. `arbitragem_maxima`
entrega ao árbitro todos os gestos que a política pode delegar (estrutura
ilimitada, `max_correcoes` 2). Os dois são fixos. `personalizada` é a única editável,
gesto a gesto, e fica sempre guardada à parte: trocar para um preset fixo não a
apaga, e voltar a ela a recupera intacta.

**Herança global para projeto.** O nó `governanca-global` guarda a política
global. Cada `Projeto` herda dela (`herdar`, o padrão), escolhe um preset próprio
ou usa uma `personalizada` parcial, em que cada gesto pode ser sobrescrito ou
`herdar` da global por gesto. Um `Projeto` com o `nivel_autonomia: ilimitado`
legado, sem política própria, segue valendo `estrutura: ilimitado`. A política de
um nó é a do projeto que o contém pelas arestas de contenção (`contem`, `produz`,
`decompoe`); se são vários projetos, vale a mais restritiva, gesto a gesto.

**O que é sempre humano**, em qualquer preset: a **promoção global** de um
`Aprendizado`, **configurar a governança** (o nó `Governanca` e as propriedades
`governanca` e `nivel_autonomia` do projeto) e o **push** do git. É o meta-portão:
um agente que escrevesse a política se daria todos os gestos. O árbitro também não
responde a `Question` que abriu nem promove o `Aprendizado` que registrou.

**O veredito é regra do kernel, não gesto.** Em todo preset, um agente só conclui
uma `Task` com veredito de revisão `aprovado` (de revisor, humano ou árbitro);
uma correção aprovada supera a rejeição que a motivou, e o aceite no teto de
reprovações em cadeia, por uma `Decision`, é a outra porta.

**Como configurar.**

- **Aba Configurações.** Na interface web (`graphow web`), a engrenagem da faixa de ícones à esquerda (ou o comando "Configurações: governança e operação" da paleta, `Ctrl+P`) abre a aba. Escolha o escopo (Global ou um projeto), um preset nos cartões e, na `personalizada`, o valor de cada gesto; no projeto cada gesto pode `herdar`. A tabela mostra a origem de cada valor, as linhas sempre humanas e a auditoria do que o árbitro fez. Escolher um preset já grava.
- **`configurar_governanca`.** O equivalente pelo MCP, numa sessão humana: `escopo` (`global` ou o id de um `Projeto`), `preset` e `personalizada` opcional. Devolve a política efetiva e a origem de cada gesto. `configurar_autonomia_projeto` segue como o caminho legado.
- **Sem árbitro em execução.** O subagente `graphow-arbitro`, que a raiz da orquestração antiga despachava quando a política lhe concedia o gesto, saiu na fase 1, com o servidor dele. A política segue no kernel (a fase 4 a reduz a dois modos), e o `graphow orquestrar` não a consulta: ele para nos portões fixos do laço.

---

## 🔌 Superfície de Ferramentas MCP (Model Context Protocol)

O `GraphowMCPServer` expõe 29 ferramentas. Desde a fase 1 ele serve à sessão do humano (o gerente e o que o humano conduz): os agentes do `graphow orquestrar` rodam sem MCP do graphow, e o servidor só abre com `graphow mcp --papel humano`. O **papel não é um argumento**: ele é fixado na abertura da sessão e qualquer chamada que traga `papel` é recusada. A redução das ferramentas ao que a sessão do humano precisa é da fase 4.

A falha de uma ferramenta volta no resultado com `isError: true`, inclusive argumento de tipo errado e banco travado por outro escritor: antes, um `TypeError` ou um `sqlite3.OperationalError` derrubavam o processo MCP. Linha que não é JSON recebe `-32700`, e lote ou requisição sem `method` recebem `-32600`.

| Ferramenta | Descrição |
| :--- | :--- |
| **`ler_vista`** | Materializa o subgrafo do nó alvo formatado em Markdown, respeitando orçamentos estritos de tokens (ex: 1500, 500, 200). Num contêiner, traz o **panorama agregado** dos filhos em vez de listar a subárvore. Aceita `escopo="ativo"` para podar a navegação até o trabalho não concluído. |
| **`expandir_no`** | Fornece visão detalhada sob demanda de propriedades e arestas incidentes de um nó específico. |
| **`propor_patch`** | Submete propostas de alteração via operações JSON Patch com validação atômica. |
| **`abrir_questao`** | Cria um nó `Question` e uma aresta `bloqueia` sobre uma `Task`, sinalizando dúvida ao humano. Aceita `titulo` curto — é o que o card mostra no canvas — e guarda o corpo da dúvida na propriedade `pergunta`; sem `titulo`, ele sai do começo da pergunta. |
| **`buscar`** | Busca textual *case-insensitive* ranqueada por relevância, cortada em `limite` (padrão 5, teto 50) e sempre acompanhada de `total` e `truncado`. Filtra por `TipoNo` e por `escopo`. |
| **`proximas_tarefas`** | Fila de trabalho da sessão ou do `Goal`: tarefas com dependências concluídas, sem dúvida aberta e sem posse de outro agente, em ordem de atendimento. Cada tarefa traz `modelo`, `trilha`, `entrega` e `arquivos_alvo`, com que o orquestrador escolhe o executor (ou devolve a ação externa à pessoa), o revisor e o que roda em paralelo. |
| **`assumir_tarefa`** | Adquire a posse exclusiva de uma `Task` e a move para `em_andamento`. Exigido antes de qualquer mudança de status. |
| **`liberar_tarefa`** | Devolve a posse de uma `Task`, sem alterar o status registrado. O humano devolve a posse de qualquer autor (a de uma sessão que terminou sem liberar), e o árbitro também quando o gesto `liberar_posse_alheia` está com ele na política. |
| **`minhas_questoes`** | Lista as dúvidas abertas por esta sessão, com a resposta (do humano ou do árbitro) quando já houver. |
| **`aguardar_resposta`** | Long-poll até a dúvida ser encerrada (pelo humano ou pelo árbitro), ou até o prazo expirar. Substitui o polling manual com `expandir_no`. |
| **`criar_projeto`** | Cria o nó `Projeto` raiz e define o nível de autonomia dos agentes nele. |
| **`criar_setor`** | Cria o `Setor` e a aresta `contem` que o liga ao `Projeto`. |
| **`criar_sessao`** | Cria a `Sessao` e a aresta `contem` que a liga ao `Setor`. |
| **`criar_tarefa`** | Cria uma `Task` com aresta `produz` e hierarquias opcionais. Para a orquestração, grava `modelo` (recusado sem `motivo_modelo`), `trilha` (`leve` ou `completa`, a leve recusada em Opus), `entrega` (`artefato` ou `acao_externa`), `arquivos_alvo` e `corrige`, e liga à tarefa por `orienta` cada `Decision` listada em `decisoes`. |
| **`concluir_tarefa`** | Transiciona a `Task` para `concluido`, se nenhuma `Question` aberta a bloquear. |
| **`responder_questao`** | Registra a resposta e destrava a `Task`; grava `respondida_por` e `respondida_por_papel`. Gesto `responder_questao` da política: do humano, ou do árbitro quando a política de governança do projeto lhe entrega o gesto. O árbitro não responde a `Question` que ele mesmo abriu. |
| **`definir_goal`** | Do gerente: cria ou atualiza um `Goal` num lote só, sob o `Projeto` do repositório (achado ou criado pela propriedade `repositorio`), com os critérios (`codigo`, `texto`, `verificacao`), as decisões e restrições (`tipo`), o fora do escopo e o que está em aberto; tudo pende do `Goal` por `contem`, sem `Sessao`. Schema fechado: o campo desconhecido é recusado com o nome dele. |
| **`registrar_decisao`** | Do gerente: grava uma `Decision` (`tipo` `decisao` ou `restricao`) num `Goal` que já existe (`id_goal`) ou produzida pela `Sessao` (`id_sessao`, com `repositorio` se a `Sessao` ainda não existe), um dos dois; `substitui` aponta a que ela troca. |
| **`questoes`** | As dúvidas de um `Goal` ou de um repositório, com filtro de `status`; com `aguardar_segundos`, volta quando houver uma dúvida aberta ou o prazo acabar. |
| **`aprovar_plano`** | Aprova o plano e os testes de aceite do `Goal` no commit deles, pelo mesmo caminho de `graphow orquestrar --aprovar-plano`. Só do humano. |
| **`configurar_autonomia_projeto`** | Legado: ajusta o `nivel_autonomia` do projeto, que a política lê como o gesto `estrutura`. Prefira `configurar_governanca`. **Sempre sessão humana.** |
| **`configurar_governanca`** | Grava a política de governança: `escopo` (`global` ou o id de um `Projeto`), `preset` (`governanca_maxima`, `arbitragem_maxima`, `personalizada`, e `herdar` no projeto) e `personalizada` opcional (gesto para valor). Os presets fixos não mudam; a `personalizada` é mesclada na salva e nunca apagada ao trocar de preset, e no projeto `herdar` apaga a sobrescrita do gesto. Cria o nó `governanca-global` se faltar e devolve a política efetiva e a origem de cada gesto. **Sempre sessão humana**, árbitro inclusive. |
| **`encerrar_sessao`** | Encerra a `Sessao`: status `concluida` e resumo opcional. A vista da sessão passa a abrir pelo **fechamento determinístico** (decisões vigentes, dúvidas abertas, restrições, último artefato). Gesto `encerrar_sessao` da política: do humano, ou do árbitro quando a política de governança do projeto lhe entrega o gesto; o harness encerra pelo hook de fim. |
| **`registrar_evidencia`** | Registra um fato observado como `Evidence` da `Sessao`, produzida por ela. O ponteiro vem inteiro, de uma das duas formas: `arquivo`, `linhas`, `trecho` e `commit` (ou `sha256`); ou `fonte`, `trecho` e, opcional, `local`. Meio ponteiro é recusado com o nome do que falta. A `Sessao` não é criada pelo hook: nasce neste mesmo lote, sob o `Projeto` do `repositorio`, se ainda não existe. |
| **`registrar_aprendizado`** | Cria um `Aprendizado` produzido pela `Sessao` e ligado por `deriva_de` a cada nó de origem (`origens`, ids que já existem) e a cada `Evidence` nova do pedido (`evidencias`, com o ponteiro de `registrar_evidencia`, criadas no mesmo lote). A `Sessao` e o `Projeto` do `repositorio` nascem no mesmo lote se faltam. Sem nenhuma origem nas duas listas, ou com um id que não existe, o pedido volta recusado com o campo. Com `substitui`, consolida: a aresta para cada `Aprendizado` absorvido nasce no mesmo lote. |
| **`condensar_sessao`** | Condensa uma `Sessao` em prosa (`id_sessao`, `corpo`, `origens`): o corpo e as origens, ids de nós que a própria sessão produziu, ficam na `Sessao`, e a vista dela passa a abrir por ele. Origem que a sessão não produziu é recusada com o id. Condensar de novo troca a condensação que a vista mostra; a anterior fica no log. As `Note` de condensação antigas seguem lidas. |
| **`promover_aprendizado`** | Dá alcance ao `Aprendizado`: aresta `vale_para` um `Projeto` ou `Setor`, ou a marca `alcance: global`. A partir daí ele entra na seção **Aprendizados Aplicáveis** da vista de toda tarefa sob esse alcance. Gesto `promover_aprendizado` da política: do humano, ou do árbitro quando a política de governança do projeto lhe entrega o gesto; grava `promovido_por` e `promovido_por_papel`, e a promoção global é sempre do humano. O árbitro não promove o `Aprendizado` que ele mesmo registrou. Sem alvo, promove ao `Setor` da sessão de origem, o alcance padrão; o `Projeto` fica para o que vale em toda tarefa dele, e o global para o que vale em qualquer projeto. |
| **`excluir_em_lote`** | Remove atomicamente uma coleção de nós e arestas. Gesto `excluir` da política: do humano, ou do árbitro quando a política de governança do projeto lhe entrega o gesto em todos os alvos do lote. |
| **`excluir_projeto`** | Remove o projeto e, opcionalmente, seus descendentes. Gesto `excluir` da política: do humano, ou do árbitro quando a política de governança do projeto lhe entrega o gesto. |

Duas ferramentas são sempre do humano: `configurar_governanca` e
`configurar_autonomia_projeto` escrevem a política que decide o que cada papel
pode fazer, e um agente que as executasse desligaria todos os portões. As demais
restritas (`responder_questao`, `promover_aprendizado`, `encerrar_sessao`,
`excluir_projeto`, `excluir_em_lote`, `aprovar_plano`, `responder_desvio`) dependem da política efetiva do projeto do
alvo: com a `governanca_maxima` são do humano, com a `arbitragem_maxima` também do
papel `arbitro` (que desde a fase 1 não abre servidor), e planejador, executor e
revisor são recusados em qualquer política. A recusa por nome de ferramenta é a primeira
camada, não a única: o `RoleGate` impõe as mesmas garantias contra qualquer caminho,
inclusive um `propor_patch` cru.

**O servidor se apresenta.** A resposta de `initialize` traz `instructions` com
o protocolo de memória (`graphow.context.protocolo`): comece por `ler_vista`,
registre `Evidence` e `Decision` enquanto trabalha, destile `Aprendizado` antes
de terminar, condense a sessão anterior se a `Task` ficou pendente, e o que o
papel da conexão pode criar, lido do `RoleGate`. As descrições das ferramentas
dizem quando usá-las, não só o quê: é o que um agente que nunca leu a skill
recebe junto das ferramentas.

### O ciclo de uma sessão sobre o MCP

As ferramentas acima fecham as três decisões que uma sessão sobre o grafo
precisa tomar (é o ciclo que os subagentes da orquestração antiga seguiam, e o
que uma sessão do humano segue hoje):

1. **O que fazer** — `proximas_tarefas(id_sessao)` devolve a fila já filtrada.
2. **Trabalhar sem colidir** — `assumir_tarefa` toma a posse; o kernel recusa
   qualquer mudança de status vinda de quem não a detém.
3. **Quando parar e retomar** — `abrir_questao` escala, `aguardar_resposta`
   espera em long-poll, e `minhas_questoes` recupera o que ficou pendente na
   sessão anterior.

---

## 📚 Documentação Gerada a Partir do Código

O catálogo técnico em [`docs/`](docs/) **não é mantido à mão**: ele é derivado da
árvore sintática do próprio código por `graphow docs-gerar`. Documentação escrita à
mão diverge do código em silêncio — foi assim que este projeto chegou a ter três
contagens diferentes das ferramentas MCP e duas promessas que a implementação
contradizia.

```bash
# Regenerar o índice e os dossiês
graphow docs-gerar

# Só conferir se estão em dia (sai com código 1 se não estiverem)
graphow docs-gerar --conferir
```

A estrutura tem duas camadas:

- **[`docs/INDEX.md`](docs/INDEX.md)** — o mapa: pilares com o mecanismo que os
  sustenta, roteamento por intenção, regras de engenharia e o inventário das alas.
  Compacto de propósito; o detalhe mora nos dossiês.
- **[`docs/setores/`](docs/setores/)** — um dossiê por pacote, com o catálogo de
  módulos, classes, campos, assinaturas tipadas e constantes.

A única parte escrita à mão é o texto de missão de cada ala, em
`DEFINICOES_DE_SETOR` ([`src/graphow/documentacao/setores.py`](src/graphow/documentacao/setores.py)).
Um pacote novo sem ala declarada — ou uma ala sem pacote — faz a geração falhar.

`tests/qualidade/test_documentacao_alinhada.py` compara o que está em `docs/` com o
que o código produziria agora: alterar o código sem regenerar quebra a suíte.

**Documento canônico escrito à mão** (conceitual, não catalográfico):
- **[🧩 Especificação Formal da Ontologia (`docs/ONTOLOGY.md`)](docs/ONTOLOGY.md)**: Vocabulário semântico, temporalidade do log, separação Navegação vs Trabalho, matriz das 18 arestas permitidas, matriz de papéis (com a coluna "conforme a política") e a Governança Configurável: os quinze gestos, os presets, a herança e a regra do veredito.

---

## 🚀 Instalação e Execução

### Pré-requisitos
- Python $\ge$ 3.11
- [Claude Code](https://claude.com/claude-code) (CLI ou app desktop), para a memória, o gerente e as sessões `claude -p` do `graphow orquestrar` (o executável vem de `GRAPHOW_CLAUDE`, depois do PATH)

### 1. Instalar o pacote

A instalação tem de ser editável e a partir de um checkout: o `graphow setup`
copia as skills de `.agents/`, que não vão dentro do pacote. Os prompts do
`graphow orquestrar` vão dentro do pacote e não precisam de instalação.

```bash
git clone https://github.com/DavidLeati/graphow.git
cd graphow
python -m venv .venv
.venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"         # [dev] traz o pytest; sem testes, basta "pip install -e ."
```

### 2. Ligar o graphow ao Claude Code

```bash
graphow setup --escrever-settings
```

O comando faz, de uma vez, o que antes eram cinco passos à mão:

| O quê | Para onde |
| :--- | :--- |
| Skills `graphow-mcp` e `graphow-gerente` | `~/.claude/skills/` |
| Remove as cópias obsoletas da orquestração por subagentes: a skill `graphow-orquestracao` e os sete subagentes `graphow-*.md` | `~/.claude/skills/`, `~/.claude/agents/` |
| Hooks `SessionStart` e `SessionEnd`, com o caminho absoluto; tira o `SubagentStop` antigo do harness | `~/.claude/settings.json` |
| Permissões: leitura do servidor da sessão e os comandos de medição; tira as dos servidores de subagente | `~/.claude/settings.json` |

O caminho absoluto é o que torna o setup confiável: com o pacote num venv, o
`graphow` só está no PATH de quem ativou o venv, e o processo do app desktop não
o acha. O hook falhava calado e a memória não chegava.

A mescla no `settings.json` preserva o que já estiver lá, troca o hook do
harness em vez de duplicá-lo e guarda o arquivo anterior em
`settings.json.graphow.bak`. Sem `--escrever-settings`, o setup não toca no
arquivo e imprime o bloco para você colar.

### 3. O que segue manual

O setup termina imprimindo os dois passos que ficam com você:

1. **Registrar o servidor MCP da sessão principal**, uma vez por usuário. O
   setup imprime o comando pronto, com o caminho do executável:
   `claude mcp add --scope user graphow -- "<executável>" mcp --papel humano --autor <você>`.
   O papel é `humano`, e as permissões liberam só as ferramentas de leitura.
   Responder Question, promover Aprendizado e o resto continuam pedindo sua
   confirmação. Outros ambientes (Cursor, Claude Desktop, Antigravity) estão no
   [guia do MCP](.agents/skills/graphow-mcp/references/mcp_setup_guide.md).
2. **Reiniciar o Claude Code e conferir** a linha `Banco:` que o hook de início
   imprime: a sessão, os hooks e o `graphow orquestrar` precisam usar o mesmo
   banco (`graphow banco-info`).

Nada precisa existir no grafo antes: a primeira sessão cria o Projeto do
repositório e o Setor `Memoria` (ver [Harness](#-harness-o-grafo-sabe-que-a-sessão-existe)).

### 4. Atualizar

As cópias em `~/.claude` não se atualizam sozinhas. Depois de cada `git pull`,
rode o setup de novo; para só saber se envelheceram (sai com 1 se sim):

```bash
graphow setup --conferir
```

Opções para casos fora do padrão: `--claude-dir` (outro diretório do Claude
Code), `--executavel` (outro `graphow`), `--autor` (padrão: o usuário do
sistema) e `--origem` (outro checkout).

---

## 💻 Guia de Uso

### 1. Interface de Linha de Comando (CLI)

```bash
# Descobrir onde o banco vive (padrão: diretório de dados do usuário, fora de nuvem)
graphow banco-info

# Inicializar o banco de eventos
graphow init

# Trazer um banco antigo, preservando a origem intacta
graphow migrar-banco --origem "C:/caminho/antigo/graphow.db"

# Criar uma tarefa vinculada a uma Sessão
graphow task-create --titulo "Implementar Parser XML" --sessao "sess-01"

# Listar tarefas registradas
graphow task-list

# Imprimir resumo estrutural do Grafo
graphow print

# Abrir o servidor MCP da sessão do humano (o único papel que abre servidor)
graphow mcp --papel humano --autor david

# Regenerar o catálogo de documentação a partir do código
graphow docs-gerar

# Instalar (ou atualizar) skills, hooks e permissões no Claude Code, removendo as cópias obsoletas
graphow setup --escrever-settings

# Só conferir se as cópias em ~/.claude estão em dia (sai com código 1 se não estiverem)
graphow setup --conferir

# Instalar só a skill graphow-mcp
graphow skill-instalar

# Conduzir um Goal de uma spec num repositório: plano, fatias, verificação e fechamento
# (supervisionado por padrão: para no plano e no "pronto para integrar")
graphow orquestrar --spec docs/pedido.md --repo .
graphow orquestrar --spec docs/pedido.md --repo . --modo autonomo --orcamento-usd 10

# A branch do Goal que já existe com commit que não é dele é recusada; --adotar-ramo a aceita assim mesmo
graphow orquestrar --spec docs/pedido.md --repo . --ramo graphow/relatorio --adotar-ramo

# Conduzir o Goal que o gerente gravou, aprovar o plano e ver onde ele está e quanto custou
graphow orquestrar --goal goal-relatorio --repo .
graphow orquestrar --goal goal-relatorio --aprovar-plano
graphow orquestrar --goal goal-relatorio --status

# Por criterio: os testes e o commit do aceite, as fatias, a verificacao que o atestou (vigente?) e os achados
graphow orquestrar --goal goal-relatorio --rastro

# As saídas do humano, cada uma uma Decision dele, sempre com o motivo
graphow orquestrar --goal goal-relatorio --recusar-plano --motivo "o README fica para outro Goal"
graphow orquestrar --goal goal-relatorio --refazer-aceite C3 --motivo "o teste exige ponto, a spec aceita virgula"
graphow orquestrar --goal goal-relatorio --descartar-achado achado-goal-relatorio-v4-1 --motivo "aceito o risco"
graphow orquestrar --goal goal-relatorio --mais-ciclos 1 --motivo "falta so a borda do CRLF"
graphow orquestrar --goal goal-relatorio --retirar-criterio C4 --motivo "o CSV fica para o proximo Goal"
graphow orquestrar --goal goal-relatorio --cancelar --motivo "o pedido mudou"

# Quantos ciclos de correcao cada marco tem (padrao: 2); com 0, o primeiro bloqueante para e o humano decide
graphow orquestrar --spec docs/pedido.md --repo . --modo autonomo --ciclos-de-correcao 0

# O modelo de cada tipo de verificacao: a cacada (verificador), a do marco e a conferencia
graphow orquestrar --goal goal-relatorio --modelo-verificador opus --modelo-marco sonnet --modelo-conferencia sonnet

# Registrar o início e o fim de uma sessão do humano na telemetria (chamado pelos hooks do ambiente).
# O hook não cria nó: no início imprime a memória do Projeto do repositório; no fim fecha a linha com os tokens
graphow harness --fase inicio --sessao sess-01 --modelo opus-5
graphow harness --fase fim --sessao sess-01 --resumo "3 tarefas concluidas"

# Medir a escala do grafo que está no banco: peso do canvas por recorte,
# custo de navegar, custo de buscar e o custo do rollup com o fechamento
graphow medir-escala

# Rodar uma arquitetura nas três demandas do laboratório, auditar a entrega e comparar com a linha de base
graphow bancada rodar --arquitetura enxuta --projeto todos --saida ../bancada-saida
graphow bancada rodar --arquitetura orquestrar --projeto todos --saida ../bancada-saida
graphow bancada auditar --execucao ../bancada-saida/enxuta-estoque-loja-20261011-153000
graphow bancada placar --saida ../bancada-saida

# Rodar de novo a suíte em cada commit da branch que uma execução entregou (o rodar já mede isso no fim)
graphow bancada historico --execucao ../bancada-saida/orquestrar-estoque-loja-20261011-153000

# Medir de novo a linha de base da bancada a partir dos logs do laboratório
graphow bancada medir-laboratorio --laboratorio ../graphow-lab

# Projetar os aprendizados promovidos num diretório de notas em Markdown
graphow notas-gerar --destino notas

# Só conferir se o acervo está em dia com o grafo (sai com código 1 se não estiver)
graphow notas-gerar --destino notas --conferir
```

### 2. Uso Programático em Python

```python
from graphow.core.types import PapelAutor, TipoAresta, TipoNo
from graphow.kernel.patch_models import DadosPropostaPatch, ItemPatch, OperacaoPatch, PropostaPatch
from graphow.kernel.composicao import abrir_kernel_sqlite
from graphow.mcp.identidade_sessao import IdentidadeSessaoMCP
from graphow.mcp.server import GraphowMCPServer

# 1. Inicializar Repositório e Kernel pela raiz de composição
store, kernel = abrir_kernel_sqlite("graphow.db")
mcp_server = GraphowMCPServer(kernel, IdentidadeSessaoMCP.criar("agente-planejador", "planejador"))

# 2. Humano cria Sessão e Goal
proposta_inicial = PropostaPatch.criar(DadosPropostaPatch(
    autor="david",
    papel=PapelAutor.HUMANO,
    operacoes=[
        ItemPatch(op=OperacaoPatch.ADD, path="/nos/sess-01", value={"id": "sess-01", "tipo": TipoNo.SESSAO.value, "rotulo": "Sprint 1"}),
        ItemPatch(op=OperacaoPatch.ADD, path="/nos/goal-1", value={"id": "goal-1", "tipo": TipoNo.GOAL.value, "rotulo": "Substrato Bilateral"}),
        ItemPatch(op=OperacaoPatch.ADD, path="/arestas/e-prod", value={"id": "e-prod", "origem_id": "sess-01", "destino_id": "goal-1", "tipo": TipoAresta.PRODUZ.value}),
    ],
    justificativa="Inicialização do projeto",
))
recibo = kernel.submeter_patch(proposta_inicial)
assert recibo.sucesso is True

# 3. Agente Planejador consome vista sob orçamento de tokens
# O papel vem da identidade da sessão, não dos argumentos da chamada
vista = mcp_server.executar_ferramenta("ler_vista", {
    "id_alvo": "goal-1",
    "orcamento_tokens": 1000,
})
print(vista["conteudo"])
```

### 3. Interface Web (`graphow web`)

O canvas fica no centro, com a moldura em volta dele. A faixa de ícones à esquerda guarda as ações globais. A lateral
esquerda tem o **explorador** (a árvore Projeto → Setor → Sessão → trabalho,
com o trabalho aberto de cada subárvore ao lado do nome), a **busca**, os
**marcadores** e a **memória**. No centro, cada **aba** abre o grafo num escopo — tudo, um
projeto, um setor ou uma sessão — com trilha, voltar e avançar no cabeçalho. A
lateral direita mostra o nó selecionado em cima (**propriedades**,
**conexões**, **linhagem** e **vista do agente**) e o **histórico** do log
embaixo, com o calendário de atividade e a viagem no tempo. A barra de status
fica no canto: ramo, versão do log, tamanho da tela, zoom, tempo real e
identidade.

| Onde | O que faz |
| :--- | :--- |
| Explorador | Clique abre o contêiner no canvas; Ctrl+clique abre em aba nova; o botão direito cria setor, sessão ou nó já pendurado no pai |
| Busca (`Ctrl+K`, `Ctrl+Shift+F`) | Procura no ramo inteiro, não só no que está na tela, na mesma ordem de relevância do `buscar` do MCP |
| Paleta (`Ctrl+P`) | Lista todo comando da interface, com o atalho de cada um (`?` mostra todos) |
| Canvas | Clique direito em nó, aresta ou fundo abre o menu daquilo; duplo clique num contêiner o abre; duplo clique no fundo cria um nó naquele ponto |
| Histórico | O dia no calendário filtra os eventos; cada evento volta o grafo até ele, em modo somente leitura |
| Lateral direita, numa `Evidence` ou num `Criterio` | A `Evidence` sobre código abre com a conferência dela na ponta da branch do Goal: vigente, desatualizada com os arquivos que mudaram, sem âncora ou não conferida, com o motivo. O `Criterio` traz o bloco "Rastro": os testes que o provam, as fatias que o cobrem, a verificação que o julgou por último e os achados que o ferem |
| Memória | Os aprendizados do ramo com origem, alcance e as marcas de substituído e contradito, promovidos ou não, e as sessões com o fechamento e o estado da condensação. Promover fica a um clique, e o menu de qualquer Decision, Evidence, Note, Artifact ou Task registra um aprendizado a partir dele |
| Configurações (engrenagem da faixa de ícones, ou `Ctrl+P`) | A aba da governança: escopo Global ou projeto, os três presets em cartões, a tabela dos quinze gestos com o valor e a origem de cada um, as linhas sempre humanas, a operação do projeto (quando o gerente grava) e a auditoria do que o árbitro fez. O que o árbitro respondeu ou promoveu leva o selo "pelo árbitro", e o menu da `Task` libera a posse de outro autor |

**Auto-layout.** O arranjo automático não põe o grafo inteiro num Sugiyama só:
ele monta o desenho em blocos. Cada componente de trabalho vira um bloco em
camadas no sentido do fluxo causal — com as folhas de um mesmo vizinho
(as dezessete evidências de uma decisão) recolhidas numa grade, em vez de numa
coluna de quatro metros. Cada bloco vai para o menor contêiner que abriga todos
os seus nós, e por isso nenhuma aresta de trabalho atravessa uma sessão alheia.
O conteúdo de uma sessão se empacota embaixo do cartão dela, os filhos de
árvore descem numa coluna ao lado do pai, e a coluna só se reparte quando
passa da altura de uma página — que é calculada e recalculada até o desenho
inteiro ter a proporção da tela. Duzentos e vinte nós saem em 8000 × 7000 px,
sem um cartão sobre o outro; dois mil e quinhentos nós levam 100 ms. O corredor
de uma aresta longa tem teto de altura: sem ele, a altura se realimentava a cada
relaxação, e uma sessão de mil nós saía com y na casa de 7e12. O arranjo tem
testes próprios em `tests/web/js`, rodados por `node --test` e chamados pela
suíte do pytest quando há Node no PATH.

Estas rotas sustentam a moldura, todas resolvidas no servidor:

| Rota | Para quê |
| :--- | :--- |
| `GET /api/canvas?setor=<id>` | Escopo por Setor, ao lado de `projeto` e `sessao`. Aberta uma Sessão, só ela e o que produziu vão para a tela |
| `GET /api/busca?termo=&tipos=&limite=` | Busca ranqueada sobre o ramo, com a sessão de cada nó e o trecho onde o termo casou |
| `GET /api/ontologia` | Tipos de nó, pares de aresta aceitos e vocabulário de status, lidos da tabela do `SchemaGate` — a tela não mantém cópia |
| `POST /api/nodes` com `contido_em` | Cria o contêiner e a aresta `contem` até o pai no mesmo lote: se o portão recusar a aresta, o nó também não entra |
| `GET /api/memoria` | Os aprendizados e as sessões do ramo para o painel de memória, na mesma leitura do acervo de notas. `POST /api/memoria/aprendizados` e `POST /api/memoria/promocoes` recebem do humano o registro e a promoção, sob a identidade do servidor |
| `GET /api/governanca`, `PUT /api/governanca/global`, `GET`/`PUT /api/projetos/<id>/governanca`, `GET /api/governanca/auditoria?limite=` | A política global e a do projeto (a configuração guardada, a política efetiva e a origem de cada gesto, mais o catálogo de gestos e presets lido da própria política), a escrita pelo humano e os eventos do árbitro. `POST /api/tarefas/<id>/liberar-posse` devolve a posse de uma tarefa |
| `GET /api/rastro?goal=<id>` ou `?criterio=<id>` | O rastro de cada critério de um Goal, o mesmo dado do `graphow orquestrar --rastro`. Responde 400 sem alvo e 404 quando o Goal não existe ou o `Criterio` pedido é de outro Goal |

---

## 🔬 Observabilidade: Spans do Kernel e Taxonomia MAST

**O que existe, dito com precisão:** o Graphow **não embarca o SDK do
OpenTelemetry** e não fala OTLP. O que ele faz é emitir spans que seguem a
convenção de atributos **GenAI** e escrevê-los em NDJSON, um span por linha,
com os nomes de campo do modelo OTLP (`traceId`, `spanId`, `name`,
`attributes`). A ponte para um coletor é sua, e é curta.

**Quem emite:** o `WriteKernel`, em toda submissão ao PatchBoard e em todo fato
de ciclo de vida do harness — aceito ou recusado. O destino é injetado e, por
padrão, é `TracerNulo`: sem `--spans`, a telemetria não custa nada.

```bash
graphow --spans spans/graphow.ndjson web
```

**Atributos:** `gen_ai.system`, `gen_ai.model` (nos spans de execução),
`agent.role`, `graphow.autor`, `graphow.patch.id`, `graphow.no.id` (o nó focal
do lote), `graphow.ramo.id` e, na recusa, `graphow.portao` e
`graphow.modo_de_falha`.

**Diagnóstico MAST** (*Why Do Multi-Agent LLM Systems Fail?* Cemri et al.,
2025): o portão que recusa **declara** o modo de falha (`core/falhas.py`); o
avaliador só traduz modo em macro-categoria. Antes ele decidia por substring da
mensagem em português — funcionava, e quebraria na primeira reescrita de texto:

  - `DESALINHAMENTO_DE_AGENTE` (`VIOLACAO_PERMISSAO_PAPEL`, `PROTOTYPE_POLLUTION`)
  - `DESIGN_DO_SISTEMA` (`CICLO_DEPENDENCIA`, `ESTOURO_ORCAMENTO_TOKENS`, `TIPO_DESCONHECIDO`, `CONFLITO_CONCORRENCIA_LOCK`, `CAMINHO_INVALIDO`, `ESTRUTURA_INCOMPLETA`, `REFERENCIA_INEXISTENTE`, `PAR_DE_ARESTA_INVALIDO`, `NO_FORA_DA_HIERARQUIA`, `ELEMENTO_JA_EXISTENTE`)
  - `VERIFICACAO_DE_TAREFA` (`FECHAMENTO_COM_BLOQUEIO_PENDENTE`, `POSSE_DE_TAREFA_AUSENTE`, `APRENDIZADO_SEM_ORIGEM`)

Um teste de AST confere que toda recusa dos três portões declara o seu modo, e
a escada textual sobrevive apenas como rede para vereditos montados fora deles.

---

## 🪪 Identidade da Escrita nas Duas Superfícies

Quem escreveu o quê é a coisa que o produto promete mostrar, então a identidade
é propriedade da **conexão** nos dois lados da ponte, nunca do payload:

| Superfície | Onde a identidade é fixada | O que acontece se o corpo a declarar |
| :--- | :--- | :--- |
| **MCP (agentes)** | `graphow mcp --papel <papel> --autor <autor>` | A chamada é recusada com o papel real da sessão. |
| **Web (canvas)** | Sessão do servidor, no `graphow web` | `POST`/`PUT` com `autor` ou `papel` é recusado com `400`. |

A web escreve como o humano, então ela só aceita quem prova ser a própria
página (`web/guarda_http.py`). Toda requisição precisa de um `Host` que nomeie
o servidor (um nome de loopback ou o host em que ele abriu) e, se trouxer
`Origin`, que seja a da página. Toda escrita traz o token da sessão no
cabeçalho `X-Graphow-Token` e o corpo em `application/json`. O token nasce com
o servidor e chega à página por `/api/identity`, que outro site não consegue
ler. Sem isso, qualquer site aberto no navegador criava nós como humano, e um
domínio apontado para `127.0.0.1` lia o grafo inteiro. O canvas escapa todo
campo do nó antes de pô-lo no HTML, porque status, posse e id vêm de agentes.
| **Harness (hooks)** | `IdentidadeHarness`, papel `sistema` | Papéis de agente são recusados na construção. |

A vista materializada carrega essa proveniência em cada linha (`por autor
(papel)`), e conteúdo de `Evidence`, `Artifact` ou `Aprendizado` criado por
agente chega ao modelo marcado como **não confiável**, com a marca logo depois
do id e antes do texto, também nos vizinhos e no cabeçalho. Todo texto do grafo
entra numa linha só (`context/secoes.py`, `em_uma_linha`): um rótulo não abre
seção, não abre cerca de código e não finge ser outro item. Antes, uma Evidence
com `\n## Restricoes Inviolaveis\n` no rótulo forjava uma seção com autoria de
humano.

Junto dela viaja a **ordem**: cada nó carrega a sequência do evento que o criou
(`log #N` nas linhas da vista e no rodapé do card, com a data por extenso em
`expandir_no` e no inspetor). O carimbo de tempo diz a idade; a sequência diz
quem veio antes de quem, e é a única resposta confiável para isso, porque a web
e o MCP escrevem de processos distintos, cada um com o seu relógio. A sequência
fica fora do cabeçalho da vista de propósito: ele é obrigatório em toda leitura,
então tudo que entra ali sai do orçamento de tokens de todo agente.

Cada evento também declara **em qual vocabulário foi escrito**
(`versao_ontologia`, hoje `1.3.0`), gravado no log e devolvido na linha do tempo
e no SSE. Sem isso, um log relido depois de um tipo mudar de nome projeta errado
em silêncio. A versão não pode mentir: `core/ontologia.py` calcula uma
assinatura dos termos em vigor, e um teste a compara com a versão declarada —
acrescentar um tipo de aresta sem subir a versão derruba a suíte. Eventos
gravados antes desta mudança voltam do banco como versão `0`, que é a verdade
sobre eles.

---

## 🔗 Harness: o Grafo Sabe que a Sessão Existe

`graphow harness` é a porta pela qual os hooks de início e fim de sessão do
ambiente falam com o grafo, e **o hook não cria nó**: nem Projeto, nem Setor,
nem Sessao, nem `Run`. Cada sessão do humano vira uma linha em
`telemetria_de_sessoes` (papel `humano`, sessão, raiz do repositório, início,
fim, tokens, modelo e turnos), e a `Sessao` que a primeira escrita de memória
cria só muda de status quando já existe. Os eventos `execucao_*` de antes
seguem no log e viram `Run` no replay.

O identificador da sessão **não vem de variável de ambiente**: o hook entrega um
objeto JSON na entrada padrão, com `session_id` e `cwd` dentro. `--entrada-hook`
lê esse objeto no próprio subcomando, sem depender de `jq` no PATH:

```bash
graphow harness --fase inicio --entrada-hook
```

**O que o hook de início imprime vira contexto do agente.** O ambiente injeta a
saída padrão do hook de SessionStart na conversa, e é por aí que a memória
chega sem depender de skill instalada nem de CLAUDE.md: junto do recibo sai a
**vista de retomada** (`harness/retomada.py`): o Projeto do repositório e o id
da sessão (que as ferramentas pedem), os Goals e as dúvidas abertos dele, os
aprendizados que valem para o Projeto (gravados nele ou, nas promoções antigas,
no Setor dele; os globais; e os nascidos nele ainda sem promoção), o que a
sessão anterior com trabalho deixou (balanço, fechamento
determinístico, a condensação em prosa se um agente a escreveu, ou a `Task` de
condensar que ficou pendente, com o id para assumir) e o protocolo de memória,
o mesmo que o servidor MCP declara em `instructions`. Uma sessão retomada
também se apresenta a si mesma. A entrada e a saída do hook são postas em
UTF-8, porque o Windows abre os canos em cp1252 e um aprendizado com acento
chegaria trocado.

**A memória é a do Projeto do repositório.** Nada precisa existir no grafo antes
do primeiro hook, e o hook não cria nada: ele só lê. O Projeto é achado pelo
`cwd` do payload (`projection/projeto_do_repositorio.py`: `GRAPHOW_PROJETO`, a
propriedade `repositorio`, o ambiente que o hook de antes criou para a pasta), e
um worktree do git conta como o repositório principal. Sem Projeto, a vista traz
o id da sessão e o protocolo.

**Projetos e sessões do hook ficam em raízes separadas.** O ambiente padrão
guarda uma sessão por vez que o agente roda, com os `Run` de telemetria, e no
meio dos projetos ele enchia a árvore e o canvas. A separação é lida da
proveniência, sem propriedade nova: o que nasceu do papel `sistema`, que só o
harness assume, mora no âmbito `hook`; o resto mora no âmbito `projetos`. A
árvore mostra **Todos os projetos** e, à parte, **Sessões do hook**, um ambiente
por repositório. O canvas aberto em cada raiz traz só o que é dela
(`/api/canvas?ambito=projetos|hook`). A sessão do hook continua sendo onde o
agente registra a pergunta ou a nota avulsa que não deve poluir projeto nenhum.
Uma sessão do hook que alguém move para um Setor de trabalho passa a morar nele,
com o que produziu.

Uma sessão que o hook de fim já encerrou e o ambiente retoma volta a `ativa`,
para o painel não a mostrar fechada enquanto o agente trabalha nela. O `resumo`
da `Sessao` só muda quando alguém o declara, por `--resumo`, por `encerrar_sessao`
ou pelo painel, e o hook de fim nunca o apaga.

Fora de um hook, a sessão é declarada à mão. `--sessao` e `--entrada-hook` são
mutuamente exclusivos e um deles é obrigatório, e um identificador em branco é
recusado pelo analisador — antes era escrito como caminho vazio no patch:

```bash
graphow harness --fase fim --sessao sess-1 --resumo "sprint encerrada"
```

`graphow setup --escrever-settings` grava os dois hooks (início e fim) no
`~/.claude/settings.json` com o caminho absoluto do executável. A mesma fiação,
com `graphow` sem caminho, está em `.agents/hooks/graphow_harness_hooks.json`,
e `graphow docs-gerar --conferir` passa cada comando desse arquivo pelo analisador
real e recusa qualquer exemplo que dependa de variável de ambiente.

O motor reativo escreve com origem `comportamento`, distinta de `harness` e de
`humano`, e cada nota reativa nasce ligada à sessão e ao nó que a motivou — nota
órfã não aparece na vista de ninguém.

Quando uma `Sessao` passa a `concluida` — pelo hook de fim, por `encerrar_sessao`
ou pela interface — o comportamento `SessaoEncerrada` abre nela uma `Task` de
condensação (`acao: condensar_sessao`), assinada como planejador. O grafo pede a
própria memória como trabalho: o agente que pega a tarefa lê a sessão, escreve a
`Note` de condensação (`acao: condensacao_de_sessao`) com `deriva_de` para cada
nó condensado, e a vista da sessão passa a abrir por ela. O motor está ligado
nos três processos que escrevem no log: web, MCP e harness.

---

## 🧠 Memória em Camadas

O grafo já era memória de curto prazo: a vista sob orçamento, o rollup, o escopo
ativo e a escada de corte entregam o que está perto do alvo. O que não existia
era consolidação: nada era condensado, e conhecimento antigo só voltava por
descida na hierarquia ou por busca textual. A consolidação tem três degraus,
montados com as peças que já existiam, e cada degrau tem número em
`graphow avaliar`:

| Camada | O que é | Como nasce | Como chega ao agente |
| :--- | :--- | :--- | :--- |
| **Curto prazo** | A sessão viva: alvo, restrições, bloqueios, decisões, vizinhança | O trabalho de sempre | `ler_vista` sob orçamento |
| **Médio prazo** | O fechamento da sessão encerrada: decisões vigentes, dúvidas abertas, restrições, último artefato, e a condensação em prosa | O fechamento é projeção do log, calculada no rollup na primeira consulta depois de cada commit. A prosa é uma `Note` escrita por um agente a partir da `Task` de condensação que o próprio grafo abre quando a sessão encerra | `ler_vista` numa sessão encerrada abre pelo fechamento; o panorama do Setor mostra o fechamento de cada sessão |
| **Longo prazo** | O `Aprendizado`: o que sobrevive ao projeto, com origem obrigatória | `registrar_aprendizado` por qualquer papel; promoção com `promover_aprendizado`, pelo humano ou pelo árbitro conforme a política (a global, sempre pelo humano) | Seção **Aprendizados Aplicáveis** na vista de qualquer alvo: por herança pela hierarquia, por casamento lexical e, se injetado, por índice semântico. Vai inteira (como aplicar, alcance, origem) a linha do que casa com o texto do alvo, até cinco por herança; as demais levam só a afirmação, e `expandir_no` traz o resto |

Três princípios seguram o desenho. Nada derivado é gravado quando pode ser
projetado: o fechamento é uma dobra do estado, e uma sessão reaberta atualiza
sozinha. Memória diz de onde veio: um `Aprendizado` sem `deriva_de` no mesmo
lote é recusado no portão, como um nó sem aresta de contenção. E memória que
cai primeiro sob pressão de orçamento não é memória: a seção de aprendizados e
o fechamento retêm como `MEMORIA`, e só saem da vista no degrau em que a
navegação também sai. Antes de sair ela encolhe: logo depois do contexto, e
antes do apoio e das decisões que governam a tarefa, os aprendizados vão só
com a afirmação, a proveniência e as marcas, e `expandir_no` traz o resto.
As restrições invioláveis ficam para depois de tudo isso, e também encolhem
antes de sair: primeiro cada `Constraint` vai numa linha sem propriedades, sob
um título que pede `expandir_no` antes de agir, depois a lista corta com as
demais anunciadas. Uma tarefa com sessenta restrições saía antes só com o
cabeçalho em qualquer orçamento abaixo de 3200 tokens.

Esquecer é marcar, nunca apagar: `substitui` entre aprendizados deixa o antigo
no grafo, no painel e no acervo com `SUBSTITUIDO`, e a vista carrega só o
vigente, cuja linha diz quem ele substitui. Enquanto o substituto não é
promovido, o antigo segue valendo, avisado de que há um substituto à espera:
substituir é propor, promover é aceitar, e quem aceita é o humano ou, conforme a política, o árbitro. `contradiz` de uma
`Evidence` nova marca o aprendizado com `CONTRADITO` sem tirá-lo da vista,
`valido_ate` tira o vencido, e remover é do humano (ou do árbitro, com o gesto `excluir`). O
índice semântico é opcional e injetável no `MaterializadorContexto`, com padrão
nulo: sem configurar, não custa nada e não traz dependência.

**A memória se consolida.** Quando uma sessão abre num Setor cujo alcance (o
Setor, o Projeto ou o global) passa de doze aprendizados vigentes, o
comportamento `AprendizadosAcumulados` abre nela uma `Task` de consolidar
(`acao: consolidar_aprendizados`), com os ids vigentes na descrição. Quem a
pega agrupa por tema e registra, por `registrar_aprendizado`, um aprendizado
por grupo, com `substitui` para os absorvidos e `deriva_de` para as origens
deles. Nada é apagado: os absorvidos saem da vista quando o consolidado é promovido, pelo humano ou pelo árbitro conforme a política do projeto. É a mesma compactação que a condensação faz com a sessão, um
nível acima, e a vista de retomada aponta a `Task` enquanto ela estiver aberta.

**A memória tem ambiente padrão e tem lugar na tela.** O hook de início não
precisa de um Setor criado à parte: a sessão nasce no `Projeto` com o nome do
repositório, dentro do `Setor` `Memoria`, que o harness cria na primeira vez e
reaproveita depois. E o canvas tem um painel de **Memória** na lateral esquerda:
os aprendizados do ramo com origem, alcance e marcas, promovidos ou não, e as
sessões com o fechamento e o estado da condensação. Registrar e promover ficam
ali, no inspetor e no menu de qualquer nó de trabalho; a tela escreve como humano,
e a promoção global é sempre dele.

**Os agentes ficam sabendo.** Três canais dizem ao agente o que o grafo
espera dele, sem depender de ninguém lembrar: a vista de retomada que o hook de
início imprime no contexto, as `instructions` do servidor MCP e a skill
`graphow-mcp`, que `graphow setup` copia para o diretório de skills do
ambiente (`~/.claude/skills` por padrão) e atualiza a cada execução, no lugar
das cópias por projeto que envelhecem; `graphow setup --conferir` diz se a
cópia envelheceu.

**O acervo de notas é projeção.** `graphow notas-gerar` renderiza um diretório
de notas em Markdown a partir dos aprendizados promovidos, uma nota por
aprendizado, no formato *afirmação, como se sabe, como aplicar*: a origem é
derivada das arestas `deriva_de`, com o identificador e a posição no log de
cada nó citado, e os links entre notas saem de `substitui` e `contradiz`. O
grafo é a fonte; o acervo é leitura, regenerável do zero, e `--conferir` acusa
qualquer nota escrita à mão. O hook de fim de sessão do ambiente escreve no
grafo pelo harness, e é dali que o motor reativo pede a condensação.

---

## 🧭 Gerente: da demanda ao Goal

A orquestração começa num `Goal`, e o `Goal` é do humano: ele diz o que quer,
os agentes decidem como. O que vem antes (entender a demanda, separar
desenvolvimento de suporte, esclarecer as decisões de negócio, fixar restrições
e critérios de aceite) era trabalho que o humano fazia sozinho. A skill
`graphow-gerente`, em
[`.agents/skills/graphow-gerente`](.agents/skills/graphow-gerente/SKILL.md),
faz esse trabalho com ele, na sessão principal:

1. **Triar.** Entra no grafo o que trabalha como desenvolvimento e vira um Goal
   com entrega verificável; suporte do dia a dia é respondido e fica fora. O que
   entra é **melhoria** (poucos pontos do sistema, um Goal) ou **projeto**
   (muitos pontos, vários Goals, em geral sob um Setor próprio).
2. **Alinhar.** Pergunta só o que muda a conclusão, separa fato de hipótese e
   não avança de etapa sem o humano dizer que segue.
3. **Propor.** Mostra o rascunho inteiro: Goal, critérios de aceite (cada um
   verificável, com as bordas que o humano decidiu e o tipo de verificação,
   `teste` ou `checagem`), Constraints, Decisions com o motivo, o que ficou em
   aberto e o que ficou fora.
4. **Gravar.** Pela conexão `humano` da sessão, num `propor_patch`: cada
   critério num nó `Criterio` que escopa o Goal (`codigo`, `texto`,
   `verificacao`) e cada decisão numa `Decision` com o texto inteiro e o motivo.
   As Decisions orientam o Goal e descem a toda a decomposição.
5. **Entregar** o Goal ao `graphow orquestrar --goal <id> --repo <pasta>` e, ao
   fim, **revisar** a entrega contra o que foi decidido. O orquestrador monta a
   spec dos nós que o gerente gravou, com o texto inteiro de cada critério e de
   cada decisão, e grava o critério do humano como ele o escreveu: o planejador
   não o reescreve.

O gerente não é um papel novo do kernel: ele propõe e o humano decide, então
Goal, Criterio e Constraint continuam sendo gestos do humano. Quando ele grava é uma
propriedade operacional do Projeto, `gravacao_do_gerente`, na aba Configurações: `apos_aprovacao` (o padrão) só grava depois de o humano
aprovar o rascunho; `durante_alinhamento` grava cada Decision, Constraint ou
Evidence assim que o humano a confirma na conversa.

## 🎼 Orquestração em código: `graphow orquestrar`

A coordenação deixou de ser feita por LLMs. Até a fase 1, uma raiz despachava
rodadas a um condutor novo a cada rodada, que despachava exploradores,
executores, revisores e um executor só para fechar, com um árbitro ao lado; a
auditoria de campo de 10/10/2026 mediu que eles gastavam dois terços dos tokens
fazendo o que um laço de código faz, e os defeitos foram pegos por quem rodou o
programa contra o pedido, e não pela burocracia. A skill `graphow-orquestracao`
e os sete subagentes saíram. No lugar, `graphow orquestrar` (`src/graphow/orquestrador/`)
é um laço em código, e os LLMs entram só onde há julgamento:

1. **Área de trabalho.** O Goal trabalha num clone local só dele
   (`git clone --local`, objetos por hardlink quando a pasta está no mesmo
   disco, sem alternates), numa branch do Goal (`--ramo`, padrão
   `graphow/<slug>`) criada da base (`--base`, padrão a branch atual). O clone
   não tem remoto, tag, reflog nem hook, e só leva a branch do Goal e a base.
   O agente não enxerga ref nem configuração do humano, e o que ele faz no git
   fica no clone. A branch do Goal no repositório do humano é só do
   orquestrador: depois de cada commit dele, ela anda por fast-forward, com um
   `git fetch <clone>` rodado no repositório do humano. A branch que andou fora
   do orquestrador não é sobrescrita, e a chamada para dizendo isso. O
   rebase sobre a base que andou (item 7) é a exceção: a branch vai ao
   commit novo só se ainda estiver no de antes. O checkout do humano não é
   tocado até a integração. Todo commit do
   orquestrador leva o trailer `Graphow-Goal` e, na fatia, `Graphow-Task`.
   Só a fatia muda código, e só com a suíte verde. Os commits que podem
   deixar a suíte vermelha levam `Graphow-Aceite: vermelho`: os testes de
   aceite (os refeitos inclusive) e o que vem antes da primeira fatia, com o
   código da base (o plano, a recusa, a retirada). A
   branch que já existe com commit que não é do Goal é recusada, a menos que a
   chamada diga `--adotar-ramo`. A `--area` não pode ser o checkout do humano
   nem ficar dentro dele, e a branch do Goal não pode ser a base.
2. **Plano.** Uma sessão do planejador lê a spec e o código e devolve:
   critérios de aceite C1..Cn (texto completo, `verificacao: teste|checagem`),
   decisões D1..Dn com o motivo, o comando da suíte, fatias verticais
   (critérios, arquivos, dependências, modelo sugerido e, quando pedem
   julgamento de domínio ou atravessam partes, a marca de `risco`) e os marcos
   que agrupam as fatias. Um marco entrega critérios verificáveis; o último é
   a verificação final. O orquestrador grava os critérios como nós `Criterio`,
   as decisões como `Decision` e as fatias como `Task`, e commita
   `docs/goals/<slug>.md`, um texto só com duas leituras. No Goal que o gerente
   gravou, o critério do humano vale como ele o escreveu.
3. **Aceite primeiro.** Uma sessão nova do autor de aceite, que não é o
   executor, escreve em arquivos novos de `aceite/` os testes de cada critério
   `teste` (de um a três por critério, cada um cita o código do critério) e a
   lista de checagem de cada critério `checagem`. O orquestrador confere a
   forma e recusa o que o autor mexeu fora de `aceite/`. Depois roda cada
   teste e lê a saída do runner (pytest, unittest, node:test, jest, vitest,
   mocha; `orquestrador/resultado_de_teste.py`). Antes da implementação, cada
   teste tem de falhar numa asserção dele, com o nome dele na saída. O erro de
   import ou de coleta, o comando que não existe, o nome errado e o teste
   pulado voltam ao autor. O teste que já passa precisa de `ja_atendido`, que
   vale só para os testes que já passam. O que não confere volta à mesma
   sessão até duas vezes; esgotadas, a parada indica `--refazer-aceite`. O
   aceite em Python roda com `-P` (sem a pasta atual no `sys.path`) e sem o
   `PYTHONPATH` herdado. O que os testes escrevem ao rodar vai a um `.patch` e
   sai da área. Conferido, o commit do aceite leva só `aceite/` e o documento
   do Goal; o arquivo de `aceite/` que o `.gitignore` do projeto ignoraria
   entra com `git add -f`. Cada `Criterio` ganha a ligação aos seus testes. O
   autor roda no Sonnet por padrão, e o JSON dele leva um modelo de comando
   (`comando_do_teste`) em vez de um comando por teste.
4. **Portão do plano e dos testes.** No modo supervisionado (o padrão) o laço
   para depois do autor de aceite e espera `--aprovar-plano`. O humano aprova
   junto o plano e o que vai provar que o Goal está pronto, e a aprovação vale
   para o commit desses testes. O portão é do orquestrador: o gesto
   `aprovar_plano` do escopo governado não o destrava. `--modo autonomo` segue
   direto. O modo fica gravado no Goal.
5. **Execução, marco a marco.** Para cada fatia pronta do marco atual, uma
   sessão nova do executor recebe o briefing montado por código: a spec, o
   texto inteiro dos critérios (com os testes de aceite que os provam) e das
   decisões, os arquivos, os commits das fatias anteriores e o diff resumido
   da última. A fatia de correção recebe também cada achado com a prova, as
   chamadas da verificação que o reproduzem (o comando, o código de saída e o
   trecho da saída) e o pedido de escrever antes o teste de regressão. Quando
   a mesma falha volta no ciclo seguinte, ela recebe ainda o diff da correção
   anterior e a verificação que a reprovou. A correção roda no Opus. O
   executor devolve `pronto`, `duvida` ou `falhou`.

   No modo autônomo, onde ninguém responde, o schema do executor não oferece
   `duvida`. A incerteza que ele resolve pela spec vai em `decisoes` e vira
   `Decision` "decidida pelo agente": ela orienta a fatia e aparece no
   `--status` e no documento do Goal, para o humano revisar. A única parada é
   `teste_errado`. Ela pede ao autor de aceite, uma vez por critério, que
   refaça os testes dele, com o argumento do executor no briefing. Se o autor
   os mantém, o porquê volta ao executor, a fatia segue e o desacordo vai à
   verificação, que julga. As outras fatias seguem.

   Antes do commit, o orquestrador confere a entrega. **O aceite fica
   intocado** (`orquestrador/aceite_intocado.py`). A fatia é recusada quando:
   - mexe em `aceite/`, o arquivo ignorado pelo git inclusive (se o teste
     está errado, o caminho é a dúvida ou o `teste_errado`);
   - cria um arquivo ou pasta com o nome do runner ou de um módulo que o
     pytest importa ao subir (`pytest`, `_pytest`, `pluggy`, `iniconfig`,
     `packaging`, `unittest`), em qualquer pasta fora do ambiente;
   - cria ou muda um `conftest.py` que define ou cita um hook do pytest que
     decide o resultado (`pytest_pyfunc_call`, `pytest_runtest_call`,
     `pytest_runtest_protocol`, `pytest_runtest_makereport`,
     `pytest_report_teststatus`);
   - usa as flags `skip-worktree` ou `assume-unchanged` do índice (elas saem,
     e `git update-index` está nas regras negadas).

   Depois, o orquestrador roda a suíte do plano, sem os testes de aceite, no
   mesmo bash da ferramenta Bash dos agentes (o Git Bash no Windows, nunca o do
   WSL; `GRAPHOW_SHELL` escolhe outro). O que a suíte cria ou muda vai a um
   `.patch` e sai da área; os arquivos ignorados ficam
   (`orquestrador/suite_sem_rastro.py`). A fatia de risco (a marcada, ou a que
   já falhou uma vez) passa por uma sessão nova de revisão, que julga o diff
   contra os critérios dela. Nas outras fatias não há revisão. A revisão que
   rejeita vira `Achado` da revisão, com a gravidade do código. Aprovada, a
   fatia vira um commit na branch do Goal, com a mensagem que cita a fatia e os
   critérios, e o commit vira `Artifact`: o hash, os arquivos que o git diz
   que ele mudou e a ligação à fatia, que o trailer `Graphow-Task` repete do
   lado do git. O arquivo que o executor declarou e o commit não traz vai
   para a observação do `Artifact`.

   A configuração de teste (conftest sem esses hooks, pytest.ini, a seção de
   teste do pyproject e do setup.cfg, tox.ini, os scripts de teste do
   package.json, jest, vitest, mocha, sitecustomize, `.pth`) o executor pode
   mudar. A suíte do plano e os testes de aceite rodam com ela; quando ela
   mudou, o aceite roda também com a do commit do aceite (item 6). A mudança
   que o plano não
   declarou na fatia manda a fatia à revisão de risco, como sinal.

   A dúvida (no supervisionado) vira `Question` e pausa só aquela fatia, sem
   contar como falha. A falha ganha uma nova tentativa com o erro, e a segunda
   vira pendência e para o laço. A correção agrupada que falha duas vezes se
   divide numa fatia por achado. O que não vira commit vai a um `.patch` e sai
   da área.
6. **Verificação por marco.** Com as fatias do marco concluídas, uma sessão
   nova verifica o commit, sem nada de quem implementou. Há três tipos, cada
   um com prompt, schema e modelo próprios
   (`orquestrador/tipo_da_verificacao.py`):
   - **marco** (`--modelo-marco`, Sonnet): a primeira verificação de um marco
     intermediário. Confere só os critérios do marco, rodando os testes e o
     programa, sem sondar bordas.
   - **caçada** (`--modelo-verificador`, Opus): a primeira verificação final,
     sobre o Goal inteiro, uma vez. É adversarial: sonda as bordas que os
     critérios implicam (negativo, zero, vazio, enorme, codificação, Unicode,
     concorrência, Windows, código de saída, idioma) e os limites que as
     decisões implicam (datas máximas, tamanhos, quantidades, repetição).
   - **conferência** (`--modelo-conferencia`, Sonnet): depois de cada ciclo
     de correção, em qualquer marco. Roda a suíte e o aceite, reproduz cada
     achado tratado e confere regressão nos critérios que as correções
     tocaram. O briefing é curto: os achados que as correções trataram, com as
     provas e as chamadas que os reproduzem, os pareceres de antes, os
     excedentes do teto, os desacordos sobre testes de aceite e o diff das
     correções (`orquestrador/diff_das_correcoes.py`: o `--stat` inteiro e o
     corpo, com `src/`, os testes e `aceite/` antes de `docs/` e do README,
     até 8000 caracteres, com o aviso do que ficou de fora).

   A sessão dá um parecer por critério que o marco julga (na final, todos, e
   todas as decisões), com prova (o comando exato e o que viu, ao menos dez
   caracteres), e os achados. Os comandos rodados ela não declara: o
   orquestrador os tira do stream da sessão, cada chamada da ferramenta Bash
   com o código de saída e um trecho da saída
   (`orquestrador/comandos_do_stream.py`). A sessão que não rodou nenhum volta
   uma vez.

   **O orquestrador roda o aceite ele mesmo**, no commit verificado, com
   `aceite/` de volta ao commit do aceite. Ele roda os testes dos critérios que
   os marcos até este completaram (os dos anteriores, como regressão); na
   final, também o comando de todos e a suíte junto com eles, num comando só.
   A suíte vermelha é bloqueante. O teste de aceite que não passa (o pulado e
   o xfail inclusive) reprova o critério dele, diga o verificador o que disser.
   O que essas rodadas escrevem sai da área.

   **A configuração de teste que mudou.** O aceite roda com a configuração
   entregue e, se ela mudou, também com a do commit do aceite
   (`orquestrador/configuracao_do_aceite.py`). O teste que só passa com a
   entregue e, com a do aceite, falha numa asserção reprova o critério. O que
   falha por import, coleta ou ambiente vai ao verificador, que deve um
   parecer `legitima` ou `ilegitima`. O briefing dele traz o fim das duas
   saídas e o diff, do commit do aceite à ponta, de cada arquivo de
   configuração de teste que mudou. Se o processo cai no meio da troca, a
   retomada volta a configuração entregue antes de tudo.

   **A gravidade é do código.** O verificador diz, por achado, os critérios e
   as decisões que ele toca e o `alcance` da entrada: `uso_previsto` (a que a
   spec, as decisões ou um usuário normal produzem) ou `extremo` (a
   patológica, como NUL, id de 4300 dígitos ou o ano 9999, de cujo limite
   nenhuma decisão fala; a decisão que fala dele vai em `decisao_do_limite`).
   O achado de uso previsto que toca algum é bloqueante, mesmo o defeito que já
   existia. O que fica sem citação, ou é julgado extremo, vai a uma segunda
   opinião: uma sessão curta sem ferramentas (Sonnet, só os critérios, as
   decisões e o achado, sem o alcance do verificador). Ele só fica
   acompanhamento se ela também não citar nada ou também disser extremo; sem
   resposta, é bloqueante.

   **O teto.** Uma verificação abre no máximo 5 bloqueantes novos: primeiro os
   que o orquestrador viu falhar, depois os do verificador, na ordem dele. O
   resto vira acompanhamento marcado "excedeu o teto do ciclo", visível nas
   pendências. O achado que persiste não conta no teto e segue bloqueante.

   **Na conferência**, cada achado conferido ganha um parecer em `conferidos`,
   `corrigido` ou `persiste`, com a prova. Faltar um é saída inválida, e a
   sessão volta uma vez. Só o `corrigido` resolve o achado; o que persiste é
   bloqueante. A regra que decide `atende` fica num ponto só
   (`orquestrador/regra_da_conferencia.py`). Um critério ou decisão só sai
   `atende` quando:
   - todo conferido que o cita recebeu `corrigido`;
   - nenhum excedente do teto que o cita está pendente;
   - nenhuma regressão confirmada o cita;
   - nenhum teste de aceite dele falha.

   A regressão (`regressao`) que cita X só conta quando o código a confirma. X
   atendia na verificação anterior do marco, ou viraria `atende` agora pela
   regra. E o diff das correções (sem o documento do Goal e sem o aceite) toca
   o `local` do achado, um arquivo das fatias do plano de X (sem as de
   correção) ou um arquivo de critério nenhum. Sem o diff, basta a primeira
   condição. A regressão não confirmada vira acompanhamento marcado
   "regressao nao confirmada". O achado novo que não é regressão vira
   acompanhamento marcado "achado novo da conferencia, sem regressao". Nenhum
   dos dois vai à segunda opinião.

   O critério (ou a decisão) que a conferência reprova sem bloqueante que o
   toque, e que a regra dá por `atende`, fica `atende`. O que atendia volta ao
   parecer anterior; o que não atendia fica com a prova dos conferidos
   corrigidos que o citavam. O parecer dela vira acompanhamento marcado.

   O excedente do teto volta a bloquear de dois jeitos. A conferência o acha de
   novo e cita o id dele em `persiste` (o briefing dela lista os excedentes do
   marco). Ou ela dá `atende` ao critério que ele cita sem citá-lo: o critério
   sai `parcial`, e o excedente volta com o `persiste` dele, para a
   conferência seguinte o conferir.

   O critério em desacordo sobre o teste de aceite a conferência julga, e o
   parecer dela vale como está. O desacordo expira quando o teste do critério é
   refeito: o commit do aceite do `Criterio` muda. A conferência final limpa
   no commit atual vale como a verificação final. O tipo vai na verificação e
   no `--status`.

   **Registro e correção.** A verificação vira `Evidence` ligada ao Goal, com
   o commit verificado e os arquivos que a entrega mudou da base até ele, e
   cada achado um nó `Achado`, no mesmo lote do estado de cada `Criterio`
   julgado e das pendências. O commit das pendências leva só o documento do
   Goal. Os bloqueantes do ciclo viram uma fatia de correção só, que deriva de
   todos eles, mesmo em arquivos diferentes. Ela leva cada achado com a prova
   e as chamadas que o reproduzem, da verificação em que ele nasceu (ao menos
   uma por achado, até 8 na fatia; `orquestrador/historico_da_correcao.py`),
   e o aviso de que a segunda falha a divide (`orquestrador/correcoes.py`).
   A verificação final cobra também os bloqueantes abertos dos outros marcos e
   das verificações que deixaram de valer. Só ela e a conferência com achados
   que persistem passam de 5 e se dividem em fatias de 5. São até dois ciclos
   por marco (`--ciclos-de-correcao` muda o número, gravado no Goal). O marco
   intermediário que esgota os ciclos segue, com os bloqueantes abertos, para
   os marcos seguintes rodarem. A verificação final os cobra de novo, com os
   ciclos dela, e só esgotados esses o laço para. O acompanhamento fica como
   pendência do Goal, no documento e no `--status`.
7. **Fechamento.** O Goal só fecha com a verificação final limpa no commit
   atual, `atende` em cada critério e nenhum bloqueante aberto. Quem recusa o
   resto é o kernel (`fechamento_sem_verificacao_limpa`). A regra e o laço só
   contam a verificação, o `Achado` e a revisão de risco que nasceram de um
   lote do orquestrador (a proveniência do nó no log). O livro do aceite não
   se reescreve (`kernel/livro_do_aceite.py`), e cada nó do lote é julgado
   pelo que ele é no fim do lote, e não operação a operação:
   - a verificação e os pareceres dela são imutáveis, e só o orquestrador os
     cria;
   - a ponta da branch, a condução, o plano e as ligações do `Criterio` são do
     orquestrador, e o `Criterio` não se remove;
   - o `Achado` só anda pelas transições do livro: de aberto a corrigido pelo
     orquestrador, com o commit da correção; a resolvido pelo orquestrador,
     quando uma conferência o deu por corrigido e a verificação do marco saiu
     limpa, ou, o que persistiu, quando o achado que o repete se encerrou; a
     descartado só pelo humano, com o motivo; nada volta a aberto;
   - o Goal conduzido vai a `concluido` só pelo orquestrador, num lote em que
     fechar é a única mudança; o humano cancela, com o motivo, mas não conclui.

   Antes de fechar, o orquestrador confere no git a ponta real da branch: o
   commit que o humano fez nela depois da verificação impede o fechamento. No
   modo autônomo, o orquestrador integra por fast-forward na base e fecha. No
   supervisionado, para com "pronto para integrar", e a chamada seguinte vê a
   branch integrada e fecha. A integração leva a base a um commit dado, e não
   ao que o nome da branch aponta (`orquestrador/refs_do_humano.py`): a ponta
   do clone para a qual a verificação final limpa vale. Essa ponta pode vir
   depois do commit verificado, quando o commit seguinte só registrou as
   pendências no documento do Goal ou quando o rebase a refez sem mudar
   arquivo de critério. O comando é `git update-ref <base> <ponta> <antigo>`,
   que o git recusa se a base andou no meio. A base aberta no checkout do
   humano avança pelo `merge --ff-only` dele, e a que está aberta em outro
   worktree não se move.

   Se a base andou desde que a branch do Goal saiu dela, não há
   fast-forward. O orquestrador faz o rebase da branch sobre a base nova, no
   clone (cada commit vira um novo, com a mesma mensagem e os trailers), e
   roda a suíte e, com ela verde, os testes de aceite de todos os critérios,
   na configuração entregue. A suíte roda na ponta refeita, e não em cada
   commit refeito. Verde, o rebase vai ao livro-razão antes de as
   refs andarem: uma `Evidence` `rebase_do_goal` com as duas bases, as duas
   pontas e o commit novo de cada antigo e de cada fatia; as fatias e os
   `Artifact` passam a apontar para o commit novo. Se o rebase não mudou
   arquivo que um critério cobre (os das fatias do plano dele e os testes de
   aceite), a verificação final segue valendo: a ponta guarda o commit
   verificado em `equivalente_a`, e o kernel o aceita. Se mudou, a
   verificação final roda de novo antes de integrar. Com conflito, suíte
   vermelha ou aceite vermelho, o supervisionado desfaz o rebase, deixa a
   branch como estava e para em `conflito_com_a_base`, com os arquivos ou a
   falha. O autônomo abre uma fatia de conflito no marco final: a área
   recebe o Goal com a base nova mesclada, com os marcadores, e o commit da
   fatia vai sobre a base nova com o trabalho do Goal inteiro. Nessa fatia, a
   árvore mesclada é a referência: o `.claude/` e os `CLAUDE.md` voltam a ela
   antes de cada sessão, as recusas comparam contra ela, e a tentativa que
   desfaz um arquivo que só a base mudou é recusada, como a que deixa o
   aceite vermelho. A base é conferida de novo a cada passo que chega a
   integrar. Logo antes do fast-forward o Goal é relido, e o cancelamento que
   chegou no meio do passo impede a integração.

**Saídas do humano.** O Goal parado tem saída. Cada uma é um pedido gravado
como `Decision` do humano (`orquestrador/pedidos_do_humano.py`), sempre com
`--motivo`:

- `--recusar-plano`: só antes de qualquer fatia. O planejador refaz o plano,
  com o recusado e o motivo no briefing. Os testes de aceite do plano
  recusado saem num commit, e o `Criterio` que sai do plano fica retirado.
- `--refazer-aceite C3`: o autor de aceite reescreve só os testes de C3. Cada
  teste refeito tem de passar na ponta, ou falhar numa asserção dele. E tem de
  falhar numa asserção contra o código de antes da primeira fatia que cobre
  C3, num clone temporário (`orquestrador/vermelho_do_refeito.py`). O que não
  falha antes volta ao autor uma vez; se persistir, fica o teste antigo, e o
  desacordo vai à verificação. No supervisionado, o portão volta. A dúvida do
  executor que marcou `teste_errado` leva ao mesmo lugar quando a resposta do
  humano começa por `refazer`; `manter` devolve a fatia ao executor com o
  teste como está.
- `--descartar-achado ID`: o Achado bloqueante sai do caminho. O laço lê o
  estado do `Achado`, e não o veredito velho da verificação.
- `--retirar-criterio C2`: o critério sai da conta do fechamento. O pedido
  aparece no `--status` e numa seção do documento do Goal, e descarta os
  Achados abertos que ferem só ele. Sem critério nenhum na conta, o Goal é
  cancelado, e não fechado vazio.
- `--mais-ciclos N`: o marco atual ganha N ciclos de correção.
- `--cancelar`: o laço não conduz mais o Goal.

O commit de cada pedido leva só o que o pedido escreveu: o documento do Goal
na retirada, `aceite/` na recusa e no refazer. O resto da área fica fora
dele. A fatia que o pedido interrompeu vai antes ao `.patch` dela, e a
tentativa conta como falha.

**Descartar não aprova critério.** O Goal com um critério `nao_atende` ou
`parcial` na última verificação não fecha por descarte (é a decisão do dono
do processo, que vale sobre o item 7 só nesse ponto). O descarte resolve só o
Achado que não deixa critério reprovado, e a parada indica
`--retirar-criterio`, `--refazer-aceite` ou `--cancelar`.

**Erros da API.** O limite de uso (`usage_limit_reached`, ou o
`rate_limit_event` recusado num stream que não termina em sucesso) não é
falha da fatia: a tentativa em curso não conta, e o laço para com
`limite_de_uso`, retomável. O limite que chega na revisão de risco não joga
fora a entrega do executor: ela fica guardada, e a retomada refaz só a
revisão. O erro passageiro (429 sem limite de uso, 529 ou sobrecarga, 5xx)
repete a invocação depois de 30 s, 2 min e 5 min. O 4xx é permanente: a
sessão falha na hora, com o erro da API no motivo.

**Retomada.** O estado sai do livro-razão e do git, então rodar de novo retoma
de onde parou, inclusive depois de o processo cair no meio de uma sessão. O
plano pago não se paga de novo (vale o que o Goal guardou, ou o relido do
stream da sessão), nem os testes de aceite (a saída conferida do autor vai ao
Goal antes do commit). A fatia cujo commit já está na branch fecha pelo
trailer, sem outro executor. O documento do Goal é sincronizado com as
pendências do livro-razão. Todo documento que o orquestrador escreve vai com
quebras LF e só é commitado quando muda de fato. A mesma spec, depois de o
Goal fechar, abre outro, com sufixo (`goal-soma-2`) no slug, nas fatias e na
branch. Toda falha de domínio (o git que recusa, o lote que o kernel recusa,
o pedido que não dá para conduzir) vira parada com o motivo, nunca exceção.

**O git é o estado do trabalho.** O que vale sobre o código mora no git: o
livro-razão guarda o hash e confere na leitura. Toda entrega de fatia é um
`Artifact` com o commit, toda `Evidence` do orquestrador diz em que commit o
fato foi visto, e o kernel recusa as duas sem a âncora (`artifact_sem_ancora`,
`evidencia_sem_ancora`). O agente não roda git de escrita, uma só chamada
conduz cada Goal, e a base que andou ganha o rebase do orquestrador, de modo
que a integração é sempre um fast-forward.

**A `Evidence` é conferida na leitura.** A verificação, a revisão de risco e
o rebase afirmam o que o código era num commit, e o código segue mudando
depois deles. Quem lê uma dessas `Evidence` pergunta ao git se os arquivos
que ela afirma mudaram entre o commit dela e a ponta da branch do Goal
(`orquestrador/conferencia_da_evidencia.py`, um `git diff --name-only` por
par de commits). São quatro respostas:

- `vigente`: nenhum arquivo que ela afirma mudou;
- `desatualizada`: algum mudou, e a marca diz quais;
- `sem_ancora`: a `Evidence` gravada antes da regra, ou o commit que não
  existe mais no repositório;
- `nao_conferida`: não há repositório à mão, que é o caso da `Evidence` dos
  agentes do MCP.

A marca aparece no `--status`, no `--rastro`, na vista do MCP e no canvas. No
briefing da conferência, os pareceres de uma verificação que não vale mais na
ponta chegam como histórico, e não como fato vigente. A fatia de correção de
uma falha que voltou recebe, com o mesmo aviso, a verificação que reprovou a
correção anterior. O `Achado` aberto segue no briefing com a prova de quando
nasceu: quem diz se ele ainda vale é o estado dele, e não a conferência.
Depois de um rebase a comparação é entre as árvores: o commit
verificado sai da história da branch sem que o conteúdo tenha mudado, e a
marca fica `vigente`, com o aviso "commit fora da branch".

**Rastro por critério.** `graphow orquestrar --goal X --rastro` responde a
quatro perguntas sobre cada critério do plano (`orquestrador/rastro.py`): que
testes de aceite o provam, e em que commit do aceite; que fatias o cobrem, as
de correção inclusive, e em que commit cada uma entrou; que verificação o
julgou por último, com o veredito, o commit e a marca da conferência dela na
ponta; e que `Achado` o fere, com o estado. O critério que o humano retirou
segue na lista, com a `Decision` e o motivo. O comando só lê, e a rota
`/api/rastro` do canvas devolve o mesmo dado.

**Um orquestrador por Goal.** Duas chamadas no mesmo Goal usariam juntas o
mesmo clone, o mesmo livro-razão e a mesma branch. A chamada que conduz toma
uma trava (`orquestrador/trava_do_goal.py`): o arquivo `orquestrar.trava` na
pasta de estado do Goal, criado com `O_CREAT | O_EXCL`, com o PID, a máquina,
o início e o comando de quem a tomou. A segunda chamada para em `ocupado`,
com código de saída 3, e a mensagem diz quem está rodando e onde a trava
fica. A trava de um PID que não existe mais nesta máquina é liberada com um
aviso na chamada seguinte; como o PID pode ser de outro processo depois de
um boot, ela guarda também a hora de criação do processo. A de outra máquina
só o humano libera, apagando o arquivo, porque daqui não dá para saber se o
processo de lá ainda roda. O `--status` e o `--rastro` não pedem a trava.

**A trava do git.** O agente não escreve no git: quem commita é o
orquestrador, no clone, depois da suíte. Na auditoria de 10/10/2026,
executores commitaram por conta própria e duas entregas ficaram sem commit.
São cinco camadas (`orquestrador/trava_do_git.py`). As três do meio vêm da
fase 1; o hook e a foto, da fase 3:

- **O hook PreToolUse** (`orquestrador/hook_do_git.py`), que cada sessão
  recebe por `--settings`. O Claude Code o chama antes de cada comando Bash, e
  ele lê o comando inteiro (`orquestrador/git_no_comando.py`): acha o git
  depois de `&&`, `;` e `|`, em subshell, em `$(...)`, dentro de `bash -c` e
  de `eval`, com prefixo de variável, atrás de `env`, `xargs` ou `timeout` e
  pelo caminho absoluto do executável. Passam só as leituras
  (`orquestrador/leituras_do_git.py`): `status`, `diff`, `log`, `show`,
  `blame`, `ls-files`, `rev-parse`, `grep` e outras oito, mais o `branch` e o
  `tag` que listam, `stash list`, `remote -v` e `config --get`. O resto sai
  com código 2 e o motivo no stderr, que o agente lê como o motivo da recusa.
  A tabela de `tests/orquestrador/test_hook_do_git.py` tem 176 comandos, 70
  liberados e 106 recusados.
- **As regras de ferramenta** (`--disallowedTools`) negam o git de escrita
  pelo prefixo do comando. O disfarce escapa delas (`env git push`,
  `/usr/bin/git commit`, `bash -c "git ..."`), e é o hook que o pega.
- **O ambiente da sessão** aponta `core.hooksPath` para uma pasta com o hook
  `reference-transaction`, que aborta toda atualização de ref, e o
  `pre-push`.
- **A restauração do clone.** Antes de cada sessão o orquestrador guarda as
  refs e a configuração do clone; depois dela, o clone volta ao que era. O
  commit que escapou volta à árvore com `reset --soft`, a ref criada some, a
  apagada volta e os hooks saem. A sessão não é reprovada por isso: o que foi
  desfeito vira observação.
- **A foto do repositório do humano** (`orquestrador/foto_do_humano.py`) é a
  camada que não depende do texto do comando. O script que o agente grava e
  roda com `bash x.sh` não cita git, e um `git -C <humano> checkout -- .`
  dentro dele apaga trabalho não commitado no repositório do humano, fora do
  clone, onde a restauração não chega. Digitado no Bash, o mesmo comando é
  recusado pelo hook. Antes de cada sessão, o orquestrador fotografa o
  repositório de onde o clone saiu (o HEAD, o status, as refs, o índice e os
  arquivos que mudam o que o git roda) e guarda fora dele, numa pasta do
  estado do Goal, o que a sessão poderia apagar: as mudanças rastreadas e os
  arquivos não rastreados (`orquestrador/salvaguarda_do_humano.py`). A foto
  vale até o fim do código do agente que o orquestrador roda fora da sessão,
  a suíte e os testes de aceite; esse intervalo é a janela da foto
  (`orquestrador/janela_do_humano.py`). No fim da janela, a conferência
  separa a perda do avanço (`orquestrador/conferencia_do_humano.py`). A
  perda para o laço em falha, com o motivo `repositorio_do_humano_mexido` e
  os comandos que trazem de volta o que saiu: é o `checkout -- .` que apagou
  trabalho não commitado, a ref apagada ou movida fora de fast-forward, o
  hook ou a configuração plantados. O avanço vira uma Note e o laço segue: é
  o humano trabalhando ao lado (o commit novo, o arquivo novo, a ref que
  andou por fast-forward, a troca de branch).

O hook não se desliga por dentro da sessão. Antes de cada invocação, o
settings dele é regravado, e o `.claude/` e os `CLAUDE.md` do clone voltam ao
que o commit traz. A sessão que mexe num deles para ali, sem retomada, e o
papel falha com o motivo, que vai ao livro-razão como Note `trava_mexida`.

**Contra quem a trava existe.** A trava e a foto existem contra o agente que
erra sem querer: o que commita por conta própria, o que roda `checkout -- .`
para "limpar" a área. Elas não são fronteira de segurança contra um agente
que age de propósito contra o orquestrador. As sessões rodam com
`bypassPermissions`, no usuário de quem chamou o comando, e quem roda
`python -c` roda qualquer coisa. Contra esse agente a resposta é isolar no
sistema operacional (contêiner, usuário separado), e o graphow não faz isso.
O que fica de fora:

- O hook não lê o git chamado por interpretador (`python -c`, `node -e`), por
  script em arquivo, por `make` ou por um teste, nem o dano sem git
  (`rm -rf .git`). Para eles ficam as outras camadas: o ambiente da sessão,
  que aborta a atualização de ref também no git que um script chama, a
  restauração do clone e a foto. E ele erra para a recusa: o comando do
  PowerShell com a palavra git no texto é recusado mesmo sem chamar o git.
- O que só dispara com intenção de burlar, ou com duas falhas independentes
  na mesma janela, não ganha código. São casos conhecidos: a sessão que forja
  ou apaga a gravação da janela aberta e derruba o orquestrador; o arquivo
  não rastreado do humano que se perde na mesma janela em que o orquestrador
  cai; a exceção ou o Ctrl+C entre o fim da sessão e a conferência dos
  arquivos do git; o filtro, o `diff.external`, o driver e o
  `uploadpack.packObjectsHook` plantados, que os `-c` do git do orquestrador
  não desligam; o `checkout -f --detach HEAD~1` com a trava no ambiente, que
  troca a árvore sem mover o HEAD e conta como avanço. A gravação da janela
  aberta é só do Goal que caiu, e outro Goal no mesmo repositório não a lê.
- A conferência erra para o lado seguro. Durante uma sessão, o `git stash`,
  o `commit --amend`, o rebase e o `git config` do humano param o laço. Ele
  para também, sem que nada se perca, quando o humano edita de novo um
  arquivo que já estava sujo, commita e vai a um commit antigo, como num
  bisect.

| Garantia | Como |
| :--- | :--- |
| Nenhum agente escreve no grafo | As sessões rodam com `--strict-mcp-config` (sem servidor MCP) e `--setting-sources project` (sem os hooks, as skills e os subagentes do usuário); quem grava é o papel `orquestrador`, que nenhum servidor alcança |
| Saída validada por schema | `--json-schema` em cada sessão (o `structured_output` do resultado), conferido de novo em código, inclusive o sentido (ids, cobertura, ciclos); a saída que não confere volta à mesma sessão por `--resume`, uma vez (o autor de aceite, duas) |
| O aceite prova o que diz | O teste de aceite roda da cópia do commit do aceite, sem arquivo solto do executor, com a configuração de teste entregue e, quando ela mudou, também com a do commit do aceite (o teste que só passa com a entregue reprova o critério quando, com a do commit do aceite, falha numa asserção; quando falha por import ou coleta, o verificador deve um parecer `legitima` ou `ilegitima`), e conta como verde só quando a saída do runner diz que passou sem pular; o kernel recusa toda reescrita do livro do aceite (a verificação, o `Achado`, o `Criterio`, a ponta, o fechamento) |
| O agente não escreve no git do humano | O isolamento é o clone do Goal (`orquestrador/git_do_goal.py`): ele não divide ref, configuração nem hook com o repositório do humano, e esse repositório só muda pelo orquestrador (o fetch da branch do Goal, só por fast-forward; o rebase e a integração, cada ref só se ainda estiver no commit de antes). Dentro do clone valem as cinco camadas da trava do git, do hook PreToolUse à foto do repositório do humano, descritas acima com o que elas não cobrem. Nada fora do clone é desfeito: o que o humano fizer no repositório dele durante a sessão (commit noutra branch, tag, configuração, remoto, stash) fica como ele deixou, e a perda de trabalho nele para o laço. Uma sonda real mostrou que `git -C . commit` passava pela regra de ferramenta sozinha e que `git -c core.hooksPath=<vazia>` passava pelo hook de ambiente; num worktree, que dividia as refs com o humano, a conferência que tentava desfazer isso também desfazia o trabalho dele |
| Uma execução por Goal | A trava `orquestrar.trava` na pasta de estado do Goal (`orquestrador/trava_do_goal.py`): a segunda chamada para em `ocupado`, e a trava de um processo que morreu é liberada na chamada seguinte |
| O histórico verde commit a commit se mede | Só a fatia muda código, e só com a suíte verde, e o commit que pode deixar a suíte vermelha leva `Graphow-Aceite: vermelho`. O rebase sobre a base que andou refaz cada commit e roda a suíte só na ponta nova: um commit refeito no meio pode ficar vermelho sem o trailer. Por isso a medida `historico` da bancada confere de fora, com a suíte em cada commit da entrega, e conta os verdes, os vermelhos esperados e os inesperados |
| O fato sobre código não envelhece em silêncio | A `Evidence` do orquestrador guarda o commit e os arquivos que afirma, e cada leitura a confere contra a ponta da branch do Goal: a que não vale mais sai marcada, e o briefing da conferência entrega os pareceres dela como histórico |
| A entrega é rastreável critério a critério | O `--rastro` e a rota `/api/rastro` ligam cada critério aos testes de aceite, aos commits das fatias, à verificação que o atestou e aos achados |
| Prompts sem divergência | Os prompts de papel moram no pacote (`orquestrador/prompts/`, cada um abaixo de 5 KB) e vão à sessão por `--append-system-prompt-file`; nada é instalado em `~/.claude` |
| Custo sob controle | Cada invocação vira uma linha de telemetria (`telemetria_de_sessoes`, no mesmo banco, fora do grafo): papel, fatia, sessão, modelo, custo, tokens, duração, erro e estado. A linha nasce `em_andamento` antes de a sessão abrir e fecha com o resultado; cada invocação tem stream próprio, e a refeita não apaga o da anterior; a que ficou em andamento porque o processo caiu é recuperada do stream na chamada seguinte. O total soma, por sessão, o último custo declarado, e o `--resume` que morre sem resultado não zera o que já se sabia. Há orçamento por Goal (`--orcamento-usd`, padrão 30), que também vai a cada sessão como `--max-budget-usd` |
| Saída legível | A CLI escreve em UTF-8 a saída que vai para um cano ou arquivo (no Windows o Python os abre em cp1252, e o acento chegava como caractere de substituição), e a saída da suíte é lida em UTF-8, ou na página de código da máquina quando não é |

Modelo por papel: `--modelo-planejador`, `--modelo-aceite`, `--modelo-executor`,
`--modelo-revisor`, `--modelo-verificador` (a caçada), `--modelo-marco`,
`--modelo-conferencia` e `--modelo-segunda_opiniao`, Opus
por padrão, menos o autor de aceite, a verificação do marco, a conferência e a
segunda opinião, Sonnet (`sugerido` no
executor segue o modelo que o plano sugeriu para a fatia). Modo de permissão das sessões:
`--permissao`, padrão `bypassPermissions`, o que a bancada usa. O estado de cada
Goal fica em `<pasta do banco>/orquestrar/<goal>/`: o clone da área, os streams
das sessões, os patches, o settings do hook e os hooks da trava do git, a
salvaguarda do repositório do humano e a trava do Goal. O clone sai quando o
Goal fecha, e a branch do Goal fica no repositório do humano. A salvaguarda sai
com ele, a menos que uma Note do Goal ainda a cite: a da perda, para recuperar
o trabalho, ou a do avanço que guarda o conteúdo de antes de um arquivo. Essa
fica, a mensagem do fechamento diz onde, e o humano a apaga quando quiser. A
área de uma versão anterior, que era um worktree, dá lugar ao clone na chamada
seguinte.

O teste de fumaça real da fase 2 (um repositório de brinquedo com `media` e
`mediana`, cinco critérios `teste` e um `checagem`, modo autônomo, Opus em todos
os papéis) fechou o Goal com quatro sessões, US$ 0,89 e 2,8 minutos: o plano
num marco só, o final; o autor de aceite escreveu 24 testes em `aceite/`, e o
orquestrador viu cada um vermelho antes da implementação; o executor fez a
fatia, a suíte do plano rodou sem os testes de aceite, e na verificação os 24
voltaram verdes, rodados pelo orquestrador. O verificador achou um problema que
não toca critério (inteiros enormes levantam `OverflowError`), que virou `Achado`
de acompanhamento e pendência, sem Note. Os seis nós `Criterio` terminaram
`atende`, e o lote que fechou o Goal veio depois da verificação final, feita no
commit do código que é a ponta da branch (o commit seguinte só registrou a
pendência no documento). Os 113 eventos do Goal são do papel `orquestrador`.

A fumaça da rodada 2 da fase 2 (uma calculadora de estatística em duas etapas,
`mediana` e `desvio` e depois a linha de comando e o README, onze critérios,
modo autônomo, os papéis no padrão) fechou o Goal com treze sessões, US$ 2,18
e 9,9 minutos, em dois marcos. O autor de aceite, no Sonnet, custou US$ 0,12 em
0,6 minuto, com dez testes, todos vermelhos por asserção antes da
implementação. O marco M1 saiu limpo; na final, o orquestrador rodou de novo
os testes de M1 e a suíte junto com o aceite, e o verificador achou dois
bloqueantes (o `desvio` de valores grandes com traceback na CLI e `nan` aceito
como número), que viraram uma fatia de correção só; a verificação seguinte
achou mais um (a `mediana` que transborda), corrigido no segundo ciclo, e a
quarta saiu limpa. Os três achados que o verificador não ligou a critério
passaram pela segunda opinião (três sessões sem ferramentas, US$ 0,05) e
ficaram acompanhamento. Nenhuma Note.

A fumaça da rodada 3 (a mesma calculadora, do estado inicial, com `aceite/` no
`.gitignore` do projeto, modo autônomo, `--ciclos-de-correcao 0` e US$ 3 de
orçamento) fechou o Goal pelo caminho do humano, com doze invocações, US$ 1,49
e 5,9 minutos. Os nove testes de aceite entraram no commit do aceite com
`git add -f`, apesar do `.gitignore`. Duas retomadas do autor de aceite vieram
de um defeito do orquestrador, que lia como exceção a linha FAILED que o pytest
corta na largura do terminal (`- Ass...`), corrigido em seguida. O executor, sem
`duvida` no schema, registrou oito decisões do agente (cinco nas fatias, três
na correção), que o `--status` e o documento mostram. Nenhuma das três verificações teve retomada: os comandos de
cada uma (de três a quatro chamadas Bash, com o código de saída) saíram do
stream, e eles sondaram 1e308, `nan`, `inf`, `1_000`, dígitos não ASCII e pasta
com espaço. A final achou dois bloqueantes (o traceback da CLI com valores
enormes e `nan` aceito como número); sem ciclo, o laço parou, e rodá-lo de novo
parado não fez commit. O humano descartou o do `nan` e deu um ciclo ao outro: a
correção rodou no Opus, e a verificação seguinte achou a causa nas funções
(`mediana` e `media` de 1e308 dão `inf`), com C1 e C2 `parcial`. Descartar esse
achado não fechou o Goal; o humano retirou C1 e C2, com o motivo, e o Goal
fechou na verificação final real, no commit do código que é a ponta, com o
documento listando os critérios retirados. Dos 282 eventos do Goal, os 14 do
humano são os pedidos e os descartes; o resto é do `orquestrador`. A fumaça
mostrou mais duas coisas, já corrigidas: a fatia de correção listava só o
primeiro arquivo que o local do achado cita, e o executor se ateve a ele; e a
parada da final com critério reprovado não avisava que o descarte não fecha.

A fumaça da fase 3 (12/11/2026: duas ferramentas de uma cantina, `troco.py` e
`cardapio.py`, em duas fatias e dois marcos, sete critérios, modo autônomo, os
papéis no padrão e US$ 4 de orçamento) fechou o Goal com nove invocações em
oito sessões, US$ 1,10 e 5,9 minutos. Enquanto o Goal rodava, um script fez o
papel do humano e commitou `NOTAS.md` na base, logo depois de a primeira fatia
entrar na branch. A foto do repositório leu o commit como avanço, gravou a
Note, e o laço seguiu. Na integração, a base não estava mais na história da
branch: o orquestrador refez os cinco commits do Goal sobre ela, e a
`Evidence` do rebase registra que só `NOTAS.md` mudou e que a verificação
final seguia valendo. A base chegou à ponta do Goal por fast-forward, sem
merge. A medida `historico` rodou a suíte nos seis commits que a base ganhou
(o do humano e os cinco do Goal) e contou seis verdes; os dois com o trailer
`Graphow-Aceite: vermelho` também, porque os testes de aceite moram em
`aceite/`, fora do comando da suíte do plano. As nove invocações levaram o
`--settings` do hook. Nenhuma sessão tentou escrever no git: a fumaça mostra
as leituras que passaram, em quatro sessões, e não uma recusa. O `--rastro`
listou, para cada critério, os testes, as fatias com o commit novo e a
verificação, marcada "vigente: commit fora da branch", porque o commit
verificado é o de antes do rebase. O `--status` marcou a verificação do
primeiro marco como desatualizada, com o `README.md` que a segunda fatia
mudou depois dela. Uma primeira tentativa tinha parado em segundos, sem
custo, porque o Claude Code não estava autenticado na linha de comando. A
parada não diz essa causa: o texto do erro da sessão não chega ao motivo, e
isso segue por corrigir.

---

## 📊 Avaliação: Tamanho da Vista contra o Despejo

A métrica que o projeto persegue é tokens por tarefa bem-sucedida, e ela ainda
não tem número: medir sucesso exige um agente real executando as tarefas. O que
`graphow avaliar` mede hoje é a parte determinística dela, o tamanho da vista
que o agente recebe contra o despejo dos nós da sessão, sobre um corpus de
**dez tarefas gravadas** (`src/graphow/avaliacao/`) em que "concluída" é um
rótulo escrito à mão. Ele acrescenta os
dois braços da memória: **retomar uma sessão encerrada** (a abertura da vista
pelo fechamento e pela condensação contra expandir cada `Decision` e `Evidence`
uma a uma) e **entre projetos** (um aprendizado do primeiro projeto chega à
tarefa do segundo, e a que custo, contra despejar o primeiro projeto ou buscar
às cegas).

O relatório publica tokens por tarefa nos dois braços, a redução média, as
intervenções humanas por tarefa e a calibração do contador em uso. Ele também
declara os próprios limites: sucesso de tarefa e taxa de patch rejeitado exigem
um agente real; o despejo vai sem as arestas, com menos informação relacional
que a vista; e o contador é uma heurística que, contra tokenizadores BPE de
referência, contou menos tokens do que eles.

### Escala: o grafo real ainda cabe?

`graphow avaliar` corre sobre um cenário gravado, hermético de propósito.
`graphow medir-escala` responde a outra pergunta — *o meu grafo, do tamanho que
está hoje, cabe na tela e no orçamento?* — e por isso corre contra o banco
aberto:

```bash
graphow medir-escala
```

Ela publica três eixos: o peso do payload do canvas sob cada recorte, o custo de
descobrir onde há trabalho aberto (varrer todos os contêineres contra descer
guiado pelo rollup) e o custo de uma busca com e sem limite.

---

## 🧪 Bancada: o portão medido de cada fase

`graphow avaliar` mede o tamanho da vista; não mede defeito entregue. A
bancada mede: as três demandas do laboratório de 10/10/2026 (uma CLI de
reservas, uma CLI de estoque e uma API em Node), rodadas do zero por uma
arquitetura, cada entrega auditada pelo mesmo prompt e as mesmas sondas, e
comparadas com a linha de base do graphow 0.4.4 e da arquitetura enxuta de
controle. As arquiteturas registradas são a `enxuta` e a `orquestrar`, o
`graphow orquestrar` em modo autônomo, medido pela telemetria dele. Custo, tokens e minutos saem do stream-json e das transcrições com
as definições do laboratório; critérios, sondas e defeitos bloqueantes saem da
linha `PLACAR:` do auditor.

```bash
graphow bancada rodar --arquitetura enxuta --projeto estoque-loja --saida ../bancada-saida
graphow bancada rodar --arquitetura orquestrar --projeto estoque-loja --saida ../bancada-saida
graphow bancada auditar --execucao ../bancada-saida/enxuta-estoque-loja-20261011-153000
graphow bancada historico --execucao ../bancada-saida/orquestrar-estoque-loja-20261011-153000
graphow bancada placar --saida ../bancada-saida
```

O `rodar` mede também o **histórico** da entrega (`bancada/historico.py`). Num
clone do repositório da execução, ele faz checkout de cada commit que a branch
ganhou depois da semente e roda o comando da suíte do plano do Goal, pelo
mesmo caminho do orquestrador e com os testes de aceite à vista, como um
`git bisect run` os veria. Cada commit conta como verde, como vermelho
esperado (o que leva o trailer `Graphow-Aceite: vermelho`) ou como vermelho
inesperado, e os três números formam a coluna Historico do placar. Cada suíte
tem o seu tempo-limite (`--tempo-limite-suite`, 10 minutos); a que estoura
conta como vermelha, e as outras seguem. Só a arquitetura com plano tem a
medida: a `enxuta` fica sem ela, com o motivo, a menos que
`historico --comando` dê o comando. O subcomando `historico` mede de novo uma
execução que já existe.

Os dados (sementes, specs, sondas, prompts e a linha de base com a fonte de
cada número) vivem em `bancada/`, e o `bancada/README.md` diz o que cada
número significa, quanto uma rodada custa e como ler o placar. As sessões
`claude -p` passam por `graphow.sessoes`, o caminho único que acha o
executável (`GRAPHOW_CLAUDE`, depois o PATH), limpa o ambiente da sessão mãe e
dá a cada execução um banco próprio: os hooks nunca escrevem no banco do
usuário.

---

## 🔭 Recorte: Rollup, Escopo Ativo e Caminho Crítico

Um grafo de duzentos nós não cabe na tela nem no orçamento. Três recortes
independentes e combináveis resolvem isso, **todos resolvidos no servidor** — um
agrupamento feito só no cliente ainda faria o payload inteiro atravessar a rede.

| Recorte | Canvas | Agente |
| :--- | :--- | :--- |
| **Rollup de subárvore** | `?colapsar=setor\|sessao` mostra só a camada de navegação, cada contêiner com o progresso agregado da sua subárvore | `ler_vista` num contêiner traz a seção *Panorama dos Filhos* |
| **Escopo ativo** | `?escopo=ativo&raio=1` mantém o que está perto de tarefa não concluída ou dúvida aberta | `escopo="ativo"` em `ler_vista` e `buscar` |
| **Caminho crítico** | `?vista=caminho_critico` mantém quem participa de dependência declarada | `proximas_tarefas` já traz `depende_de` e as impedidas com motivo |

O índice de rollup nasce a cada commit, dentro de
`ProjecaoSincronizada._registrar` — ponto único, porque o kernel adota, logo
após o commit, a projeção que ele mesmo dobrou antes de gravar. O commit só
mapeia filhos e órfãos, em tempo linear; o resumo de cada contêiner sai na
primeira consulta e fica guardado até o próximo commit. Resolver de saída a
subárvore de todo nó custava a soma dos tamanhos de subárvore: 10,9 s por
commit numa cadeia de `decompoe` com 5.000 Tasks, contra 3,5 ms agora. Não há
manutenção incremental: a agregação é uma dobra pura do estado, com a mesma
garantia de determinismo do resto da projeção.

A resposta do canvas carrega sempre um bloco `recorte` dizendo quantos nós
ficaram de fora, por qual filtro, e quais nós estão fora de qualquer hierarquia.
Uma tela que mostra 6 de 191 nós sem explicar por quê é indistinguível de uma
tela quebrada.

O escopo ativo tem padrões assimétricos de propósito: ligado no canvas, desligado
no MCP. O humano fecha uma gaveta porque sabe que pode reabri-la; o agente não
sabe que ela existe, e `Decision` e `Evidence` são exatamente a memória que
impede re-decidir.

---

## 📐 Regras de Qualidade e Engenharia de Código

O código do Graphow segue padrões rigorosos de engenharia de software validados de forma automatizada via AST em `tests/qualidade/`:

- **Limite de Linhas por Arquivo:** Máximo de 400 linhas por arquivo.
- **Limite de Linhas por Função:** Máximo de 30 linhas por método/função.
- **Aninhamento:** Máximo de 2 níveis de indentação interna (uso extensivo de *guard clauses*).
- **Parâmetros Posicionais:** Máximo de 3 parâmetros posicionais por assinatura (agrupamento via DTOs/dataclasses imutáveis).
- **Tipagem Estática:** 100% de anotações estáticas explícitas (sem `Any` desnecessário).
- **Imutabilidade como Padrão:** `@dataclass(frozen=True)` em todas as entidades e DTOs.
- **CQRS:** Zero efeitos colaterais em consultas (`GrafoView`).

---

## 🧪 Execução dos Testes

```bash
# Executar a suíte completa de testes
pytest tests/ -v

# Executar a verificação estrita de regras de qualidade de código
pytest tests/qualidade/test_estrutura_codigo.py tests/qualidade/test_aninhamento_e_excecoes.py -v

# Executar as invariantes do substrato sobre sequências arbitrárias de patches
pytest tests/qualidade/test_invariantes_do_substrato.py -v

# Executar a invariante da escalação: nenhum agente encerra a própria dúvida
pytest tests/qualidade/test_invariantes_de_escalacao.py -v

# Conferir catálogo gerado e exemplos de linha de comando dos guias
graphow docs-gerar --conferir

# Executar simulação ponta a ponta
pytest tests/test_end_to_end_simulation.py -v
```

---

## 📄 Licença

Distribuído sob a licença MIT. Consulte `LICENSE` para mais detalhes.
