// Teste do menu de criação (T4k2): só os tipos que /api/ontologia publica como escrita, e o pai de cada um.
// Rodado por `node --test`; tests/web/test_javascript.py o chama pela suíte do pytest.

import { test } from "node:test";
import assert from "node:assert/strict";

import {
  definirVocabulario, descricaoDoLegado, ehTipoLegado, paisDoNovoNo, tiposDaEscrita, tiposDeTrabalho,
} from "../../../src/graphow/web/static/js/ontologia_ui.js";

const LEGADOS = ["Setor", "Note", "Constraint", "Run", "Governanca"];

// O que /api/ontologia publica: os tipos da escrita, os legados à parte, e os pares de contem e produz.
const PUBLICADO = {
  tipos_no: ["Projeto", "Goal", "Sessao", "Criterio", "Task", "Question", "Decision", "Evidence", "Achado", "Artifact", "Aprendizado"],
  tipos_legados: LEGADOS,
  arestas: {
    contem: [["Projeto", "Goal"], ["Projeto", "Sessao"], ["Setor", "Sessao"], ["Goal", "Criterio"], ["Goal", "Task"], ["Goal", "Decision"], ["Goal", "Evidence"]],
    produz: [["Sessao", "Aprendizado"], ["Sessao", "Evidence"], ["Sessao", "Decision"]],
  },
  status: {},
};

test("antes de /api/ontologia responder, o menu já não oferece Setor, Constraint, Run nem Note", () => {
  const oferecidos = tiposDeTrabalho();

  for (const legado of LEGADOS) assert.equal(oferecidos.includes(legado), false, legado);
  assert.ok(oferecidos.includes("Task") && oferecidos.includes("Goal") && oferecidos.includes("Criterio"));
});

test("depois dela, o menu oferece só o que a escrita aceita, sem os contêineres", () => {
  definirVocabulario(PUBLICADO);

  assert.deepEqual(tiposDeTrabalho(), ["Goal", "Criterio", "Task", "Question", "Decision", "Evidence", "Achado", "Artifact", "Aprendizado"]);
  assert.equal(tiposDaEscrita().includes("Projeto"), true);
  for (const legado of LEGADOS) assert.equal(tiposDaEscrita().includes(legado), false, legado);
});

test("o pai do nó novo sai das arestas publicadas: o livro-razão pende do Goal e o aprendizado, da Sessão", () => {
  definirVocabulario(PUBLICADO);

  assert.deepEqual(paisDoNovoNo("Task"), { aresta: "contem", tiposDoPai: ["Goal"] });
  assert.deepEqual(paisDoNovoNo("Goal"), { aresta: "contem", tiposDoPai: ["Projeto"] });
  assert.deepEqual(paisDoNovoNo("Aprendizado"), { aresta: "produz", tiposDoPai: ["Sessao"] });
  // O Setor também contém a Sessão nas arestas publicadas, mas é legado: não vira pai de nó novo.
  assert.deepEqual(paisDoNovoNo("Sessao"), { aresta: "contem", tiposDoPai: ["Projeto"] });
  assert.equal(paisDoNovoNo("Projeto"), null);
});

test("o nó legado leva a marca de legado, e o do livro-razão não", () => {
  definirVocabulario(PUBLICADO);

  assert.equal(ehTipoLegado("Run"), true);
  assert.equal(ehTipoLegado("Task"), false);
  assert.match(descricaoDoLegado({ tipo: "Note" }), /tipo legado/);
  assert.match(descricaoDoLegado({ tipo: "Sessao", legado: true }), /Setor/);
  assert.equal(descricaoDoLegado({ tipo: "Task", legado: false }), "");
});
