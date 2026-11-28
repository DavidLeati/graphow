---
name: graphow-mcp
description: A memória em camadas do Graphow pelas 12 ferramentas do servidor MCP `graphow`: ler a vista e os Aprendizados Aplicáveis antes de decidir, registrar Evidence e Decision durante o trabalho, destilar Aprendizado antes de terminar, condensar a sessão, consolidar um alcance cheio e promover. Use no começo e no fim de toda sessão que trabalha com o grafo, ao registrar o que viu ou decidiu, e quando o SessionStart apontar sessão por condensar ou alcance por consolidar. Instale ou atualize com `graphow setup`.
---

# Graphow: a memória pelas ferramentas

O servidor `graphow` expõe 12 ferramentas, todas com schema completo: o campo a mais ou a menos volta recusado, com o nome dele. Você não edita o banco: cada ferramenta grava um lote que o kernel aceita ou recusa inteiro, e a recusa diz o que falta. Os campos de cada uma e os tipos que a escrita aceita estão em `references/ferramentas.md`.

A memória tem camadas. A Sessao guarda o que esta sessão grava; o Projeto, o que vale para o repositório inteiro; o global, o que vale em todo lugar, e só se escreve na tela. A Sessao nasce na primeira escrita: o id dela vem na vista que o SessionStart imprimiu, e as ferramentas de memória o pedem com o `repositorio`.

## 1. Ler antes de decidir

`ler_vista` no Projeto, no Goal ou na Sessao, com `orcamento_tokens` proporcional: 1500 para entrar, 500 para acompanhar, 200 para conferir. Numa Sessao ela traz os 'Aprendizados Aplicaveis': leia-os antes de decidir de novo o que já foi decidido. Quando a resposta trouxer `vizinhos_expansiveis`, use `expandir_no`, ou `buscar`, em vez de subir o orçamento.

## 2. Registrar no ato

- `registrar_evidencia` para o fato observado. O ponteiro vem inteiro: `arquivo`, `linhas`, `trecho` e `commit` (ou `sha256`), ou `fonte` e `trecho` (com `local`, se quiser). Meio ponteiro é recusado.
- `registrar_decisao` para a escolha com motivo. `tipo` restricao marca regra mandatória; `substitui` aponta a decisão que esta troca.

## 3. Destilar antes de terminar

`registrar_aprendizado` para cada lição que vale além da sessão: `afirmacao` numa linha, `como_aplicar` e as `origens` (ids de Evidence, Decision, Artifact ou Task) ou `evidencias` novas. Sem origem é recusado. Até ser promovido, o aprendizado vale só onde nasceu. Não registre o que o código ou o git já dizem.

## 4. Condensar

Antes de terminar uma sessão com trabalho gravado, e quando o SessionStart apontar uma sessão por condensar: `condensar_sessao` com `id_sessao`, o `corpo` (o que decidiu, o que ficou aberto e onde parou) e as `origens`, ids que a própria sessão produziu. O corpo fica na Sessao; uma condensação nova substitui a que a vista mostra, e a anterior fica no log.

## 5. Consolidar

Quando um alcance passar de 12 aprendizados vigentes, o SessionStart diz. Chame `registrar_aprendizado` por tema, com `substitui` (os ids absorvidos) e as origens deles. O absorvido sai da vista quando o novo for promovido.

## 6. Promover

`promover_aprendizado` leva `id_aprendizado`, `id_sessao` e `alvo`. No Projeto autônomo, outra sessão promove ao Projeto: quem registrou não promove o próprio. No supervisionado a ferramenta recusa, e o dono promove na tela de Memória. O alvo `global` é sempre da tela.

O laço do `graphow orquestrar` também deixa aprendizados no Goal que conduz, e no autônomo os promove ao Projeto ao fechar. Não registre de novo o que a vista do Goal já mostra; `graphow aprendizados-por-promover` lista o que ainda espera promoção.

## Dúvidas e limites

- `questoes` lista as dúvidas de um Goal ou de um repositório; `responder_questao` é da pessoa. O gerente do Goal usa a skill graphow-gerente.
- Não abra o `graphow.db` por SQL nem por arquivo, e não passe papel: ele vem da sessão.
