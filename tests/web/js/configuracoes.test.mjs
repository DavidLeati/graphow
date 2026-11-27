// Testes da aba Configurações, que mostra o modo de cada Projeto e dos Goals abertos dele
// (T4j2): os textos e o corpo da escrita (sem DOM), o HTML dos cartões e a tela com a API
// trocada por uma de mentira. Rodados por `node --test`; tests/web/test_javascript.py os
// chama pela suíte do pytest.

import { test } from "node:test";
import assert from "node:assert/strict";

import { api } from "../../../src/graphow/web/static/js/api.js";
import {
  corpoDoModo, mensagemDeRecusa, nomeDoModo, ordenarProjetos, textoDaOrigem, textoDoGoal,
} from "../../../src/graphow/web/static/js/configuracoes_modelo.js";
import { htmlDosCartoes, htmlDosGoals, htmlDosProjetos } from "../../../src/graphow/web/static/js/configuracoes_html.js";
import { ConfiguracoesView } from "../../../src/graphow/web/static/js/configuracoes_view.js";

const ALFA = {
  id_projeto: "proj-a", rotulo: "Alfa", modo: "autonomo", declarado: false,
  origem: "convertido de governanca-global: arbitragem_maxima",
  goals: [{ id: "goal-1", rotulo: "Meta <um>", modo: "autonomo", origem_do_modo: "--modo" }],
};
const BETA = { id_projeto: "proj-b", rotulo: "Beta", modo: "supervisionado", declarado: true, origem: "modo do Projeto proj-b", goals: [] };
const GAMA = { id_projeto: "proj-c", rotulo: "Gama", modo: "supervisionado", declarado: false, origem: "padrao", goals: [] };

test("os dois modos tem nome legivel e um valor desconhecido aparece como veio", () => {
  assert.equal(nomeDoModo("supervisionado"), "Supervisionado");
  assert.equal(nomeDoModo("autonomo"), "Autônomo");
  assert.equal(nomeDoModo("livre"), "livre");
  assert.equal(nomeDoModo(null), "sem modo");
});

test("a origem diz se o modo esta no Projeto, veio da conversao ou e o padrao", () => {
  assert.equal(textoDaOrigem(BETA), "Definido no Projeto.");
  assert.match(textoDaOrigem(ALFA), /Ainda não definido no Projeto: convertido de governanca-global: arbitragem_maxima\./);
  assert.match(textoDaOrigem(GAMA), /^Padrão: nenhum modo definido/);
});

test("o Goal mostra o modo que o laco gravou e de onde veio, ou diz que nenhum laco o conduz", () => {
  assert.equal(textoDoGoal({ modo: "autonomo", origem_do_modo: "--modo" }), "Autônomo (origem: pedido do --modo)");
  assert.equal(textoDoGoal({ modo: "supervisionado", origem_do_modo: "modo do Projeto proj-a" }), "Supervisionado (origem: modo do Projeto proj-a)");
  assert.equal(textoDoGoal({ modo: "supervisionado", origem_do_modo: "" }), "Supervisionado");
  assert.equal(textoDoGoal({ modo: null, origem_do_modo: "" }), "O orquestrador ainda não conduz este Goal.");
});

test("o corpo da escrita leva so o modo, e a recusa mostra o primeiro problema", () => {
  assert.deepEqual(corpoDoModo("autonomo"), { modo: "autonomo" });
  assert.equal(mensagemDeRecusa({ problemas: ["o valor 'x' não é um modo"], mensagem: "Modo invalido" }), "o valor 'x' não é um modo");
  assert.equal(mensagemDeRecusa({ mensagem: "Projeto nao encontrado" }), "Projeto nao encontrado");
  assert.equal(mensagemDeRecusa(null), "recusado pelo servidor");
});

test("os Projetos com Goal aberto vem primeiro, depois pelo rotulo, sem mexer na lista recebida", () => {
  const lista = [GAMA, BETA, ALFA];
  assert.deepEqual(ordenarProjetos(lista).map((projeto) => projeto.rotulo), ["Alfa", "Beta", "Gama"]);
  assert.deepEqual(lista.map((projeto) => projeto.rotulo), ["Gama", "Beta", "Alfa"]);
});

test("os cartoes marcam o modo que vale e a escrita em curso os desabilita", () => {
  const html = htmlDosCartoes(ALFA, false);
  assert.equal((html.match(/role="radio"/g) || []).length, 2);
  assert.match(html, /aria-checked="true"\s+data-projeto="proj-a" data-modo="autonomo"/);
  assert.match(html, /aria-checked="false"\s+data-projeto="proj-a" data-modo="supervisionado"/);
  assert.doesNotMatch(html, /disabled/);
  assert.equal((htmlDosCartoes(ALFA, true).match(/disabled/g) || []).length, 2);
});

test("os Goals abertos sao so leitura: o nome vai ao canvas e o texto escapa", () => {
  const html = htmlDosGoals(ALFA.goals);
  assert.match(html, /data-ir="goal-1"/);
  assert.match(html, /Meta &lt;um&gt;/);
  assert.match(html, /Autônomo \(origem: pedido do --modo\)/);
  assert.doesNotMatch(html, /data-modo=|<select|<input/);
  assert.match(htmlDosGoals([]), /Nenhum Goal aberto\./);
});

test("a lista traz uma secao por Projeto, e sem Projeto avisa", () => {
  const html = htmlDosProjetos([BETA, ALFA], false);
  assert.deepEqual(html.match(/data-projeto-secao="[^"]*"/g), ['data-projeto-secao="proj-a"', 'data-projeto-secao="proj-b"']);
  assert.match(htmlDosProjetos([], false), /Nenhum Projeto no grafo ainda\./);
});

test("api.modos le pelo ramo e api.gravarModoDoProjeto faz PUT com o token na rota do Projeto", async () => {
  const pedidos = [];
  const original = globalThis.fetch;
  globalThis.fetch = async (url, opcoes = {}) => {
    pedidos.push({ url, opcoes });
    return { ok: true, json: async () => (url === "/api/identity" ? { token: "tok" } : { sucesso: true }) };
  };
  try {
    await api.modos("main");
    await api.gravarModoDoProjeto("proj a", { modo: "autonomo", ramo_id: "main" });
  } finally {
    globalThis.fetch = original;
  }
  const reais = pedidos.filter((pedido) => pedido.url !== "/api/identity");
  assert.equal(reais[0].url, "/api/modos?ramo=main");
  assert.equal(reais[1].url, "/api/projetos/proj%20a/modo");
  assert.equal(reais[1].opcoes.method, "PUT");
  assert.equal(reais[1].opcoes.headers["X-Graphow-Token"], "tok");
  assert.deepEqual(JSON.parse(reais[1].opcoes.body), { modo: "autonomo", ramo_id: "main" });
});

function telaDeMentira() {
  const corpo = { innerHTML: "" };
  const ouvintes = {};
  const raiz = {
    innerHTML: "",
    addEventListener: (tipo, funcao) => { ouvintes[tipo] = funcao; },
    querySelector: () => corpo,
  };
  const abertos = [];
  const acoes = { mostrarNoCanvas: (id) => abertos.push(id) };
  const view = new ConfiguracoesView(raiz, { state: { currentBranch: "main" }, indice: { no: () => null }, acoes });
  return { view, corpo, ouvintes, abertos };
}

function cliqueEm(seletor, dados) {
  return { target: { closest: (procurado) => (procurado === seletor ? { dataset: dados, getAttribute: () => "false" } : null) } };
}

test("a tela lista os Projetos que o servidor devolve e mostra o erro quando nao ha o que listar", async () => {
  const original = api.modos;
  const { view, corpo } = telaDeMentira();
  try {
    api.modos = async () => ({ sucesso: false, mensagem: "falhou" });
    await view.abrir();
    assert.match(corpo.innerHTML, /mod-alerta[\s\S]*falhou/);
    api.modos = async () => ({ sucesso: true, versao_log: 3, projetos: [ALFA, BETA] });
    await view.atualizar();
  } finally {
    api.modos = original;
  }
  assert.match(corpo.innerHTML, /data-projeto-secao="proj-a"/);
  assert.match(corpo.innerHTML, /data-projeto-secao="proj-b"/);
});

test("escolher o outro cartao grava o modo no Projeto e relê; o Goal abre no canvas", async () => {
  const originais = { modos: api.modos, gravar: api.gravarModoDoProjeto, document: globalThis.document, setTimeout: globalThis.setTimeout };
  const gravacoes = [];
  const { view, corpo, ouvintes, abertos } = telaDeMentira();
  globalThis.document = { getElementById: () => ({ appendChild() {} }), createElement: () => ({ addEventListener() {}, remove() {}, appendChild() {} }) };
  globalThis.setTimeout = () => 0;
  try {
    api.modos = async () => ({ sucesso: true, projetos: [{ ...BETA, modo: gravacoes.length ? "autonomo" : "supervisionado" }] });
    api.gravarModoDoProjeto = async (id, payload) => { gravacoes.push({ id, payload }); return { sucesso: true }; };
    await view.abrir();
    await ouvintes.click(cliqueEm("[data-modo]", { projeto: "proj-b", modo: "autonomo" }));
    await new Promise((resolver) => originais.setTimeout(resolver, 0));
    ouvintes.click(cliqueEm("[data-ir]", { ir: "goal-9" }));
  } finally {
    Object.assign(api, { modos: originais.modos, gravarModoDoProjeto: originais.gravar });
    Object.assign(globalThis, { document: originais.document, setTimeout: originais.setTimeout });
  }
  assert.deepEqual(gravacoes, [{ id: "proj-b", payload: { modo: "autonomo", ramo_id: "main" } }]);
  assert.match(corpo.innerHTML, /aria-checked="true"\s+data-projeto="proj-b" data-modo="autonomo"/);
  assert.deepEqual(abertos, ["goal-9"]);
});
