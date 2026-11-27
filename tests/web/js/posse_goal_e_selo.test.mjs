// Testes do status do Goal (vocabulário, menu e seletor do inspetor), do Goal com listas antigas e
// da Question respondida e do Aprendizado promovido lidos de banco antigo, sem selo nem posse
// (saíram na T4j2), rodados por `node --test`. tests/web/test_javascript.py os chama pela suíte do pytest. Sem DOM:
// as vistas recebem uma raiz de mentira, que só guarda o `innerHTML`.

import { test } from "node:test";
import assert from "node:assert/strict";

import { InspectorView } from "../../../src/graphow/web/static/js/inspector_view.js";
import { LeituraDaQuestaoView } from "../../../src/graphow/web/static/js/leitura_questao_view.js";
import { MemoriaView } from "../../../src/graphow/web/static/js/memoria_view.js";
import { itensDoMenuDoNo } from "../../../src/graphow/web/static/js/menus_do_grafo.js";
import { definirVocabulario, statusDoTipo } from "../../../src/graphow/web/static/js/ontologia_ui.js";

function raizDeMentira() {
  return { innerHTML: "", addEventListener() {}, querySelector: () => null, querySelectorAll: () => [] };
}

function estado(sobrescrever = {}) {
  return { nodes: new Map(), edges: new Map(), isTimeTraveling: false, currentBranch: "main", ...sobrescrever };
}

const INDICE = { conteineres: new Map(), no: () => null, ancestrais: () => [], info: new Map() };

test("o vocabulario de status do Goal vem de /api/ontologia e o menu o oferece", () => {
  definirVocabulario({
    arestas: { contem: [] },
    status: { Goal: ["pendente", "em_andamento", "concluido"], Task: ["pendente"] },
  });
  assert.deepEqual(statusDoTipo("Goal"), ["pendente", "em_andamento", "concluido"]);
  const goal = { id: "goal-1", tipo: "Goal", rotulo: "Meta", propriedades: { status: "pendente" } };
  const menu = itensDoMenuDoNo({ state: estado(), marcadores: { contem: () => false }, indice: { escopoDe: () => null } }, goal);
  const mudar = menu.find((item) => item?.rotulo === "Mudar status");
  assert.deepEqual(mudar.submenu.map((item) => item.rotulo), ["pendente", "em andamento", "concluido"]);
  assert.equal(mudar.submenu[0].marcado, true);
});

test("o Goal ganha o seletor de status no topo do inspetor e a linha some da tabela de propriedades", () => {
  const inspetor = new InspectorView(raizDeMentira(), { state: estado(), indice: INDICE, acoes: { ehMarcador: () => false } });
  const goal = { id: "goal-1", tipo: "Goal", rotulo: "Meta", propriedades: { status: "em_andamento", descricao: "x" } };
  inspetor.renderNo(goal);
  const html = inspetor.raiz.innerHTML;
  assert.match(html, /<select class="seletor mod-status[^>]*data-prop="status"/);
  assert.match(html, /<option value="concluido"/);
  assert.equal((html.match(/data-chave="status"/g) || []).length, 0);
});

test("o Goal com planos e respostas_de_desvio renderiza as duas listas como propriedades comuns, sem bloco de escopo", () => {
  const inspetor = new InspectorView(raizDeMentira(), { state: estado(), indice: INDICE, acoes: { ehMarcador: () => false } });
  const goal = {
    id: "goal-legado",
    tipo: "Goal",
    rotulo: "Meta antiga",
    propriedades: {
      status: "concluido",
      planos: [{ versao: 1, seq: 10, aprovado_por: "david", papel: "humano" }],
      respostas_de_desvio: [{ seq: 12, respondido_por: "david", papel: "humano", raiz: null, resposta: "seguir" }],
    },
  };
  inspetor.renderNo(goal);
  const html = inspetor.raiz.innerHTML;
  assert.doesNotMatch(html, /data-bloco="escopo"/);
  assert.match(html, /data-chave="planos"/);
  assert.match(html, /data-chave="respostas_de_desvio"/);
});

test("a memoria diz em texto quem promoveu o aprendizado, sem o selo do arbitro", () => {
  const memoria = new MemoriaView(raizDeMentira(), { state: estado(), indice: INDICE, acoes: {} });
  const item = {
    id: "apr-1", afirmacao: "A", como_aplicar: "", alcances: ["proj-1"], origens: [], contradicoes: [], substituto: null,
    valido_ate: "", promovido: true, vigente: true, autor: "executor", papel: "executor", seq_criacao: 3,
    promovido_por: "arbitro-1", promovido_por_papel: "arbitro",
  };
  assert.match(memoria.montarAprendizado(item), /promovido por arbitro-1 \(arbitro\)/);
  assert.doesNotMatch(memoria.montarAprendizado(item), /selo-arbitro/);
  assert.match(memoria.montarAprendizado({ ...item, promovido_por_papel: "humano" }), /promovido por arbitro-1 \(humano\)/);
  assert.doesNotMatch(memoria.montarAprendizado({ ...item, promovido_por: undefined, promovido_por_papel: undefined }), /promovido (por|\()/);
});

test("a Question respondida por um papel antigo e o Aprendizado promovido por ele nao levam selo nem rotulo de arbitro", () => {
  const inspetor = new InspectorView(raizDeMentira(), { state: estado(), indice: INDICE, acoes: {} });
  const respondida = {
    id: "q-1", tipo: "Question", rotulo: "Q",
    propriedades: { status: "respondida", resposta: "sim", respondida_por: "arbitro-1", respondida_por_papel: "arbitro" },
  };
  const bloco = inspetor.montarBlocoDaQuestao(respondida, "");
  assert.doesNotMatch(bloco, /selo-arbitro|pelo árbitro|Resposta do árbitro|Resposta humana/);
  assert.match(bloco, /Resposta/);

  const promovido = { id: "apr-1", tipo: "Aprendizado", rotulo: "A", propriedades: { promovido_por: "arbitro-1", promovido_por_papel: "arbitro" } };
  assert.doesNotMatch(inspetor.montarBlocoDoAprendizado(promovido, ""), /selo-arbitro|pelo árbitro/);

  const leitura = new LeituraDaQuestaoView(raizDeMentira(), { state: estado(), indice: INDICE, acoes: {}, aoCarregar: null });
  leitura.montar(respondida);
  assert.doesNotMatch(leitura.raiz.innerHTML, /selo-arbitro|pelo árbitro|Resposta do árbitro|Resposta humana/);
  assert.match(leitura.raiz.innerHTML, /Resposta/);
});

test("o inspetor da Task nao oferece mais liberar posse, mesmo com lock_ativo no no", () => {
  const inspetor = new InspectorView(raizDeMentira(), { state: estado(), indice: INDICE, acoes: {} });
  const presa = { id: "task-1", tipo: "Task", rotulo: "T", lock_ativo: "agente-x", propriedades: {} };
  assert.doesNotMatch(inspetor.montarAlertas(presa), /liberar-posse|Liberar posse|Em posse de/);
  const menu = itensDoMenuDoNo({ state: estado(), marcadores: { contem: () => false }, indice: { escopoDe: () => null } }, presa);
  assert.equal(menu.some((item) => /Liberar posse/.test(item?.rotulo || "")), false);
});
