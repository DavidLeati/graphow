// Teste do estado no cartão do nó (T4k2): cada tipo do livro-razão mostra o estado que o servidor diz.
// Rodado por `node --test`; tests/web/test_javascript.py o chama pela suíte do pytest.

import { test } from "node:test";
import assert from "node:assert/strict";

import { selosDoCartao } from "../../../src/graphow/web/static/js/estado_do_cartao.js";

const textos = (no) => selosDoCartao(no).map((selo) => selo.texto);
const COMMIT = "0123456789abcdef0123456789abcdef01234567";

test("o Critério mostra o estado que as verificações lhe dão", () => {
  assert.deepEqual(textos({ tipo: "Criterio", estado: { estado: "nao_atende" } }), ["nao atende"]);
  assert.equal(selosDoCartao({ tipo: "Criterio", estado: { estado: "atende" } })[0].tom, "ok");
});

test("a Task mostra o status e o commit curto, com o commit inteiro na dica", () => {
  const selos = selosDoCartao({ tipo: "Task", estado: { status: "concluido", commit: COMMIT } });

  assert.deepEqual(selos.map((selo) => selo.texto), ["concluido", "commit 0123456"]);
  assert.equal(selos[1].dica, COMMIT);
});

test("a Evidence mostra o veredito e a marca da conferência", () => {
  const selos = selosDoCartao({
    tipo: "Evidence",
    estado: { veredito: "rejeitado", conferencia: "desatualizada (mudaram: a.py): o commit mudou" },
    conferencia: { rotulo: "desatualizada (mudaram: a.py)" },
  });

  assert.deepEqual(selos.map((selo) => selo.texto), ["veredito rejeitado", "desatualizada (mudaram: a.py)"]);
  assert.deepEqual(selos.map((selo) => selo.tom), ["alerta", "alerta"]);
  assert.match(selos[1].dica, /o commit mudou/);
});

test("o Achado mostra a gravidade e o estado, e a Question o status", () => {
  assert.deepEqual(textos({ tipo: "Achado", estado: { gravidade: "bloqueante", estado: "aberto" } }), ["bloqueante", "aberto"]);
  assert.deepEqual(textos({ tipo: "Question", estado: { status: "aberta" } }), ["aberta"]);
});

test("o nó sem estado cai no status das propriedades, e o tipo sem estado não mostra selo", () => {
  assert.deepEqual(textos({ tipo: "Task", estado: {}, propriedades: { status: "pendente" } }), ["pendente"]);
  assert.deepEqual(textos({ tipo: "Decision", estado: {}, propriedades: {} }), []);
});

test("o nó legado leva o selo de legado, com a explicação na dica", () => {
  const selos = selosDoCartao({ tipo: "Sessao", legado: true, estado: { status: "concluida" } });

  assert.deepEqual(selos.map((selo) => selo.texto), ["concluida", "legado"]);
  assert.match(selos[1].dica, /Setor/);
});
