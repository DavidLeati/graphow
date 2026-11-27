/**
 * Configurações, aberta como aba no centro: o modo de cada Projeto.
 *
 * Cada Projeto mostra o modo que vale (`supervisionado` ou `autonomo`), de onde
 * ele veio e os Goals abertos com o modo que o laço gravou em cada um, só para
 * leitura. Escolher o outro cartão grava `Projeto.modo` na hora, com a
 * identidade do servidor, sempre a do humano. A regra do modo é do servidor: a
 * tela só lê e escreve pela API.
 */
import { api } from "./api.js";
import { escapeHtml } from "./dom.js";
import { icone } from "./icones.js";
import { avisar } from "./modais.js";
import { corpoDoModo, mensagemDeRecusa } from "./configuracoes_modelo.js";
import { htmlDosProjetos } from "./configuracoes_html.js";

/** A foto do que a tela mostra, sem o número do log: só muda quando algo visível muda. */
function fotografar(partes) {
  return JSON.stringify(partes, (chave, valor) => (chave === "versao_log" ? undefined : valor));
}

export class ConfiguracoesView {
  constructor(raiz, { state, indice, acoes }) {
    this.raiz = raiz;
    this.state = state;
    this.indice = indice;
    this.acoes = acoes;
    this.projetos = null;
    this.erro = null;
    this.gravando = false;
    this.pedido = 0;
    this.foto = "";
    this.montar();
    this.raiz.addEventListener("click", (evento) => this.aoClicar(evento));
  }

  montar() {
    this.raiz.innerHTML = `
      <div class="ferramenta mod-configuracoes">
        <div class="ferramenta-cabecalho">
          <h2>${icone("settings", { tamanho: 18 })} Configurações</h2>
          <p class="texto-fraco">O modo de cada Projeto. O <code>graphow orquestrar</code> o usa quando a chamada não traz <code>--modo</code>. Um Projeto que ainda não tem modo vale pela conversão da governança antiga, ou <code>supervisionado</code> sem ela.</p>
        </div>
        <div data-corpo></div>
      </div>`;
    this.corpo = this.raiz.querySelector("[data-corpo]");
    this.render();
  }

  aoClicar(evento) {
    const cartao = evento.target.closest("[data-modo]");
    if (cartao && cartao.getAttribute("aria-checked") !== "true") this.gravar(cartao.dataset.projeto, cartao.dataset.modo);
    const alvo = evento.target.closest("[data-ir]");
    if (alvo) this.acoes.mostrarNoCanvas(alvo.dataset.ir, this.indice.no(alvo.dataset.ir));
  }

  /** Abre a aba: relê tudo, porque outro autor pode ter mexido nos Projetos desde a última visita. */
  abrir() {
    return this.atualizar();
  }

  /** Relê os Projetos. A resposta de um pedido velho é descartada. */
  async atualizar() {
    const pedido = ++this.pedido;
    const resposta = await api.modos(this.state.currentBranch);
    if (pedido !== this.pedido) return;
    this.erro = resposta.sucesso === false ? mensagemDeRecusa(resposta) : null;
    if (!this.erro) this.projetos = resposta.projetos;
    const foto = fotografar([this.projetos, this.erro, this.gravando]);
    if (foto === this.foto) return;
    this.foto = foto;
    this.render();
  }

  render() {
    if (this.erro && !this.projetos) {
      this.corpo.innerHTML = `<div class="chamada mod-alerta">${icone("alert-triangle", { tamanho: 14 })}<span>${escapeHtml(this.erro)}</span></div>`;
      return;
    }
    this.corpo.innerHTML = this.projetos ? htmlDosProjetos(this.projetos, this.gravando) : `<div class="painel-vazio"><span>Lendo os Projetos…</span></div>`;
  }

  /** Grava o modo do Projeto e relê: o que a tela mostra depois é o que o servidor confirmou. */
  async gravar(idProjeto, modo) {
    if (this.gravando) return false;
    this.gravando = true;
    this.render();
    const recibo = await api.gravarModoDoProjeto(idProjeto, { ...corpoDoModo(modo), ramo_id: this.state.currentBranch });
    this.gravando = false;
    const gravou = recibo.sucesso !== false;
    avisar(gravou ? "Modo gravado." : `Não foi possível gravar: ${mensagemDeRecusa(recibo)}`, gravou ? "sucesso" : "erro");
    this.foto = "";
    await this.atualizar();
    return gravou;
  }
}
