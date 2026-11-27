/**
 * O HTML da aba Configurações. Cada função recebe o que desenha e devolve um
 * trecho; quem decide quando desenhar, e o que fazer com os cliques, é
 * `configuracoes_view.js`.
 */
import { escapeHtml } from "./dom.js";
import { icone } from "./icones.js";
import { MODOS, nomeDoModo, ordenarProjetos, textoDaOrigem, textoDoGoal } from "./configuracoes_modelo.js";

/** Os dois cartões do modo do Projeto: um grupo de rádio, em que escolher o outro já grava. */
export function htmlDosCartoes(projeto, gravando) {
  const cartoes = MODOS.map((item) => {
    const selecionado = item.modo === projeto.modo;
    return `
      <button type="button" class="cfg-cartao ${selecionado ? "is-ativo" : ""}" role="radio" aria-checked="${selecionado}"
        data-projeto="${escapeHtml(projeto.id_projeto)}" data-modo="${item.modo}" ${gravando ? "disabled" : ""}>
        <span class="cfg-cartao-topo">${icone(item.icone, { tamanho: 16 })}<span class="cfg-cartao-nome">${item.nome}</span>
          <span class="cfg-cartao-marca">${selecionado ? icone("check", { tamanho: 14 }) : ""}</span></span>
        <span class="cfg-cartao-texto">${item.texto}</span>
      </button>`;
  });
  return `<div class="cfg-cartoes" role="radiogroup" aria-label="Modo do Projeto ${escapeHtml(projeto.rotulo)}">${cartoes.join("")}</div>`;
}

/** Os Goals abertos do Projeto, só para leitura: o modo de cada um é o que o laço gravou ao conduzi-lo. */
export function htmlDosGoals(goals) {
  if (!goals.length) return `<p class="texto-fraco cfg-goals-vazio">Nenhum Goal aberto.</p>`;
  const itens = goals.map((goal) => `
    <li class="cfg-goal">
      <button type="button" class="cfg-goal-nome" data-ir="${escapeHtml(goal.id)}" title="Mostrar o Goal no canvas">${escapeHtml(goal.rotulo)}</button>
      <span class="cfg-goal-modo texto-fraco">${escapeHtml(textoDoGoal(goal))}</span>
    </li>`);
  return `<ul class="cfg-goals" aria-label="Goals abertos">${itens.join("")}</ul>`;
}

/** Um Projeto: o rótulo, o modo que vale com a origem, os cartões e os Goals abertos. */
export function htmlDoProjeto(projeto, gravando) {
  return `
    <section class="cfg-secao" data-projeto-secao="${escapeHtml(projeto.id_projeto)}">
      <h3 class="cfg-titulo">${icone("workflow", { tamanho: 15 })} ${escapeHtml(projeto.rotulo)}
        <span class="cfg-modo-atual">${escapeHtml(nomeDoModo(projeto.modo))}</span></h3>
      <p class="texto-fraco cfg-secao-texto">${escapeHtml(textoDaOrigem(projeto))}</p>
      ${htmlDosCartoes(projeto, gravando)}
      ${htmlDosGoals(projeto.goals)}
    </section>`;
}

/** A lista inteira; sem Projeto, o aviso de que o grafo ainda não tem nenhum. */
export function htmlDosProjetos(projetos, gravando) {
  if (!projetos.length) return `<div class="painel-vazio"><span>Nenhum Projeto no grafo ainda.</span></div>`;
  return ordenarProjetos(projetos).map((projeto) => htmlDoProjeto(projeto, gravando)).join("");
}
