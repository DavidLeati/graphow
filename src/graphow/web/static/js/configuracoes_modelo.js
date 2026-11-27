/**
 * A parte pura da aba Configurações: os nomes dos dois modos, o texto da origem
 * e o corpo da escrita. Sem DOM nem rede, para o `node --test` a exercitar.
 * A regra que escolhe o modo (o do pedido, o do Projeto, a conversão da
 * governança antiga, o padrão) mora no servidor; aqui só se apresenta o que ele
 * devolveu.
 */

export const MODO_SUPERVISIONADO = "supervisionado";
export const MODO_AUTONOMO = "autonomo";

export const MODOS = [
  {
    modo: MODO_SUPERVISIONADO,
    nome: "Supervisionado",
    icone: "shield",
    texto: "O laço para nos portões fixos e espera o humano: aprovar o plano, responder dúvida, fechar o Goal.",
  },
  {
    modo: MODO_AUTONOMO,
    nome: "Autônomo",
    icone: "workflow",
    texto: "O laço segue sozinho até onde puder e só para no que não decide: dúvida de negócio e desvio do plano.",
  },
];

const ORIGEM_PADRAO = "padrao";
const ORIGEM_DO_PEDIDO = "--modo";
const TEXTO_VAZIO = "";

/** O nome do modo para a tela; um valor que o servidor mande e a tela não conheça aparece como veio. */
export function nomeDoModo(modo) {
  return MODOS.find((item) => item.modo === modo)?.nome ?? String(modo ?? "sem modo");
}

/** Diz de onde vem o modo do Projeto: gravado nele, convertido da governança antiga ou o padrão. */
export function textoDaOrigem(projeto) {
  if (projeto.declarado) return "Definido no Projeto.";
  if (projeto.origem === ORIGEM_PADRAO) return "Padrão: nenhum modo definido e nenhuma governança antiga a converter.";
  return `Ainda não definido no Projeto: ${projeto.origem}.`;
}

/** O Goal aberto na tela: o modo que o laço gravou nele e de onde veio, ou o aviso de que nenhum laço o conduz. */
export function textoDoGoal(goal) {
  if (!goal.modo) return "O orquestrador ainda não conduz este Goal.";
  const origem = goal.origem_do_modo ? ` (origem: ${goal.origem_do_modo === ORIGEM_DO_PEDIDO ? "pedido do --modo" : goal.origem_do_modo})` : TEXTO_VAZIO;
  return `${nomeDoModo(goal.modo)}${origem}`;
}

/** O corpo do PUT: só o modo; o ramo é do chamador e a identidade é do servidor. */
export function corpoDoModo(modo) {
  return { modo };
}

/** A mensagem de uma recusa do servidor, com o primeiro problema quando há. */
export function mensagemDeRecusa(recibo) {
  return recibo?.problemas?.[0] || recibo?.mensagem || "recusado pelo servidor";
}

/** Ordena os Projetos como a tela os mostra: os com Goal aberto primeiro, depois pelo rótulo. */
export function ordenarProjetos(projetos) {
  return [...projetos].sort((a, b) => (b.goals.length > 0) - (a.goals.length > 0) || a.rotulo.localeCompare(b.rotulo));
}
