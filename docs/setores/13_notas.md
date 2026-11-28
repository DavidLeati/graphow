# Setor 13 — Acervo de Notas como Projeção

> Documento gerado a partir do código por `graphow docs-gerar`.
> Não edite à mão: a próxima geração sobrescreve. Para mudar o texto de missão
> da ala, edite `DEFINICOES_DE_SETOR` em `src/graphow/documentacao/setores.py`.

**Pacote:** `graphow.notas`

Renderiza um diretório de notas em Markdown a partir dos aprendizados promovidos, uma nota por aprendizado, com a origem derivada das arestas. O grafo é a fonte; o acervo é leitura, regenerável do zero, e a conferência acusa qualquer deriva. Também gera, por Projeto, o arquivo único de conhecimento com os aprendizados vigentes, limitado a 8 KB.

## Inventário

7 módulos · 585 linhas · 9 classes

| Módulo | Linhas | Papel |
| :--- | ---: | :--- |
| [`notas/__init__.py`](#notasinit) | 57 | Acervo de notas como projeção do grafo: uma nota em Markdown por aprendizado promovido. |
| [`notas/arquivo_de_conhecimento.py`](#notasarquivodeconhecimento) | 47 | O arquivo de conhecimento em disco: onde mora, como se lê, se grava e se confere. |
| [`notas/conhecimento.py`](#notasconhecimento) | 123 | O arquivo de conhecimento de um Projeto: os vigentes promovidos a ele, num arquivo só e com limite. |
| [`notas/extracao.py`](#notasextracao) | 56 | Extração das notas a partir da projeção: só o que o grafo diz, na ordem do log. |
| [`notas/modelo.py`](#notasmodelo) | 52 | Modelos imutáveis do acervo de notas: uma nota por aprendizado promovido. |
| [`notas/publicacao.py`](#notaspublicacao) | 149 | Publicação do acervo, com escrita atrás de interface injetável e conferência de deriva. |
| [`notas/renderizador.py`](#notasrenderizador) | 101 | Renderização das notas em Markdown, no formato "afirmação, como se sabe, como aplicar". |

## `notas/__init__.py`

Acervo de notas como projeção do grafo: uma nota em Markdown por aprendizado promovido.

### `MontadorAcervoDeNotas`

*serviço* — Compõe extração, renderização e publicação para um diretório em disco.

- `montar_documentos() -> tuple[DocumentoDeNota, ...]` — Consulta pura: o que o grafo produziria agora, sem gravar.
- `publicar() -> ResultadoDoAcervo` — Comando: grava o acervo inteiro e remove o que sobrou.
- `conferir() -> tuple[str, ...]` — Consulta pura: os arquivos que divergem do que o grafo produziria.

## `notas/arquivo_de_conhecimento.py`

O arquivo de conhecimento em disco: onde mora, como se lê, se grava e se confere.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `LINHAS_DE_DIFERENCA` | `int` | `40` |

### Funções do módulo

- `caminho_do_arquivo(raiz: Path) -> Path` — Onde o arquivo mora sob a raiz do repositório.
- `ler_arquivo(raiz: Path) -> str | None` — O que está gravado, com a quebra de linha do Git desfeita; `None` se o arquivo não existe.
- `gravar_arquivo(raiz: Path, texto: str) -> Path` — Grava o texto em UTF-8 com quebra de linha `\n`, criando a pasta, e devolve o caminho.
- `diferenca_do_arquivo(gravado: str | None, gerado: str) -> tuple[str, ...]` — As linhas que diferem, no molde do diff; vazio quando o arquivo está em dia.

## `notas/conhecimento.py`

O arquivo de conhecimento de um Projeto: os vigentes promovidos a ele, num arquivo só e com limite.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `LIMITE_DO_ARQUIVO_EM_BYTES` | `int` | `8192` |
| `CAMINHO_DO_ARQUIVO` | `str` | `'docs/conhecimento.md'` |
| `AVISO_DE_GERACAO` | `str` | `'> Gerado pelo graphow; não edite: regenere com `graphow conhecimento-g…` |
| `TITULO_DAS_AFIRMACOES` | `str` | `'## Demais aprendizados (só a afirmação)'` |
| `SEM_APRENDIZADO` | `str` | `'Nenhum aprendizado promovido a este Projeto.'` |
| `SEM_ORIGEM` | `str` | `'(sem origem)'` |
| `TAMANHO_DA_DATA` | `int` | `10` |

### Funções do módulo

- `texto_do_conhecimento(view: GrafoView, id_projeto: str) -> str` — O arquivo do Projeto, com o que o fechamento vai promover (`a_mais`) contado como se já valesse.
- `conhecimento_passa_do_limite(view: GrafoView, id_projeto: str) -> bool` — Diz se o conteúdo inteiro, com todas as entradas por extenso, passa do limite: a consolidação usa.
- `vigentes_do_projeto(view: GrafoView, id_projeto: str) -> tuple[NoGrafo, ...]` — Os vigentes promovidos ao Projeto e os `a_mais`, do mais novo para o mais antigo.

## `notas/extracao.py`

Extração das notas a partir da projeção: só o que o grafo diz, na ordem do log.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `SEM_LIMITE_DE_VALIDADE` | `str` | `''` |
| `TIPO_DE_NO_REMOVIDO` | `str` | `'removido'` |

### Funções do módulo

- `extrair_notas(view: GrafoView) -> tuple[NotaDeAprendizado, ...]` — Uma nota por aprendizado promovido, na ordem em que nasceram no log.
- `montar_nota(no: NoGrafo, view: GrafoView) -> NotaDeAprendizado` — Lê do nó e das arestas tudo que a nota vai dizer.

## `notas/modelo.py`

Modelos imutáveis do acervo de notas: uma nota por aprendizado promovido.

### `NotaDeAprendizado`

*DTO imutável* — O que uma nota do acervo diz sobre um aprendizado, tirado do grafo.

**Campos:** `id: str`, `afirmacao: str`, `como_aplicar: str`, `autor: str`, `papel: str`, `seq_criacao: int`, `alcances: tuple[str, ...]`, `projetos: tuple[str, ...]`, `origens: tuple[OrigemDaNota, ...]`, `substituto: str | None`, `contradicoes: tuple[OrigemDaNota, ...]`, `valido_ate: str`

- `nome_arquivo() -> str` `[property]` — Nome do arquivo da nota dentro do acervo.
- `esta_vigente() -> bool` `[property]` — Uma nota sem substituto segue valendo; a substituída fica, marcada.

### `OrigemDaNota`

*DTO imutável* — Um nó de onde o aprendizado saiu, ou que o contradiz, na forma que a nota cita.

**Campos:** `id: str`, `tipo: str`, `rotulo: str`, `seq: int`

- `descrever() -> str` — Citação em uma linha: tipo, rótulo, identificador e posição no log.

## `notas/publicacao.py`

Publicação do acervo, com escrita atrás de interface injetável e conferência de deriva.

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `EXTENSAO_DAS_NOTAS` | `str` | `'*.md'` |

### `DocumentoDeNota`

*DTO imutável* — Par imutável de caminho relativo e conteúdo pronto para gravação.

**Campos:** `caminho_relativo: str`, `conteudo: str`

### `EscritorDeAcervo` (ABC)

*contrato* — Contrato de leitura e gravação do diretório do acervo.

- `escrever(documento: DocumentoDeNota) -> None` `[abstract]` — Grava um documento, criando o diretório se preciso.
- `ler(caminho_relativo: str) -> str | None` `[abstract]` — Conteúdo atual do documento, ou None quando ele não existe.
- `listar_existentes() -> tuple[str, ...]` `[abstract]` — Documentos Markdown presentes no acervo, em ordem estável.
- `remover(caminho_relativo: str) -> None` `[abstract]` — Apaga um documento que deixou de ser gerado.

### `EscritorDeAcervoEmDisco` (EscritorDeAcervo)

*serviço* — Adaptador concreto sobre um diretório do sistema de arquivos.

- `escrever(documento: DocumentoDeNota) -> None` — Grava em UTF-8 com quebras de linha normalizadas.
- `ler(caminho_relativo: str) -> str | None` — Lê o arquivo, se existir.
- `listar_existentes() -> tuple[str, ...]` — Os arquivos Markdown na raiz do acervo.
- `remover(caminho_relativo: str) -> None` — Apaga o arquivo, se ainda existir.

### `EscritorDeAcervoEmMemoria` (EscritorDeAcervo)

*serviço* — Escritor determinístico que guarda os documentos num dicionário, para testes.

- `escrever(documento: DocumentoDeNota) -> None` — Guarda o conteúdo em memória.
- `ler(caminho_relativo: str) -> str | None` — Conteúdo guardado, ou None.
- `listar_existentes() -> tuple[str, ...]` — Os caminhos guardados, em ordem estável.
- `remover(caminho_relativo: str) -> None` — Registra e aplica a remoção.

### `GeradorDeAcervo`

*serviço* — Renderiza as notas e publica ou confere o diretório do acervo.

- `montar_documentos(notas: Sequence[NotaDeAprendizado]) -> tuple[DocumentoDeNota, ...]` — Consulta pura: o índice e uma nota por aprendizado, sem gravar nada.
- `publicar(notas: Sequence[NotaDeAprendizado]) -> ResultadoDoAcervo` — Comando: grava os documentos e remove o que sobrou de gerações anteriores.
- `conferir(notas: Sequence[NotaDeAprendizado]) -> tuple[str, ...]` — Consulta pura: os documentos que divergem, faltam ou sobram no acervo.

### `ResultadoDoAcervo`

*DTO imutável* — Resumo do que a publicação produziu, para relato na linha de comando.

**Campos:** `documentos_escritos: int`, `documentos_removidos: tuple[str, ...]`

## `notas/renderizador.py`

Renderização das notas em Markdown, no formato "afirmação, como se sabe, como aplicar".

| Constante | Tipo | Valor |
| :--- | :--- | :--- |
| `AVISO_DE_GERACAO` | `str` | `'> Nota gerada a partir do grafo por `graphow notas-gerar`. Não edite à…` |
| `NOME_DO_INDICE` | `str` | `'INDEX.md'` |
| `TITULO_DO_INDICE` | `str` | `'# Acervo de aprendizados'` |
| `ALCANCE_GLOBAL_NO_INDICE` | `str` | `'global'` |

### Funções do módulo

- `renderizar_nota(nota: NotaDeAprendizado) -> str` — Uma nota inteira: afirmação, como se sabe, como aplicar e os avisos.
- `renderizar_indice(notas: Sequence[NotaDeAprendizado]) -> str` — O índice do acervo: as notas por alcance, com as substituídas marcadas.

