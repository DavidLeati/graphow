/**
 * Índice da camada de navegação: Projeto, Goal e Sessão, e o que cada um contém.
 *
 * O explorador não pode depender do que está no canvas. O canvas é um recorte —
 * aberto num setor, ele não tem os outros setores; colapsado, não tem trabalho
 * nenhum — e uma árvore montada a partir dele sumia com metade do projeto. Por
 * isso o índice pede ao servidor só a camada de navegação (`colapsar=sessao`,
 * poucos KB, já com o agregado de cada subárvore) e busca o conteúdo de um Goal
 * ou de uma sessão apenas quando ele é aberto na árvore.
 *
 * Cada nó chega com a marca `legado`: o que a escrita já não cria (o Setor) ou
 * que pende de um Setor. A árvore o junta numa raiz "Legado", fora dos
 * Projetos; o Projeto que o hook criou é o Projeto do repositório, como os outros.
 */
import { api } from "./api.js";

// A raiz "Legado" não é contêiner do grafo: junta o que pende de um Setor. Aberta,
// ela vira escopo de aba como qualquer outro e pede o canvas com `legado=1`.
export const ESCOPO_DO_LEGADO = Object.freeze({ tipo: "Legado", id: "__legado__", rotulo: "Legado", legado: true });

// Contêineres que guardam trabalho para ser lido na árvore: o que o Goal contém e o que a Sessao produziu.
export const TIPOS_COM_CONTEUDO = Object.freeze(["Goal", "Sessao"]);

export function ehEscopoDoLegado(escopo) {
  return escopo?.id === ESCOPO_DO_LEGADO.id;
}

export class IndiceNavegacao {
  constructor(state) {
    this.state = state;
    this.conteineres = new Map();
    this.filhosDe = new Map();
    this.paiDe = new Map();
    this.raizes = [];
    this.orfaos = [];
    this.totais = { livro: null, legado: 0 };
    this.conteudoDaSessao = new Map();
    this.pedidosDeSessao = new Map();
    this.info = new Map();
    this.carregado = false;
    this.erro = null;
    this.ouvintes = new Set();
  }

  aoMudar(ouvinte) {
    this.ouvintes.add(ouvinte);
    return () => this.ouvintes.delete(ouvinte);
  }

  avisar() {
    for (const ouvinte of this.ouvintes) ouvinte();
  }

  /**
   * Lê o esqueleto do ramo atual. Uma releitura disparada por evento pode
   * voltar depois de uma troca de ramo: a resposta de um pedido velho, ou de
   * outro ramo, é descartada em vez de pintar a árvore com o ramo errado.
   */
  async carregar() {
    const ramo = this.state.currentBranch;
    const pedido = (this.pedido = (this.pedido || 0) + 1);
    const dados = await api.navegacao(ramo);
    if (pedido !== this.pedido || ramo !== this.state.currentBranch) return;
    if (dados.sucesso === false || !Array.isArray(dados.nos)) {
      this.erro = dados.mensagem || "Falha ao ler a camada de navegação";
      this.avisar();
      return;
    }
    this.erro = null;
    this.montarEsqueleto(dados);
    this.carregado = true;
    this.avisar();
  }

  montarEsqueleto(dados) {
    this.conteineres = new Map(dados.nos.map((no) => [no.id, no]));
    this.filhosDe = new Map();
    this.paiDe = new Map();
    for (const aresta of dados.arestas) {
      if (aresta.tipo !== "contem") continue;
      if (!this.filhosDe.has(aresta.origem_id)) this.filhosDe.set(aresta.origem_id, []);
      this.filhosDe.get(aresta.origem_id).push(aresta.destino_id);
      this.paiDe.set(aresta.destino_id, aresta.origem_id);
    }
    this.raizes = dados.nos.filter((no) => !this.paiDe.has(no.id) && !no.legado).map((no) => no.id);
    this.raizesDoLegado = dados.nos
      .filter((no) => no.legado && !this.ehLegado(this.paiDe.get(no.id)))
      .map((no) => no.id);
    this.orfaos = (dados.recorte?.nos_orfaos || []).filter((id) => !this.ehLegado(id));
    const legado = dados.recorte?.legado || {};
    this.totais = { livro: legado.total_do_livro ?? null, legado: legado.total_legado ?? 0 };
    this.registrarNos(dados.nos);
  }

  /** Indica que o nó é legado: o Setor, ou o que pende de um Setor. */
  ehLegado(id) {
    return Boolean(id && (this.conteineres.get(id)?.legado || this.info.get(id)?.legado));
  }

  /** Guarda tipo, rótulo e sessão de nós vistos em qualquer resposta, para rotular ids soltos. */
  registrarNos(nos) {
    for (const no of nos || []) {
      const anterior = this.info.get(no.id) || {};
      this.info.set(no.id, {
        id: no.id,
        tipo: no.tipo ?? anterior.tipo,
        rotulo: no.rotulo ?? anterior.rotulo,
        sessao_id: no.sessao_id ?? anterior.sessao_id ?? null,
        conteiner_id: no.goal_id ?? no.sessao_id ?? anterior.conteiner_id ?? null,
        status: no.propriedades?.status ?? no.status ?? anterior.status ?? null,
        legado: no.legado ?? anterior.legado ?? false,
        estado: no.estado ?? anterior.estado ?? null,
      });
    }
  }

  /** O pedido que traz o conteúdo do contêiner: o livro-razão do Goal, ou o que a Sessao produziu. */
  pedirConteudo(ramo, id) {
    const legado = this.ehLegado(id);
    return this.conteineres.get(id)?.tipo === "Goal" ? api.goal(ramo, id, legado) : api.sessao(ramo, id, legado);
  }

  /** Conteúdo de trabalho de um Goal ou de uma sessão, buscado uma vez e guardado até a próxima escrita. */
  carregarSessao(idConteiner) {
    if (this.conteudoDaSessao.has(idConteiner)) return Promise.resolve(this.conteudoDaSessao.get(idConteiner));
    if (this.pedidosDeSessao.has(idConteiner)) return this.pedidosDeSessao.get(idConteiner);
    const ramo = this.state.currentBranch;
    const pedido = this.pedirConteudo(ramo, idConteiner).then((dados) => {
      this.pedidosDeSessao.delete(idConteiner);
      if (ramo !== this.state.currentBranch) return [];
      const nos = (dados.nos || []).filter((no) => no.id !== idConteiner);
      this.registrarNos(nos);
      this.conteudoDaSessao.set(idConteiner, nos);
      this.avisar();
      return nos;
    });
    this.pedidosDeSessao.set(idConteiner, pedido);
    return pedido;
  }

  sessaoCarregada(idSessao) {
    return this.conteudoDaSessao.get(idSessao) || null;
  }

  /** Relê o esqueleto e as sessões já abertas depois de uma escrita no log. */
  async recarregar(sessoesAbertas = [...this.conteudoDaSessao.keys()]) {
    this.conteudoDaSessao.clear();
    await this.carregar();
    await Promise.all(sessoesAbertas.filter((id) => this.conteineres.has(id)).map((id) => this.carregarSessao(id)));
  }

  /** Troca de ramo: tudo que se sabia pertence ao outro ramo. */
  esquecer() {
    this.pedido = (this.pedido || 0) + 1;
    this.conteudoDaSessao.clear();
    this.pedidosDeSessao.clear();
    this.info.clear();
    this.carregado = false;
  }

  no(id) {
    return this.conteineres.get(id) || this.info.get(id) || null;
  }

  /** Contêineres filhos: o legado só desce pela raiz "Legado" ou de dentro dele, e não sob o Projeto. */
  filhos(id) {
    const filhos = this.filhosDe.get(id) || [];
    return this.ehLegado(id) ? filhos : filhos.filter((filho) => !this.ehLegado(filho));
  }

  /** Cadeia de contêineres da raiz até o que guarda o nó, inclusive ele se for contêiner. */
  ancestrais(id) {
    const cadeia = [];
    let atual = this.conteineres.has(id) ? id : this.info.get(id)?.conteiner_id;
    const vistos = new Set();
    while (atual && !vistos.has(atual)) {
      vistos.add(atual);
      if (this.conteineres.has(atual)) cadeia.unshift(this.conteineres.get(atual));
      atual = this.paiDe.get(atual);
    }
    return cadeia;
  }

  projetoDe(id) {
    return this.ancestrais(id).find((no) => no.tipo === "Projeto") || null;
  }

  /** Escopo de canvas que abre o contêiner dado — a Sessão leva junto o Projeto dela, e o legado leva a marca. */
  escopoDe(id) {
    const no = this.conteineres.get(id);
    if (!no) return null;
    return { tipo: no.tipo, id: no.id, rotulo: no.rotulo, projetoId: this.projetoDe(id)?.id || null, legado: Boolean(no.legado) };
  }

  /** Lista plana de contêineres de um tipo, com o caminho legível para seletores. */
  listar(tipo) {
    return [...this.conteineres.values()]
      .filter((no) => no.tipo === tipo)
      .map((no) => ({ ...no, caminho: this.ancestrais(no.id).map((anc) => anc.rotulo).join(" › ") }));
  }
}
