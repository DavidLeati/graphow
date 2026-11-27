# Especificação Formal da Ontologia — Graphow

Especificação semântica do grafo agêntico bilateral. A versão em vigor é a `2.0.0` (`VERSAO_ONTOLOGIA`, em `core/ontologia.py`): a escrita aceita o **livro-razão** do Goal e a **memória** do Projeto, e cinco tipos que saíram de uso seguem lidos, editados e removidos, mas não são mais criados (seção 7).

Os nomes guardados não mudam, e o vocabulário de produto tem outros nomes: a **Fatia** é uma `Task`, o **Commit** é um `Artifact`, a **Verificação** é uma `Evidence` e a **Dúvida** é uma `Question`.

---

## 1. Princípios

1. **Duas formas de contenção, e só.** O `Projeto` é a raiz e contém o `Goal` e a `Sessao` por `contem`. O livro-razão pende do `Goal` por `contem` (a `Task` também por `decompoe`). A `Sessao` guarda a memória, e o que ela grava pende dela por `produz`. Não há Setor entre o Projeto e os dois, e não há `Sessao` do orquestrador: o Goal contém o que o laço grava.
2. **Nenhum nó nasce solto.** Exceto o `Projeto`, todo nó criado termina o lote com uma aresta de contenção chegando nele (`contem`, `produz` ou `decompoe`). O `InvariantGate` lê o estado depois do lote e recusa com `no_fora_da_hierarquia`, para todo papel, e a mensagem diz a aresta que falta.
3. **Memória diz de onde veio.** O `Aprendizado` nasce apontando por `deriva_de` para a origem, no mesmo lote. Sem isso o `InvariantGate` recusa com `aprendizado_sem_origem`. Só o humano promove o alcance dele.
4. **Fato diz onde foi visto.** A `Evidence` que cita `linhas`, `local` ou `trecho` cita o ponteiro inteiro, em uma de duas formas: a de arquivo (`arquivo`, `linhas` como `120` ou `120-135`, e o `trecho` literal) ou a de fonte (`fonte`, `local` opcional e o `trecho`). Recusa com `evidencia_sem_localizacao`. A `Evidence` sobre código (toda a do `orquestrador`, e a lida num arquivo) nasce ancorada no `commit`, ou no `sha256` do conteúdo fora de repositório git; sem âncora, `evidencia_sem_ancora`. Na leitura, a conferência diz se ela está `vigente`, `desatualizada` ou `sem_ancora`.
5. **Entrega diz o que entregou.** O `Artifact` novo nasce ancorado no `commit` (40 caracteres hexadecimais, ou 64 no repositório `sha256`) com os `arquivos` que o git diz que ele mudou, ou, fora de repositório git, no `sha256` do documento e no `caminho` dele. Sem âncora, `artifact_sem_ancora`. A exceção é o `Artifact` que deriva só de `Task` de ação externa (`entrega: acao_externa`), cuja prova é uma `Evidence` com `fonte` e `resultado`.
6. **Temporalidade.** O grafo tem o eixo do log (tempo de transação), e não é bitemporal. `criado_em` e `atualizado_em` vêm do evento, nunca do relógio de quem projeta, e a ordem total é o `seq`. O estado em qualquer ponto sai do replay até um `seq`. Vigência se diz de dois jeitos: `valido_ate` no `Aprendizado`, que a vista lê, e a aresta `substitui`, que marca o substituído sem apagá-lo.
7. **Imutabilidade.** Nenhum nó nem aresta é destruído fisicamente: o que muda vira evento, e o que é obsoleto se liga por `substitui` ou `contradiz`. O replay **não passa pelos portões**, converte o texto gravado nos enums e abre qualquer banco antigo; por isso nenhum enum perde membro.
8. **Versão do vocabulário.** Cada evento declara a `versao_ontologia` sob a qual foi escrito (`0` para os de antes de a versão existir). A assinatura (`calcular_assinatura_da_ontologia`) é o hash de tipos de nó, arestas, papéis, origens e status, e `ASSINATURA_DECLARADA` é fixada à mão: alterar o vocabulário sem tocar nela derruba um teste. A `2.0.0` não tirou termo de enum, e por isso a assinatura é a mesma da `1.7.0`.

---

## 2. Tipos de nós da escrita

`TIPOS_DA_ESCRITA` (`core/ontologia.py`) diz o que o `SchemaGate` aceita criar.

### 2.1 O livro-razão do Goal

| Tipo | O que é | Quem grava |
|---|---|---|
| `Projeto` | Raiz de uma iniciativa, em geral um repositório. Propriedades: `repositorio` (a raiz dele), `modo` (`supervisionado` ou `autonomo`: se o laço espera o humano nos portões) e `nivel_autonomia` (legado, `estrito` ou `ilimitado`). | `humano`; o orquestrador só grava `repositorio` no Projeto que o hook criou e ainda não o diz |
| `Goal` | A intenção, com a spec, o `status` (`pendente`, `em_andamento`, `concluido`, `cancelado`), `descricao`, `fora_do_escopo` e `em_aberto`. O orquestrador que o conduz grava nele `orquestracao` (modo, repositório, branch, base, slug e orçamento), `plano`, `aceite`, `ponta_do_ramo`, `ciclos_de_correcao`, `pendencias` e `integrado_em`. | `humano` (o gerente); `orquestrador` |
| `Criterio` | Critério de aceite do Goal, com `escopa` para ele: `codigo` (`C1`...), `texto` completo, `verificacao` (`teste` ou `checagem`) e `estado` (`pendente`, `atende`, `parcial`, `nao_atende`). As verificações lhe dão o `estado`, e o aceite lhe dá `testes_de_aceite`, `checagem`, `ja_atendido` e `commit_do_aceite`. `retirado` diz a `Decision` do humano que o tirou da conta. | `humano` (o gerente); `orquestrador`, só as derivadas |
| `Decision` | Escolha com motivo (`texto`, `motivo`). Com `tipo: decisao` orienta o Goal; com `tipo: restricao` é a restrição mandatória e não orienta. `acao_do_humano` marca o pedido ao laço (seção 5), e `decidida_pelo_agente` a escolha que o executor fez pela spec no modo autônomo. | `humano`; `orquestrador` (a do agente) |
| `Task` | A fatia de trabalho, com `status` (`pendente`, `em_andamento`, `pronto_para_revisao`, `concluido`, `bloqueado`). As do laço levam `fatia`, `ordem`, `objetivo`, `criterios`, `arquivos_alvo`, `modelo`, `marco`, `risco`, `tentativas`, `falhas`, `ultimo_erro`, `pendencia`, `commit` e, na correção, `corrige_verificacao` e `achado`. | `humano`; `orquestrador` |
| `Artifact` | O entregável ancorado (princípio 5): o commit de uma fatia, o dos testes de aceite, o do rebase. | `orquestrador`; `humano` |
| `Evidence` | Fato observado: a verificação do Goal (`acao: verificacao_do_goal`, com `numero`, `tipo_da_verificacao`, `final`, `veredito` `aprovado` ou `rejeitado`, `commit`, `commit_do_codigo`, `pareceres` e os ids dos `Achado`), a revisão de risco da fatia (`acao: revisao_de_risco`) e a leitura localizada. Deriva por `deriva_de` do que avalia. | `orquestrador` (a verificação); `humano` |
| `Achado` | Problema que uma verificação achou: `titulo`, `descricao`, `prova`, `local`, a `severidade` que o verificador sugeriu (informativa) e a `gravidade` que o **código** decide: `bloqueante` quando fere (`fere`) critério ou decisão com entrada de uso previsto, `acompanhamento` quando não fere nada ou a entrada é extrema. `estado`: `aberto`, `corrigido`, `resolvido` ou `descartado`. | `orquestrador` |
| `Question` | Dúvida que trava o avanço (`bloqueia` a `Task`): `status` `aberta`, `respondida` ou `descartada` e, respondida, `respondida_por`. Nasce aberta. | `orquestrador` abre; `humano` responde |

### 2.2 A memória

| Tipo | O que é | Alcance e origem |
|---|---|---|
| `Sessao` | A sessão do humano que gravou memória, com `status` (`ativa`, `concluida`), `resumo` e, condensada, `condensacao`, `condensacao_origens`, `condensada_por` e `condensada_por_papel`. Nasce na primeira escrita de memória, pelo humano, pendurada no `Projeto` do repositório por `contem`. O hook não cria nó: só grava o `status` e o `resumo` de uma `Sessao` que já existe. | Pende do `Projeto`. Produz só `Aprendizado`, `Evidence` e `Decision` |
| `Aprendizado` | O que sobrevive à sessão. O rótulo é a afirmação em uma linha, `como_aplicar` diz o que fazer, `valido_ate` é lido pela vista, e promovido guarda `promovido_por`, `promovido_por_papel` e `promovido_na_sessao`. | Nasce produzido pela `Sessao` (`produz`), com `deriva_de` para a origem (`Evidence`, `Decision`, `Artifact` ou `Task`). Vale para o `Projeto` por `vale_para` quando o humano o promove, e para todos com `alcance: global`, que só o humano escreve |

A `Evidence` e a `Decision` da sessão pendem dela por `produz`. As do Goal pendem do Goal por `contem`.

---

## 3. Tipos de arestas e pares

Todo tipo de aresta segue no enum (o replay o lê). A tabela de pares (`SchemaGate.PARES_ARESTAS_PERMITIDOS`) diz o que a escrita cria, e a recusa fora dela tem o modo `par_de_aresta_invalido`.

| Aresta | Pares que a escrita cria | Semântica |
|---|---|---|
| `contem` | `Projeto` → `Goal`, `Projeto` → `Sessao`; `Goal` → `Criterio`, `Decision`, `Task`, `Artifact`, `Evidence`, `Achado`, `Question` | Contenção |
| `produz` | `Sessao` → `Aprendizado`, `Evidence`, `Decision` | Onde a memória foi gerada |
| `decompoe` | `Goal` → `Task`, `Task` → `Task` | Decomposição em fatias |
| `depende_de` | `Task` → `Task` | Pré-requisito, acíclico (`ciclo_dependencia`) |
| `bloqueia` | `Question` → `Task` | Trava a `Task` até a resposta |
| `justifica` | `Evidence` → `Decision` | Base empírica de uma decisão |
| `orienta` | `Decision` → `Task`, `Decision` → `Goal` | A decisão que vale para o trabalho |
| `contradiz` | `Evidence` → `Decision`, `Evidence`, `Aprendizado` | Divergência; num `Aprendizado`, sinaliza revisão |
| `substitui` | `Decision` → `Decision`, `Task` → `Task`, `Aprendizado` → `Aprendizado` | Substituição; o substituído segue visível, marcado |
| `escopa` | `Criterio` → `Goal` | O critério de aceite do Goal |
| `fere` | `Achado` → `Criterio`, `Achado` → `Decision` | O que o achado toca: é por ela que a gravidade é decidida |
| `deriva_de` | `Artifact` → `Task`, `Artifact`, `Criterio`; `Evidence` → `Artifact`, `Task`, `Goal`; `Achado` → `Evidence`; `Task` → `Achado`; `Aprendizado` → `Evidence`, `Decision`, `Artifact`, `Task` | Proveniência |
| `vale_para` | `Aprendizado` → `Projeto` | Alcance de um aprendizado promovido |

Sem par na escrita, e recusadas: `ocorreu_em`, `contem` de ou para `Setor`, `vale_para` para `Setor`, `produz` para o que a `Sessao` não grava (`Goal`, `Task`, `Question`, `Artifact`, `Criterio`, `Achado`) e as quatro arestas do escopo (`motivada_por`, `acompanha`, `integra`, `desfaz`). Remover uma aresta antiga segue aceito ao humano.

---

## 4. Papéis

Escrevem no grafo três papéis (`kernel/role_gate.py`). Planejador, executor, revisor e árbitro saíram na fase 1: o `RoleGate` recusa o lote deles com a mensagem que diz isso, e o que o banco guarda deles é lido no replay.

| Papel | Escreve | Não escreve |
|---|---|---|
| `humano` | Tudo o que a ontologia aceita: o servidor MCP e a web abrem com ele | Os tipos legados (todo papel é recusado) |
| `orquestrador` | O livro-razão do Goal que o lote conduz (`goal_conduzido`): o Goal, o que ele contém e o Projeto acima dele. Cria `Projeto`, `Goal`, `Task`, `Decision`, `Question` aberta, `Artifact`, `Evidence`, `Criterio` e `Achado`. Edita só o que criou e o Goal que conduz, e do `Criterio` do humano só as derivadas | `Aprendizado` e o alcance dele, `aprovacao_do_plano` do `Goal`, o `modo` e o `nivel_autonomia` do `Projeto`, encerrar `Question`, remover nó ou aresta, editar aresta, `vale_para`, e escrever ou ligar fora do Goal que conduz. Nada produz no Goal |
| `sistema` | O hook: só o `status` e o `resumo` de uma `Sessao` que já existe | Criar nó ou aresta |

O contrato do orquestrador está em `kernel/papel_do_orquestrador.py` e `kernel/alcance_do_goal.py`. Nenhum servidor MCP abre sessão com ele: é o laço em código do `graphow orquestrar`. O Goal que as fases 1 a 3 conduziram, com a `Sessao` `orq-sessao-<goal>`, fica só para leitura.

---

## 5. Portões humanos

Estas escritas são só do humano, no portão e não no nome da ferramenta:

1. **O modo e a autonomia do Projeto:** `modo` (validado: `supervisionado` ou `autonomo`) e `nivel_autonomia`.
2. **A promoção da memória:** `alcance` num `Aprendizado` e `vale_para` para o `Projeto`. Pela ferramenta `promover_aprendizado`, no Projeto autônomo outra sessão promove o que a primeira registrou; no supervisionado e para o global, o dono promove na tela de Memória.
3. **A aprovação do plano:** `aprovacao_do_plano` no `Goal`.
4. **Responder a `Question`:** o status que não é `aberta`.
5. **O que o aceite não deixa o orquestrador reescrever:** o `codigo`, o `texto` e a `verificacao` do `Criterio`, e o descarte de um `Achado` (`descartado`, com `motivo_do_descarte`).
6. **Os pedidos ao laço:** uma `Decision` do humano com `acao_do_humano` (`descartar_achado`, `mais_ciclos`, `cancelar`, `recusar_plano`, `refazer_aceite`, `retirar_criterio`), com `goal`, `alvo` e `motivo`. Ninguém a edita nem a remove. O `Goal` guarda os pedidos que o laço atendeu em `pedidos_atendidos`.
7. **Cancelar o Goal do aceite:** `cancelado`, com `motivo_do_cancelamento`. Concluir é do orquestrador.
8. **Remover nó ou aresta,** inclusive o Projeto antigo em cascata, e mover o nó legado no canvas.

### 5.1 O aceite no centro

- **Fechamento** (`kernel/fechamento_do_goal.py`): o `Goal` conduzido, ou com `Criterio` ligado, só vai a `concluido` quando a última verificação dele é a `final`, limpa, feita no `commit_do_codigo` que o Goal grava como `ponta_do_ramo`, com parecer `atende` para cada critério que conta e nenhum `Achado` bloqueante fora de `resolvido` ou `descartado`. Vale para todo papel e recusa com `fechamento_sem_verificacao_limpa`. Só conta a verificação, o `Achado` e a revisão de risco que nasceram de um lote do `orquestrador`. Descartar o `Achado` não aprova o critério: o critério `nao_atende` ou `parcial` só sai da conta quando o humano o retira (`retirado`).
- **O livro do aceite não se reescreve** (`kernel/livro_do_aceite.py`, para todo papel): a verificação só o orquestrador a cria, e depois ninguém a edita nem remove; o `Achado` só o orquestrador o cria, derivando da verificação que o achou, e o `estado` só muda pelas transições do livro (`aberto` → `corrigido` → `resolvido`, e `descartado` pelo humano); o `Criterio` não se remove. Recusa com `alteracao_do_livro_do_aceite`.
- **Fechar a `Task`:** com `Question` aberta que a bloqueia, recusa com `fechamento_com_bloqueio_pendente`.

---

## 6. Os portões

Todo lote passa pelos quatro, em ordem, e o recibo traz o `modo_de_falha`:

1. **`SchemaGate`:** `id` e `tipo`, a identidade (`elemento_ja_existente`, `caminho_invalido`), o tipo de nó (`tipo_desconhecido`, e o legado, `tipo_legado`), o `modo` do Projeto e o par de cada aresta (`par_de_aresta_invalido`).
2. **`RoleGate`:** quem escreve e o contrato do papel (`violacao_permissao_papel`).
3. **`InvariantGate`:** hierarquia, origem do `Aprendizado`, localização e âncora da `Evidence`, âncora do `Artifact`, `Question` que bloqueia, livro do aceite, fechamento do Goal e aciclicidade.
4. **`WriteKernel`:** grava os eventos de uma vez, na versão `VERSAO_ONTOLOGIA`, ou nenhum.

---

## 7. Legado

`Constraint`, `Note`, `Setor`, `Run` e `Governanca` (`TIPOS_LEGADOS`) saíram de uso. Seguem em `TipoNo` porque o replay converte o texto gravado no enum e o banco do dono os guarda, mas:

- **Criar** é recusado a todo papel pelo `SchemaGate`, com o modo `tipo_legado` e a mensagem que nomeia o tipo e diz o que usar.
- **Ler, editar uma propriedade e remover** seguem aceitos: o humano move o nó no canvas e apaga o Projeto antigo em cascata.
- **Os pares de aresta** que passavam por eles (seção 3) não são criados, e as arestas gravadas seguem lidas.

| Tipo legado | Use no lugar |
|---|---|
| `Setor` | O `Projeto` do repositório; a `Sessao` pende dele por `contem`. O `vale_para` gravado para um Setor segue lido e vale para o Projeto que o contém |
| `Note` | `Evidence` para o fato, `Decision` para a escolha e `condensar_sessao` para o resumo da sessão (guardado nas propriedades da `Sessao`). A `Note` de condensação antiga segue lida |
| `Constraint` | Um `Criterio` sob o Goal para o que o aceite confere, ou uma `Decision` com `tipo: restricao` para a regra de negócio. A `Constraint` com `tipo: criterio_aceite` dos Goals antigos segue legível |
| `Run` | A telemetria da sessão, que não é nó do grafo |
| `Governanca` | A propriedade `modo` do Projeto. O nó `governanca-global` e a propriedade `governanca` dos Projetos seguem lidos, e a conversão do preset em modo vive em `core/modo_do_projeto.py` |

O que também segue lido da forma antiga: a `produz` de `Sessao` para `Goal`, `Task`, `Question`, `Artifact`, `Run` e `Note`, a `contem` de Setor para `Sessao`, a `Sessao` `orq-sessao-<goal>` do orquestrador das fases 1 a 3 e as arestas do escopo governado (`motivada_por`, `acompanha`, `integra`, `desfaz`).

`GET /api/ontologia` publica `tipos_no` (os onze da escrita, o que a tela oferece para criar) e `tipos_legados` (os cinco, à parte).
