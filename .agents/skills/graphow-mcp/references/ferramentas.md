# As doze ferramentas e os tipos da escrita

O servidor fala só com o papel `humano`, o da sessão que você conduz. Todo objeto de argumento é fechado: o campo a mais volta recusado com o nome dele e a lista dos aceitos. Papel e ramo não são argumentos.

## Ler

| Ferramenta | Para quê | Campos (negrito é obrigatório) |
|---|---|---|
| `ler_vista` | O contexto de um Projeto, Goal, Task ou Sessao sob orçamento; na Sessao, os Aprendizados Aplicaveis | **`id_alvo`**, `orcamento_tokens`, `escopo`, `raio_do_escopo` |
| `expandir_no` | A ficha completa de um nó e as arestas dele | **`id_no`** |
| `buscar` | Busca textual ranqueada; devolve `total` e `truncado` | **`termo`**, `tipos_no`, `limite`, `escopo`, `raio_do_escopo` |
| `questoes` | As dúvidas de um Goal ou de um repositório; com `aguardar_segundos` espera uma aberta | `id_goal` ou `repositorio`, `status`, `aguardar_segundos` |

## Gerente e humano

| Ferramenta | Para quê | Campos |
|---|---|---|
| `definir_goal` | Cria ou atualiza um Goal sob o Projeto do repositório | `repositorio`, `id_goal`, `titulo`, `descricao`, `criterios`, `decisoes`, `fora_do_escopo`, `em_aberto` |
| `registrar_decisao` | Uma Decision num Goal ou na sessão | **`texto`**, **`motivo`**, `id_goal` ou `id_sessao` (com `repositorio` se nova), `tipo`, `substitui` |
| `responder_questao` | Responde uma dúvida e destrava a Task | **`id_questao`**, **`resposta`** |
| `aprovar_plano` | Aprova o plano e os testes de aceite no commit deles: o portão do `graphow orquestrar` | **`id_goal`** |

Criar um Goal exige `repositorio`, `titulo` e ao menos um critério (`codigo`, `texto`, `verificacao` teste ou checagem). Atualizar exige `id_goal`.

## Memória

| Ferramenta | Para quê | Campos |
|---|---|---|
| `registrar_evidencia` | Fato observado, com o ponteiro inteiro | **`id_sessao`**, **`repositorio`**, **`afirmacao`**, e `arquivo`+`linhas`+`trecho`+`commit` ou `sha256`, ou `fonte`+`trecho`(+`local`) |
| `registrar_aprendizado` | A lição que sobrevive à sessão; consolida com `substitui` | **`id_sessao`**, **`repositorio`**, **`afirmacao`**, **`como_aplicar`**, `origens`, `evidencias`, `substitui` |
| `condensar_sessao` | A sessão em prosa, para quem a retomar | **`id_sessao`**, **`corpo`**, **`origens`** |
| `promover_aprendizado` | Dá ao Aprendizado alcance sobre o Projeto | **`id_aprendizado`**, **`id_sessao`**, **`alvo`** |

## Os onze tipos que a escrita cria

O livro-razão do Goal: `Projeto` (a raiz, um por repositório), `Goal`, `Criterio` (`escopa` o Goal), `Decision`, `Task` (a fatia), `Artifact` (o commit entregue), `Evidence` (fato observado), `Achado` (problema que a verificação achou) e `Question` (dúvida que trava uma Task). A memória: `Sessao`, que pende do Projeto por `contem`, e `Aprendizado`, que nasce da Sessao por `produz` e aponta por `deriva_de` para a origem.

O que a sessão grava (`Aprendizado`, `Evidence`, `Decision`) pende da Sessao por `produz`. O que o Goal reúne pende do Goal por `contem`. Quem escreve o quê no laço é do orquestrador, não das ferramentas.

## Legados

Cinco tipos saíram de uso: eles seguem lidos, e o portão recusa criá-los. Para o que faziam, use o que a recusa indica: o Projeto no lugar do Setor, Evidence, Decision e `condensar_sessao` no lugar da Note, Criterio ou Decision no lugar da Constraint, a telemetria no lugar do Run. O nome do quinto, Governanca, só aparece em bancos antigos.
