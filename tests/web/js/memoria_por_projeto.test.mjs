// Testes da T4o4: a tela de Memória por Projeto. As pendências vêm da resposta (calculadas do estado),
// as sessões só com telemetria ficam fora até o botão pedir, o alcance efetivo diz o Projeto e quem
// promoveu aparece como texto, sem o selo do árbitro. Rodados por `node --test`; sem DOM.

import { test } from "node:test";
import assert from "node:assert/strict";

import { api } from "../../../src/graphow/web/static/js/api.js";
import { DialogosDeMemoria } from "../../../src/graphow/web/static/js/dialogos_memoria.js";
import { MemoriaView } from "../../../src/graphow/web/static/js/memoria_view.js";

function raizDeMentira() {
  return { innerHTML: "", addEventListener() {}, querySelector: () => null, querySelectorAll: () => [] };
}

function estado(sobrescrever = {}) {
  return { nodes: new Map(), edges: new Map(), isTimeTraveling: false, currentBranch: "main", escopo: null, ...sobrescrever };
}

const INDICE = { conteineres: new Map(), no: () => null, ancestrais: () => [], info: new Map() };

const APRENDIZADO = {
  id: "apr-1", afirmacao: "Valide na borda", como_aplicar: "", sessao_id: "sess-1", alcances: [], origens: [], contradicoes: [],
  substituto: null, valido_ate: "", promovido: false, vigente: true, autor: "executor", papel: "executor", seq_criacao: 3,
  promovido_por: "", promovido_por_papel: "", promovido_na_sessao: "", projetos: [], alcances_efetivos: [],
};

const SESSAO = {
  id: "sess-1", rotulo: "Sessao 1", status: "concluida", resumo: "", setor_id: null, fechamento: [], condensacao: "pendente",
  id_condensacao: null, seq_criacao: 2,
};

function resposta(sobrescrever = {}) {
  return {
    sucesso: true, ramo_id: "main", projeto_id: "", aprendizados: [APRENDIZADO], sessoes: [SESSAO], sessoes_so_com_telemetria: 0,
    pendencias: { sessoes_por_condensar: [], alcances_por_consolidar: [], aprendizados_por_promover: [] },
    ...sobrescrever,
  };
}

test("as pendencias da resposta aparecem: sessao por condensar, alcance por consolidar e aprendizado a promover", () => {
  const memoria = new MemoriaView(raizDeMentira(), { state: estado(), indice: INDICE, acoes: {} });
  memoria.dados = resposta({
    pendencias: {
      sessoes_por_condensar: ["sess-1"],
      alcances_por_consolidar: [{ id: "proj-1", rotulo: "Projeto Um", total: 13, vigentes: [] }],
      aprendizados_por_promover: ["apr-1"],
    },
  });

  const html = memoria.montarPendencias();

  assert.match(html, /data-secao="pendencias"/);
  assert.match(html, /Sessao 1/);
  assert.match(html, /por condensar/);
  assert.match(html, /Projeto Um/);
  assert.match(html, /13 vigentes/);
  assert.match(html, /Valide na borda/);
  assert.match(html, /esperam promoção/);
  memoria.render();
  assert.match(memoria.raiz.innerHTML, /data-secao="pendencias"/);
});

test("sem pendencia a secao diz que a memoria esta em dia", () => {
  const memoria = new MemoriaView(raizDeMentira(), { state: estado(), indice: INDICE, acoes: {} });
  memoria.dados = resposta();

  assert.match(memoria.montarPendencias(), /Em dia/);
});

test("o aprendizado promovido ao Setor mostra o Projeto para o qual vale, a partir do alcance efetivo", () => {
  const indice = { ...INDICE, conteineres: new Map([["setor-1", { rotulo: "Setor Um" }], ["proj-1", { rotulo: "Projeto Um" }]]) };
  const memoria = new MemoriaView(raizDeMentira(), { state: estado(), indice, acoes: {} });
  const item = { ...APRENDIZADO, promovido: true, alcances: ["setor-1"], alcances_efetivos: ["proj-1"], projetos: [] };

  const html = memoria.montarAprendizado(item);

  assert.match(html, /Setor Um/);
  assert.match(html, /vale para o Projeto Projeto Um/);
});

test("quem promoveu aparece como texto com o autor, o papel e a sessao, sem depender do selo", () => {
  const indice = { ...INDICE, conteineres: new Map([["sess-9", { rotulo: "Sessao Nove" }]]) };
  const memoria = new MemoriaView(raizDeMentira(), { state: estado(), indice, acoes: {} });
  const item = { ...APRENDIZADO, promovido: true, alcances: ["proj-1"], promovido_por: "david", promovido_por_papel: "humano", promovido_na_sessao: "sess-9" };

  const html = memoria.montarAprendizado(item);

  assert.match(html, /promovido por david \(humano\) na sessão/);
  assert.match(html, /Sessao Nove/);
  assert.doesNotMatch(html, /selo-arbitro/);
});

test("o promovido antigo, so com o papel gravado, segue mostrando o papel", () => {
  const memoria = new MemoriaView(raizDeMentira(), { state: estado(), indice: INDICE, acoes: {} });
  const antigo = { ...APRENDIZADO, promovido: true, alcances: ["setor-1"], promovido_por: "", promovido_por_papel: "arbitro" };

  assert.match(memoria.montarAprendizado(antigo), /promovido \(arbitro\)/);
  assert.doesNotMatch(memoria.montarAprendizado({ ...antigo, promovido_por_papel: "" }), /promovido (por|\()/);
});

test("api.memoria leva o Projeto e o pedido das sessoes so com telemetria na query", async () => {
  const pedidos = [];
  const original = globalThis.fetch;
  globalThis.fetch = async (url) => {
    pedidos.push(url);
    return { ok: true, json: async () => ({ sucesso: true }) };
  };
  try {
    await api.memoria("main", { projetoId: "proj-a", comTelemetria: true });
    await api.memoria("main");
  } finally {
    globalThis.fetch = original;
  }
  assert.deepEqual(pedidos, ["/api/memoria?ramo=main&projeto_id=proj-a&sessoes=todas", "/api/memoria?ramo=main"]);
});

test("a tela pede a memoria do Projeto do escopo e relê quando o Projeto muda", async () => {
  const pedidos = [];
  const original = api.memoria;
  api.memoria = async (ramo, opcoes) => {
    pedidos.push({ ramo, ...opcoes });
    return resposta();
  };
  try {
    const state = estado({ escopo: { tipo: "Projeto", id: "proj-a" } });
    const memoria = new MemoriaView(raizDeMentira(), { state, indice: INDICE, acoes: {} });
    await memoria.atualizar();
    await memoria.atualizar();
    state.escopo = { tipo: "Sessao", id: "sess-1", projetoId: "proj-b" };
    await memoria.atualizar();
    state.escopo = null;
    await memoria.atualizar();
  } finally {
    api.memoria = original;
  }
  assert.deepEqual(pedidos.map((pedido) => pedido.projetoId), ["proj-a", "proj-b", ""]);
  assert.ok(pedidos.every((pedido) => pedido.comTelemetria === false));
});

test("o botao das sessoes so com telemetria aparece com a contagem e o clique pede todas", async () => {
  const pedidos = [];
  const original = api.memoria;
  api.memoria = async (ramo, opcoes) => {
    pedidos.push(opcoes.comTelemetria);
    return resposta({ sessoes_so_com_telemetria: 185 });
  };
  try {
    const memoria = new MemoriaView(raizDeMentira(), { state: estado(), indice: INDICE, acoes: {} });
    await memoria.atualizar();
    assert.match(memoria.raiz.innerHTML, /data-acao-memoria="telemetria"/);
    assert.match(memoria.raiz.innerHTML, /mostrar 185 sessões só com telemetria/);

    await memoria.executarBotao({ dataset: { acaoMemoria: "telemetria" } });
    assert.match(memoria.raiz.innerHTML, /ocultar as 185 sessões só com telemetria/);
  } finally {
    api.memoria = original;
  }
  assert.deepEqual(pedidos, [false, true]);
});

test("a promocao oferece so Projetos e o global, e a lista nao traz Setor", () => {
  const conteineres = new Map([
    ["proj-1", { id: "proj-1", tipo: "Projeto", rotulo: "Projeto Um" }],
    ["setor-1", { id: "setor-1", tipo: "Setor", rotulo: "Setor Um" }],
  ]);
  const dialogos = new DialogosDeMemoria({ state: estado(), indice: { ...INDICE, conteineres }, aoGravar() {} });

  const lista = dialogos.montarListaDeAlvos();

  assert.match(lista, /data-alvo="proj-1"/);
  assert.doesNotMatch(lista, /data-alvo="setor-1"/);
});
