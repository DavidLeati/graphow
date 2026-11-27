// Teste da vista do nó (T4k3): o painel pede ao servidor o nó e o orçamento, sem papel, e não
// oferece seletor de papel. Rodado por `node --test`; tests/web/test_javascript.py o chama pela suíte do pytest.
// Sem DOM: a raiz é de mentira e o `fetch` é trocado por um que guarda o corpo enviado.

import { test } from "node:test";
import assert from "node:assert/strict";

import { TokenSimulatorView } from "../../../src/graphow/web/static/js/token_simulator_view.js";

function elementoDeMentira() {
  return { addEventListener() {}, value: "", dataset: {}, closest: () => null };
}

function raizDeMentira() {
  const filho = elementoDeMentira();
  return { innerHTML: "", addEventListener() {}, querySelector: () => filho, querySelectorAll: () => [] };
}

test("o painel monta sem seletor de papel e pede a vista sem papel no corpo", async () => {
  const corpos = [];
  globalThis.fetch = async (url, opcoes = {}) => {
    if (opcoes.body) corpos.push({ url, corpo: JSON.parse(opcoes.body) });
    const json = url.includes("/api/identity")
      ? { token: "t", autor: "humano", papel: "humano" }
      : { sucesso: true, tokens_estimados: 10, orcamento_tokens: 1000, conteudo_markdown: "x", nos_incluidos: [], vizinhos_expansiveis: [] };
    return { ok: true, json: async () => json };
  };
  const raiz = raizDeMentira();
  const estado = { selectedElement: { type: "node", id: "no-1" }, currentBranch: "main", nodes: new Map() };
  const vista = new TokenSimulatorView(raiz, { state: estado, indice: { info: new Map() }, acoes: {} });

  assert.doesNotMatch(raiz.innerHTML, /data-papel|planejador|executor/);
  await vista.atualizar({ forcar: true });

  assert.equal(corpos.length, 1);
  assert.equal(corpos[0].url, "/api/simulation/view");
  assert.deepEqual(Object.keys(corpos[0].corpo).sort(), ["id_alvo", "orcamento_tokens", "ramo_id"]);
});
