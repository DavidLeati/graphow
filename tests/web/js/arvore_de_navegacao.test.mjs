// Teste da árvore de navegação (T4k2): Projeto, Goal e sessão, e a raiz "Legado" com o Setor e o que pende dele.
// Rodado por `node --test`; tests/web/test_javascript.py o chama pela suíte do pytest.
// Sem DOM: o `fetch` devolve a camada de navegação e o conteúdo de um Goal, montados à mão.

import { test } from "node:test";
import assert from "node:assert/strict";

import { escopoRestaurado } from "../../../src/graphow/web/static/js/abas_workspace.js";
import { ESCOPO_DO_LEGADO, IndiceNavegacao } from "../../../src/graphow/web/static/js/indice_navegacao.js";
import { GraphowState } from "../../../src/graphow/web/static/js/state.js";

const contem = (origem, destino) => ({ id: `c-${origem}-${destino}`, origem_id: origem, destino_id: destino, tipo: "contem" });
const no = (id, tipo, extra = {}) => ({ id, tipo, rotulo: id, propriedades: {}, legado: false, ...extra });

// O Projeto do repositório com um Goal e uma sessão com memória; e, sob um Setor dele, a sessão que o hook abria.
const NAVEGACAO = {
  sucesso: true,
  nos: [
    no("proj", "Projeto"),
    no("goal", "Goal"),
    no("sess", "Sessao"),
    no("setor", "Setor", { legado: true }),
    no("sess-antiga", "Sessao", { legado: true }),
  ],
  arestas: [contem("proj", "goal"), contem("proj", "sess"), contem("proj", "setor"), contem("setor", "sess-antiga")],
  recorte: { nos_orfaos: [], legado: { total_do_livro: 3, total_legado: 5 } },
};

function indiceComFetch(respostas, urls = []) {
  globalThis.fetch = async (url) => {
    urls.push(String(url));
    const [, consulta = ""] = String(url).split("?");
    const parametros = new URLSearchParams(consulta);
    const corpo = parametros.get("goal") ? respostas.goal : respostas.navegacao;
    return { ok: true, json: async () => corpo };
  };
  return new IndiceNavegacao({ currentBranch: "main" });
}

test("a navegação pede a camada inteira com o legado, e o Projeto desce por Goal e sessão sem o Setor", async () => {
  const urls = [];
  const indice = indiceComFetch({ navegacao: NAVEGACAO }, urls);
  await indice.carregar();

  assert.match(urls[0], /colapsar=sessao/);
  assert.match(urls[0], /legado=1/);
  assert.deepEqual(indice.raizes, ["proj"]);
  assert.deepEqual(indice.filhos("proj"), ["goal", "sess"]);
});

test("a raiz Legado junta o Setor e o que pende dele, e o colapso por Setor e por sessão segue dentro dela", async () => {
  const indice = indiceComFetch({ navegacao: NAVEGACAO });
  await indice.carregar();

  assert.deepEqual(indice.raizesDoLegado, ["setor"]);
  assert.deepEqual(indice.filhos("setor"), ["sess-antiga"]);
  assert.equal(indice.ehLegado("sess-antiga"), true);
  assert.equal(indice.ehLegado("goal"), false);
  assert.deepEqual(indice.totais, { livro: 3, legado: 5 });
});

test("o escopo de cada contêiner diz o tipo e a marca de legado", async () => {
  const indice = indiceComFetch({ navegacao: NAVEGACAO });
  await indice.carregar();

  assert.deepEqual(indice.escopoDe("goal"), { tipo: "Goal", id: "goal", rotulo: "goal", projetoId: "proj", legado: false });
  assert.equal(indice.escopoDe("sess-antiga").legado, true);
});

test("o conteúdo de um Goal é o livro-razão dele, e o nó sabe a quem pertence pelo goal_id", async () => {
  const urls = [];
  const livro = { sucesso: true, nos: [no("goal", "Goal"), no("task", "Task", { goal_id: "goal" })], arestas: [] };
  const indice = indiceComFetch({ navegacao: NAVEGACAO, goal: livro }, urls);
  await indice.carregar();

  const conteudo = await indice.carregarSessao("goal");

  assert.match(urls.at(-1), /goal=goal/);
  assert.deepEqual(conteudo.map((n) => n.id), ["task"]);
  assert.deepEqual(indice.ancestrais("task").map((n) => n.id), ["proj", "goal"]);
});

test("o canvas pede cada escopo com os parâmetros do servidor: goal, legado, setor e sessão do legado", () => {
  const estado = new GraphowState();
  const parametros = (escopo) => {
    estado.definirEscopo(escopo);
    return estado.parametrosDeEscopo();
  };

  assert.equal(parametros(null), "");
  assert.equal(parametros({ tipo: "Projeto", id: "proj" }), "&projeto=proj");
  assert.equal(parametros({ tipo: "Goal", id: "goal" }), "&goal=goal");
  assert.equal(parametros({ tipo: "Goal", id: "goal-antigo", legado: true }), "&goal=goal-antigo&legado=1");
  assert.equal(parametros(ESCOPO_DO_LEGADO), "&legado=1");
  assert.equal(parametros({ tipo: "Setor", id: "setor", legado: true }), "&setor=setor");
  assert.equal(
    parametros({ tipo: "Sessao", id: "sess-antiga", projetoId: "proj", legado: true }),
    "&sessao=sess-antiga&projeto=proj&legado=1",
  );
});

test("a aba guardada de antes volta no legado: a raiz das sessões do hook e o Setor", () => {
  assert.equal(escopoRestaurado({ tipo: "Ambito", id: "__hook__", ambito: "hook" }), ESCOPO_DO_LEGADO);
  assert.equal(escopoRestaurado({ tipo: "Setor", id: "setor" }).legado, true);
  assert.equal(escopoRestaurado(null), null);
});
