/**
 * Como a interface apresenta a ontologia: nome legível, ícone e cor de cada tipo.
 *
 * O que o kernel aceita — pares de aresta e vocabulário de status — não mora
 * aqui: vem de `/api/ontologia`, lido da mesma tabela que o `SchemaGate` aplica.
 * Este arquivo só guarda o que é apresentação, e por isso pode divergir sem
 * quebrar nada além da aparência.
 */

export const TIPOS_CONTEINER = ["Projeto", "Setor", "Sessao"];

// O que a árvore abre como escopo do canvas: os contêineres e o Goal, que guarda o livro-razão dele.
export const TIPOS_NAVEGAVEIS = [...TIPOS_CONTEINER, "Goal"];

// Os tipos que a escrita aceita, enquanto /api/ontologia não responde; depois dela, vale o que ela publica.
const TIPOS_DA_ESCRITA_PADRAO = ["Projeto", "Goal", "Sessao", "Criterio", "Task", "Question", "Decision", "Evidence", "Achado", "Artifact", "Aprendizado"];

// De onde cada tipo pende, enquanto /api/ontologia não responde: [aresta, tipos do pai].
const PAIS_PADRAO = {
  Goal: ["contem", ["Projeto"]],
  Sessao: ["contem", ["Projeto"]],
  Criterio: ["contem", ["Goal"]],
  Decision: ["contem", ["Goal"]],
  Task: ["contem", ["Goal"]],
  Artifact: ["contem", ["Goal"]],
  Evidence: ["contem", ["Goal"]],
  Achado: ["contem", ["Goal"]],
  Question: ["contem", ["Goal"]],
  Aprendizado: ["produz", ["Sessao"]],
};

// Ordem de leitura dentro de um Goal ou de uma sessão: intenção, trabalho, bloqueio, decisão, prova.
// Os tipos legados (Constraint, Run, Note) ficam na lista para o legado ler na mesma ordem; ela não decide o que se cria.
export const ORDEM_DE_TRABALHO = ["Goal", "Criterio", "Task", "Question", "Decision", "Constraint", "Evidence", "Achado", "Artifact", "Run", "Note", "Aprendizado"];

const APRESENTACAO_DOS_TIPOS = {
  Projeto: { nome: "Projeto", plural: "Projetos", icone: "briefcase", descricao: "Raiz macro da iniciativa" },
  Governanca: { nome: "Governança", plural: "Governanças", icone: "shield", descricao: "Política de governança global: o que os agentes podem fazer, só o humano a escreve" },
  Setor: { nome: "Setor", plural: "Setores", icone: "folder", descricao: "Domínio ou subsistema técnico" },
  Sessao: { nome: "Sessão", plural: "Sessões", icone: "folder-clock", descricao: "Janela de contexto temporal" },
  Goal: { nome: "Goal", plural: "Goals", icone: "target", descricao: "Intenção ou objetivo de alto nível" },
  Task: { nome: "Task", plural: "Tasks", icone: "square-check", descricao: "Unidade atômica de trabalho" },
  Decision: { nome: "Decision", plural: "Decisions", icone: "scale", descricao: "Decisão arquitetural ou técnica" },
  Question: { nome: "Question", plural: "Questions", icone: "help-circle", descricao: "Dúvida que bloqueia uma tarefa" },
  Constraint: { nome: "Constraint", plural: "Constraints", icone: "shield", descricao: "Restrição inviolável" },
  Criterio: { nome: "Critério", plural: "Critérios", icone: "list-checks", descricao: "Critério de aceite do Goal, com o estado que as verificações lhe dão" },
  Achado: { nome: "Achado", plural: "Achados", icone: "bug", descricao: "Problema que uma verificação achou: bloqueante quando fere critério ou decisão" },
  Artifact: { nome: "Artifact", plural: "Artifacts", icone: "package", descricao: "Entregável concreto" },
  Evidence: { nome: "Evidence", plural: "Evidences", icone: "flask", descricao: "Dado empírico que justifica decisões" },
  Run: { nome: "Run", plural: "Runs", icone: "activity", descricao: "Execução e telemetria de um agente" },
  Note: { nome: "Note", plural: "Notes", icone: "sticky-note", descricao: "Anotação livre ou aviso reativo" },
  Aprendizado: { nome: "Aprendizado", plural: "Aprendizados", icone: "lightbulb", descricao: "Memória de longo prazo: o que sobrevive ao projeto, com origem obrigatória" },
};

export function apresentarTipo(tipo) {
  return APRESENTACAO_DOS_TIPOS[tipo] || { nome: tipo || "?", plural: tipo || "?", icone: "circle", descricao: "" };
}

/** Cor do tipo como referência às variáveis do tema, que o canvas também usa. */
export function corDoTipo(tipo) {
  return `var(--color-${String(tipo || "note").toLowerCase()}, var(--color-note))`;
}

export function ehConteiner(tipo) {
  return TIPOS_CONTEINER.includes(tipo);
}

export function ehNavegavel(tipo) {
  return TIPOS_NAVEGAVEIS.includes(tipo);
}

// Leitura em duas direções: quem está na origem "decompõe"; quem está no destino "é decomposto por".
const LEITURA_DAS_ARESTAS = {
  contem: { saida: "contém", entrada: "contido em", descricao: "Hierarquia estrutural de navegação" },
  produz: { saida: "produz", entrada: "produzido por", descricao: "Item de trabalho criado no escopo da sessão" },
  ocorreu_em: { saida: "ocorreu em", entrada: "palco de", descricao: "Execução agêntica associada à sessão" },
  decompoe: { saida: "decompõe", entrada: "decomposto de", descricao: "Decomposição hierárquica de tarefas" },
  depende_de: { saida: "depende de", entrada: "pré-requisito de", descricao: "Pré-requisito de execução (DAG estrito)" },
  bloqueia: { saida: "bloqueia", entrada: "bloqueado por", descricao: "Impede a conclusão até resolução humana" },
  justifica: { saida: "justifica", entrada: "justificado por", descricao: "Fundamentação empírica de decisões" },
  contradiz: { saida: "contradiz", entrada: "contradito por", descricao: "Registro de evidência conflitante" },
  substitui: { saida: "substitui", entrada: "substituído por", descricao: "Evolução e invalidação histórica" },
  escopa: { saida: "escopa", entrada: "escopado por", descricao: "Restrição mandatória sobre a execução" },
  deriva_de: { saida: "deriva de", entrada: "origem de", descricao: "Proveniência de artefatos, notas e aprendizados" },
  vale_para: { saida: "vale para", entrada: "recebe o aprendizado", descricao: "Alcance de um aprendizado promovido pelo humano" },
  orienta: { saida: "orienta", entrada: "orientado por", descricao: "Decisão que vale para a tarefa ou o objetivo" },
  motivada_por: { saida: "motivada por", entrada: "motivou", descricao: "De que decisão, achado, trabalho ou dúvida a tarefa nasceu" },
  acompanha: { saida: "acompanha", entrada: "acompanhada por", descricao: "Tarefa que acompanha a reprovação aceita pelo árbitro" },
  integra: { saida: "integra", entrada: "integrada por", descricao: "Tarefa que integra a entrega de outra" },
  desfaz: { saida: "desfaz", entrada: "desfeita por", descricao: "Tarefa que desfaz uma decisão substituída ou revogada" },
  fere: { saida: "fere", entrada: "ferido por", descricao: "Achado que fere o critério ou a decisão: por isso ele é bloqueante" },
};

export function lerAresta(tipo) {
  return LEITURA_DAS_ARESTAS[tipo] || { saida: tipo, entrada: tipo, descricao: "" };
}

export function corDaAresta(tipo) {
  return `var(--edge-${tipo}, var(--edge-default))`;
}

// Classe visual de cada status: o que está feito, o que anda, o que para e o que espera.
const TOM_DOS_STATUS = {
  concluido: "ok",
  respondida: "ok",
  adotada: "ok",
  concluida: "ok",
  em_andamento: "andamento",
  pronto_para_revisao: "andamento",
  iniciada: "andamento",
  ativa: "andamento",
  bloqueado: "alerta",
  refutada: "alerta",
  falha: "alerta",
  aberta: "espera",
  pendente: "espera",
  // Critério e Achado: o estado que as verificações lhes dão.
  atende: "ok",
  resolvido: "ok",
  parcial: "andamento",
  corrigido: "andamento",
  nao_atende: "alerta",
  aberto: "alerta",
  solicitada: "espera",
  descartada: "neutro",
};

export function tomDoStatus(status) {
  return TOM_DOS_STATUS[status] || "neutro";
}

export function apresentarStatus(status) {
  return String(status || "").replace(/_/g, " ");
}

/**
 * Vocabulário que o kernel aplica, preenchido por `/api/ontologia` na partida.
 * Os valores iniciais só existem para a tela funcionar se essa leitura falhar.
 */
const vocabulario = {
  tiposNo: TIPOS_DA_ESCRITA_PADRAO,
  tiposLegados: ["Setor", "Note", "Constraint", "Run", "Governanca"],
  arestas: {},
  status: {
    Task: ["pendente", "em_andamento", "pronto_para_revisao", "concluido", "bloqueado"],
    Goal: ["pendente", "em_andamento", "concluido"],
    Question: ["aberta", "respondida", "descartada"],
    Sessao: ["ativa", "concluida"],
  },
  niveisAutonomia: ["estrito", "ilimitado"],
};

export function definirVocabulario(publicado) {
  if (!publicado || !publicado.arestas) return;
  vocabulario.tiposNo = publicado.tipos_no || vocabulario.tiposNo;
  vocabulario.tiposLegados = publicado.tipos_legados || vocabulario.tiposLegados;
  vocabulario.arestas = publicado.arestas;
  vocabulario.status = publicado.status || vocabulario.status;
  vocabulario.niveisAutonomia = publicado.niveis_autonomia || vocabulario.niveisAutonomia;
}

export function tiposDeAresta() {
  const conhecidos = Object.keys(vocabulario.arestas);
  return conhecidos.length ? conhecidos : Object.keys(LEITURA_DAS_ARESTAS);
}

/** Tipos de aresta que o portão aceita entre os dois tipos de nó, na ordem da ontologia. */
export function arestasPermitidas(tipoOrigem, tipoDestino) {
  return tiposDeAresta().filter((tipo) =>
    (vocabulario.arestas[tipo] || []).some(([origem, destino]) => origem === tipoOrigem && destino === tipoDestino)
  );
}

export function statusDoTipo(tipo) {
  return vocabulario.status[tipo] || null;
}

export function niveisDeAutonomia() {
  return vocabulario.niveisAutonomia;
}

/** Os tipos de nó que o menu de criação oferece: só os que a escrita aceita, sem os contêineres. */
export function tiposDeTrabalho() {
  return vocabulario.tiposNo.filter((tipo) => !ehConteiner(tipo));
}

/** Todos os tipos da escrita, contêineres inclusive: o que a busca oferece como filtro. */
export function tiposDaEscrita() {
  return [...vocabulario.tiposNo];
}

/** Indica que o tipo é legado: o banco o guarda e a tela o lê, mas a escrita já não o cria. */
export function ehTipoLegado(tipo) {
  return vocabulario.tiposLegados.includes(tipo);
}

/**
 * De onde o nó novo pende, lido das arestas que o portão aceita: `contem` (o Goal ou
 * o Projeto) ou `produz` (a Sessao), com os tipos que podem ser o pai. Null quando o
 * tipo não pende de ninguém (o Projeto).
 */
export function paisDoNovoNo(tipo) {
  for (const aresta of ["contem", "produz"]) {
    const tiposDoPai = (vocabulario.arestas[aresta] || []).filter(([, destino]) => destino === tipo)
      .map(([origem]) => origem)
      .filter((origem) => !ehTipoLegado(origem));
    if (tiposDoPai.length) return { aresta, tiposDoPai };
  }
  const padrao = PAIS_PADRAO[tipo];
  return padrao ? { aresta: padrao[0], tiposDoPai: padrao[1] } : null;
}

/**
 * A marca de legado do nó, em uma frase, ou vazio quando o nó é do livro-razão. O nó legado
 * (um tipo que a escrita já não cria, ou um nó que pende de um Setor) segue lido, movido e removido.
 */
export function descricaoDoLegado(no) {
  if (!no) return "";
  if (ehTipoLegado(no.tipo)) return `${apresentarTipo(no.tipo).nome} é um tipo legado: a escrita já não o cria. Ele segue lido, movido e removido.`;
  return no.legado ? "Este nó pende de um Setor, que é legado. Ele segue lido, movido e removido." : "";
}
