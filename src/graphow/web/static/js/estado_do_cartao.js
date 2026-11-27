/**
 * O estado que o cartão do nó mostra, por tipo.
 *
 * O servidor diz o estado de cada tipo do livro-razão em `no.estado` (o `estado`
 * do Critério, o `status` e o commit da Task, o veredito e a marca da conferência
 * da Evidence, a gravidade e o `estado` do Achado, o `status` da Question). Aqui
 * cada campo vira um selo com texto e tom; o nó legado leva o selo "legado". Um nó
 * sem `estado` (o estado numa versão antiga do log, ou um tipo que não o tem) cai
 * no status das propriedades, como o cartão fazia.
 */
import { statusDe } from "./leitura_de_fluxo.js";
import { apresentarStatus, descricaoDoLegado, tomDoStatus } from "./ontologia_ui.js";

const TAMANHO_DO_COMMIT = 7;

const TOM_DO_VEREDITO = { aprovado: "ok", rejeitado: "alerta" };
const TOM_DA_GRAVIDADE = { bloqueante: "alerta", acompanhamento: "andamento" };
const TOM_DA_CONFERENCIA = { vigente: "ok", desatualizada: "alerta" };

/** O estado da conferência, a primeira palavra do rótulo (`vigente`, `desatualizada (mudaram: …)`). */
function tomDaConferencia(rotulo) {
  const base = String(rotulo).split(" ")[0].replace(/\W/g, "");
  return TOM_DA_CONFERENCIA[base] || "neutro";
}

const SELOS_POR_CAMPO = {
  status: (valor) => ({ texto: apresentarStatus(valor), tom: tomDoStatus(valor) }),
  estado: (valor) => ({ texto: apresentarStatus(valor), tom: tomDoStatus(valor) }),
  commit: (valor) => ({ texto: `commit ${String(valor).slice(0, TAMANHO_DO_COMMIT)}`, tom: "neutro", dica: valor }),
  veredito: (valor) => ({ texto: `veredito ${valor}`, tom: TOM_DO_VEREDITO[valor] || "neutro" }),
  gravidade: (valor) => ({ texto: valor, tom: TOM_DA_GRAVIDADE[valor] || "neutro", dica: "gravidade" }),
  // O texto é o rótulo curto que o servidor manda em `no.conferencia`; a marca, com o motivo, vai na dica.
  conferencia: (valor, no) => {
    const rotulo = no.conferencia?.rotulo ?? String(valor);
    return { texto: rotulo, tom: tomDaConferencia(rotulo), dica: valor };
  },
};

function selosDoEstado(no, estado) {
  return Object.entries(estado)
    .filter(([campo, valor]) => SELOS_POR_CAMPO[campo] && valor !== "" && valor != null)
    .map(([campo, valor]) => ({ campo, dica: campo, ...SELOS_POR_CAMPO[campo](valor, no) }));
}

function seloDoStatusAntigo(no) {
  const situacao = statusDe(no);
  const tem = no?.propriedades?.status || no?.propriedades?.estado;
  return situacao && tem ? [{ campo: "status", texto: apresentarStatus(situacao), tom: tomDoStatus(situacao), dica: "status" }] : [];
}

/** Os selos do cartão: o estado do tipo (ou o status das propriedades, sem `estado`) e a marca de legado. */
export function selosDoCartao(no) {
  const estado = no?.estado && Object.keys(no.estado).length ? no.estado : null;
  const selos = estado ? selosDoEstado(no, estado) : seloDoStatusAntigo(no);
  const legado = descricaoDoLegado(no);
  return legado ? [...selos, { campo: "legado", texto: "legado", tom: "legado", dica: legado }] : selos;
}
