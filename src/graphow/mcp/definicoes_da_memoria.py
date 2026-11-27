"""As ferramentas de memória com o schema completo: registrar a evidência e o aprendizado, e condensar a sessão.

Todo objeto é fechado, também o de dentro das listas, e o servidor confere os
argumentos contra o `inputSchema` antes do manipulador. A sessão que ainda não
tem Sessao no grafo a ganha no mesmo lote do primeiro registro, sob o Projeto
do `repositorio`: por isso o `repositorio` é obrigatório. O papel e o ramo não
são argumentos.
"""

from graphow.mcp.construtores_de_schema import Definicao, escolha, ferramenta, lista, objeto, texto, texto_cheio

ONDE_A_SESSAO_GRAVA: dict[str, dict[str, object]] = {
    "id_sessao": texto_cheio("ID da Sessao que grava. Se ainda nao existe, nasce neste mesmo lote, sob o Projeto do repositorio."),
    "repositorio": texto_cheio("Pasta dentro do repositorio: acha ou cria o Projeto da Sessao. So e lido quando a Sessao ainda nao existe."),
}
PONTEIRO: dict[str, dict[str, object]] = {
    "afirmacao": texto_cheio("O fato observado, numa frase: e o rotulo da Evidence."),
    "arquivo": texto("Forma de arquivo: o caminho lido, relativo a raiz do trabalho. Exige linhas, trecho e commit ou sha256."),
    "linhas": texto("Com arquivo: a faixa lida, '120' ou '120-135'."),
    "trecho": texto("O texto literal lido, que cabe na faixa de linhas; na forma de fonte, o que a fonte diz."),
    "commit": texto("Com arquivo: o commit em que foi visto (git rev-parse HEAD), 40 ou 64 hexadecimais."),
    "sha256": texto("Com arquivo fora de git, no lugar do commit: os 64 hexadecimais do conteudo."),
    "fonte": texto("Forma de fonte: URL, documento ou conversa com data e participantes. Exige trecho."),
    "local": texto("Com fonte, opcional: pagina, secao ou minuto."),
}
EVIDENCIA_EMBUTIDA: dict[str, object] = objeto(PONTEIRO, ("afirmacao",))

DEFINICOES_DA_MEMORIA: list[Definicao] = [
    ferramenta(
        "registrar_evidencia",
        "Registra um fato observado como Evidence da sessao, assim que acontece: o que voce leu, a fonte que consultou, a saida de uma verificacao. "
        "O ponteiro vem inteiro, de uma das duas formas: arquivo + linhas + trecho + commit (ou sha256), ou fonte + trecho (+ local). "
        "Meio ponteiro e recusado com o nome do que falta.",
        {**ONDE_A_SESSAO_GRAVA, **PONTEIRO},
        obrigatorias=("id_sessao", "repositorio", "afirmacao"),
    ),
    ferramenta(
        "registrar_aprendizado",
        "Chame antes de terminar, para cada licao que vale alem desta sessao. Registra um Aprendizado: o que sobrevive ao projeto, "
        "com a afirmacao numa linha, como aplicar e de onde saiu. Nasce produzido pela sessao e aponta por deriva_de para cada origem; "
        "sem nenhuma, em origens ou em evidencias, e recusado. Evidencias descreve Evidence novas (mesmo ponteiro de registrar_evidencia), "
        "criadas no mesmo lote e ligadas por deriva_de. Para consolidar, passe em substitui os ids dos Aprendizados absorvidos. "
        "Promover (promover_aprendizado): no Projeto autonomo, outra sessao promove; no supervisionado, o dono promove na tela de Memoria. Ate la o aprendizado vale so onde nasceu.",
        {
            **ONDE_A_SESSAO_GRAVA,
            "afirmacao": texto_cheio("A licao em uma linha: e o rotulo do no."),
            "como_aplicar": texto_cheio("O que fazer com isto na proxima vez."),
            "origens": lista(texto_cheio("ID de um no que ja existe."), "IDs das Evidence, Decision, Note, Artifact ou Task de onde a licao saiu."),
            "evidencias": lista(EVIDENCIA_EMBUTIDA, "Evidence novas de onde a licao saiu, criadas no mesmo lote. Ao menos uma origem, aqui ou em origens."),
            "substitui": lista(texto_cheio("ID de um Aprendizado."), "IDs dos Aprendizados que este consolida; o absorvido sai da vista quando este for promovido."),
        },
        obrigatorias=("id_sessao", "repositorio", "afirmacao", "como_aplicar"),
    ),
    ferramenta(
        "condensar_sessao",
        "Condensa uma sessao em prosa: o que ela decidiu, o que ficou aberto e onde parou, para quem a retomar. "
        "E o que a vista de retomada pede para a sessao encerrada com trabalho e sem condensacao. "
        "As origens sao os ids de nos que a propria sessao produziu: um que ela nao produziu e recusado com o id. "
        "O corpo fica na Sessao, e uma condensacao nova da mesma sessao passa a ser a que a vista mostra; a anterior fica no log.",
        {
            "id_sessao": texto_cheio("ID da Sessao a condensar, uma encerrada ou a que chama. Tem de existir: a condensacao e de quem ja gravou."),
            "corpo": texto_cheio("A condensacao em prosa; pode ter varias linhas."),
            "origens": lista(texto_cheio("ID de um no que a sessao produziu."), "Os ids dos nos que o corpo resume: Evidence, Decision, Artifact, Aprendizado e outros que a sessao produziu."),
        },
        obrigatorias=("id_sessao", "corpo", "origens"),
    ),
    ferramenta(
        "promover_aprendizado",
        "Da ao Aprendizado alcance sobre o Projeto dele: ele passa a valer para todo Goal e sessao do Projeto. "
        "No Projeto em modo autonomo, uma sessao promove o que OUTRA registrou: a sessao que registrou o aprendizado nao o promove. "
        "No modo supervisionado a ferramenta recusa, e a promocao e feita na tela de Memoria, pelo dono. "
        "O alvo global tambem e sempre recusado, em qualquer modo: promover ao global e na tela. "
        "Grava promovido_por, promovido_por_papel e promovido_na_sessao.",
        {
            "id_aprendizado": texto_cheio("ID do Aprendizado a promover."),
            "id_sessao": texto_cheio("ID da sessao que promove. Nao pode ser a que registrou o aprendizado."),
            "alvo": escolha(("projeto", "global"), "'projeto': o Projeto onde o aprendizado nasceu. 'global' e sempre recusado pela ferramenta: e da tela."),
        },
        obrigatorias=("id_aprendizado", "id_sessao", "alvo"),
    ),
]
