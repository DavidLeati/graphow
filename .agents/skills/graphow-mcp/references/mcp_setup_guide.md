# Conexão ao servidor MCP do Graphow

O servidor fala JSON-RPC 2.0 sobre `stdio`. Duas decisões ficam na linha de comando, e o agente não as muda depois.

`--papel` é obrigatório, e o único valor aceito é `humano`: o servidor é o da sessão que você conduz. Sem ele o processo sai com erro de argumento antes do aperto de mão. Os agentes do `graphow orquestrar` rodam sem MCP do graphow: recebem o briefing montado por código e devolvem JSON, e quem grava no grafo é o orquestrador.

`--db` é opcional e perigoso quando mal apontado. Sem ele o banco vai para o diretório de dados do usuário (`%LOCALAPPDATA%\graphow` no Windows), que é o certo. Pasta sincronizada por nuvem coloca o log append-only sob um sincronizador que não conhece transação. Confira o caminho resolvido com `graphow banco-info`.

## Claude Code

`graphow setup` instala as duas skills (`graphow-mcp` e `graphow-gerente`) em `~/.claude/skills`, remove as cópias obsoletas e imprime o comando que registra o servidor, com o caminho do executável já resolvido:

```powershell
graphow setup
claude mcp add --scope user graphow -- "<executavel>" mcp --papel humano --autor <voce>
```

`graphow setup --escrever-settings` mescla hooks e permissões no `settings.json`, guardando o anterior em `settings.json.graphow.bak`. As permissões liberam só as ferramentas de leitura (`ler_vista`, `expandir_no`, `buscar`, `questoes`); as de escrita pedem confirmação a cada vez. Depois de cada `git pull`, rode `graphow setup` de novo; para só saber se as cópias envelheceram, use `graphow setup --conferir`. `graphow skill-instalar --destino <pasta>` instala as duas skills em outro diretório de skills. Os dois comandos leem as skills do checkout em que o pacote foi instalado com `pip install -e .`; de outro jeito, passe `--origem`.

O essencial chega ao agente mesmo sem a skill: o hook de início imprime a vista de retomada e o protocolo, e o servidor declara o mesmo protocolo em `instructions`.

## Outros ambientes

Todos usam o mesmo formato, e o `--autor` é o identificador que vai para o log:

```json
{
  "mcpServers": {
    "graphow": {
      "command": "graphow",
      "args": ["mcp", "--papel", "humano", "--autor", "voce"],
      "env": { "PYTHONUNBUFFERED": "1" }
    }
  }
}
```

Use o caminho absoluto do executável quando o venv não estiver no PATH, o caso comum nos apps desktop. Sem instalar, troque o comando por `python -m graphow.mcp.stdio_server` e aponte o `PYTHONPATH` para `src`. A saída padrão é só o canal JSON-RPC: o diagnóstico vai para a saída de erro.

## Teste rápido

```powershell
python .agents/skills/graphow-mcp/scripts/test_mcp_client.py
```

Sobe o servidor num banco temporário, confere o aperto de mão e as doze ferramentas, e verifica que um papel de agente (`--papel executor`) é recusado na abertura.

## Hooks

O servidor cobre o que o agente pede; o início e o fim da sessão entram pelo `graphow harness`, chamado pelos hooks. O de início imprime a vista de retomada (os Goals e as dúvidas abertas, os aprendizados que valem, o que a memória pede) e o protocolo. O de fim marca `concluida` na Sessao que existir e guarda a telemetria da sessão, que não é nó do grafo. O hook nunca cria nó: a Sessao nasce na primeira escrita de memória.

Os hooks leem o JSON do hook na entrada padrão com `--entrada-hook` e tiram dele o `session_id`; o id não chega por variável de ambiente. Em harness onde você já conhece o id, passe `--sessao`:

```powershell
graphow harness --fase inicio --entrada-hook
graphow harness --fase fim --sessao sess-01 --resumo "3 tarefas concluidas"
```

`--sessao` e `--entrada-hook` são exclusivos, e um dos dois é obrigatório. O comando roda dentro do hook, então é curto e não interativo de propósito.
