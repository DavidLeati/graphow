"""Anonimizacao do log real e geracao do recorte de compatibilidade em `tests/compat/dados`.

Adaptado de `avaliacao/anonimizacao_log.py` e `avaliacao/gerar_corpus_escopo.py`
para cobrir o log inteiro com a lista branca minima exigida pela leitura de
compatibilidade:
- Categoricas (identificador em minusculas ate 40 caracteres): `status`, `veredito`,
  `acao`, `tipo`, `modelo`, `trilha`, `entrega`, `cadencia`, `nivel_autonomia`,
  `preset`, `papel_de_quem_abriu`, `respondida_por_papel`, `promovido_por_papel`,
  `alcance`.
- Estruturadas sem autor: `governanca` (apenas `preset`) e `planos` (apenas
  `versao`, `seq` e `papel` por entrada, sem `aprovado_por`).
- Autores trocados por `humano-N`, `agente-N` ou `sistema`: `assumida_por`,
  `posse_retomada_de`, `aberta_por`, `respondida_por`, `promovido_por`.
- Referencias trocadas pelo id anonimizado: `corrige`, `id_alvo`, `substitui`.
- Contagens/presenca (nunca o conteudo): `criterio_pronto`, `criterios`,
  `criterios_aceite`, `fora_do_escopo`, `em_aberto`, `arquivos_alvo`, `arquivos`,
  `descricao`, `motivo`, `decisao`, `pergunta`, `resposta`, `como_aplicar`.
"""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Mapping, Sequence
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import sqlite3
from typing import Any

from graphow.core.events import EventoLog, TipoEvento
from graphow.core.models import GrafoEstado
from graphow.core.ontologia import VERSAO_ONTOLOGIA_DESCONHECIDA
from graphow.core.types import OrigemEvento, PapelAutor, TipoNo
from graphow.projection.acumulador import AcumuladorProjecao
from graphow.projection.graph_view import GrafoView
from tests.compat.recorte import (
    CAMPOS_DE_REFERENCIA,
    EventoBruto,
    Recorte,
    amostrar_runs,
    calcular_recorte,
    eventos_brutos,
    id_do_run,
    levantar_historia,
)

SAL: str = "graphow-corpus-escopo-v1"
PREFIXO_POR_TIPO: dict[str, str] = {
    "Task": "task",
    "Goal": "goal",
    "Decision": "dec",
    "Evidence": "evid",
    "Question": "quest",
    "Constraint": "restr",
    "Artifact": "art",
    "Sessao": "sess",
    "Run": "run",
    "Setor": "setor",
    "Projeto": "proj",
    "Note": "nota",
    "Aprendizado": "apr",
    "Governanca": "gov",
    "Criterio": "crit",
    "Achado": "ach",
}
CATEGORICAS: frozenset[str] = frozenset({
    "status",
    "veredito",
    "acao",
    "tipo",
    "modelo",
    "trilha",
    "entrega",
    "cadencia",
    "nivel_autonomia",
    "preset",
    "papel_de_quem_abriu",
    "respondida_por_papel",
    "promovido_por_papel",
    "alcance",
})
AUTORES: frozenset[str] = frozenset({
    "assumida_por",
    "posse_retomada_de",
    "aberta_por",
    "respondida_por",
    "promovido_por",
})
CONTAGENS: frozenset[str] = frozenset({
    "criterio_pronto",
    "criterios",
    "criterios_aceite",
    "fora_do_escopo",
    "em_aberto",
    "arquivos_alvo",
    "arquivos",
    "descricao",
    "motivo",
    "decisao",
    "pergunta",
    "resposta",
    "como_aplicar",
})
ESTRUTURADAS: frozenset[str] = frozenset({"governanca", "planos"})
IDENTIFICADOR: re.Pattern[str] = re.compile(r"^[a-z][a-z0-9_]{0,39}$")
TAMANHO_INICIAL_DO_HASH: int = 6
LIMITE_COMPRIMIDO_BYTES: int = 1_048_576
COLUNAS: str = (
    "id, seq, timestamp_utc, autor, papel, origem, tipo_evento, payload_json, versao_ontologia"
)


class Pseudonimos:
    """Troca ids por prefixo e hash estavel, alongando o hash se dois ids colidirem."""

    def __init__(self) -> None:
        self._por_original: dict[str, str] = {}
        self._por_pseudonimo: dict[str, str] = {}

    def atribuir(self, original: str, prefixo: str) -> str:
        """Pseudonimo do id, o mesmo em toda chamada com o mesmo original."""
        if original in self._por_original:
            return self._por_original[original]
        digest = hashlib.sha256(f"{SAL}:{original}".encode("utf-8")).hexdigest()
        tamanho = TAMANHO_INICIAL_DO_HASH
        while self._por_pseudonimo.get(f"{prefixo}-{digest[:tamanho]}", original) != original:
            tamanho += 2
        pseudonimo = f"{prefixo}-{digest[:tamanho]}"
        self._por_original[original] = pseudonimo
        self._por_pseudonimo[pseudonimo] = original
        return pseudonimo


class RotulosDeAutor:
    """`humano-N`, `agente-N` ou `sistema`, na ordem em que cada autor aparece."""

    def __init__(self, papeis_por_autor: Mapping[str, set[str]]) -> None:
        self._papeis = papeis_por_autor
        self._rotulos: dict[str, str] = {}
        self._contagem: dict[str, int] = {}

    def de(self, autor: str) -> str:
        """Rotulo anonimo do autor, sem nada do nome original."""
        if autor not in self._rotulos:
            self._rotulos[autor] = self._novo(self._categoria(autor))
        return self._rotulos[autor]

    def _categoria(self, autor: str) -> str:
        """Humano so se o autor nunca agiu noutro papel; sistema so se agiu apenas como tal."""
        papeis = self._papeis.get(autor, set())
        if papeis == {"humano"}:
            return "humano"
        return "sistema" if papeis == {"sistema"} else "agente"

    def _novo(self, categoria: str) -> str:
        """Proximo rotulo da categoria; o sistema e um so."""
        if categoria == "sistema":
            return categoria
        self._contagem[categoria] = self._contagem.get(categoria, 0) + 1
        return f"{categoria}-{self._contagem[categoria]}"


def papeis_por_autor(linhas: Sequence[Mapping[str, Any]]) -> dict[str, set[str]]:
    """Papeis com que cada autor escreveu no log inteiro."""
    papeis: dict[str, set[str]] = {}
    for linha in linhas:
        papeis.setdefault(str(linha["autor"]), set()).add(str(linha["papel"]))
    return papeis


class Anonimizador:
    """Converte evento a evento, mantendo os mesmos pseudonimos de ponta a ponta."""

    def __init__(self, recorte: Recorte, autores: RotulosDeAutor) -> None:
        self._recorte = recorte
        self._autores = autores
        self._ids: dict[str, str] = {}
        pseudonimos = Pseudonimos()
        for id_no in sorted(recorte.nos):
            self._ids[id_no] = pseudonimos.atribuir(id_no, PREFIXO_POR_TIPO.get(recorte.nos[id_no], "no"))
        for id_aresta in sorted(recorte.arestas):
            self._ids[id_aresta] = pseudonimos.atribuir(id_aresta, "aresta")

    def converter(self, linha: Mapping[str, Any], bruto: EventoBruto) -> dict[str, Any] | None:
        """Evento anonimizado, ou None quando ele fica fora do recorte ou nada guarda."""
        payload = self._payload(bruto)
        if payload is None:
            return None
        versao = linha.get("versao_ontologia")
        return {
            "id": f"ev-{bruto.seq}",
            "seq": bruto.seq,
            "timestamp_utc": str(linha["timestamp_utc"]),
            "autor": self._autores.de(str(linha["autor"])),
            "papel": str(linha["papel"]),
            "origem": str(linha["origem"]),
            "tipo_evento": bruto.tipo_evento,
            "payload": payload,
            "versao_ontologia": str(versao) if versao not in (None, "") else VERSAO_ONTOLOGIA_DESCONHECIDA,
        }

    def _payload(self, bruto: EventoBruto) -> dict[str, Any] | None:
        """Payload anonimizado do evento, escolhido pelo tipo."""
        if bruto.tipo_evento.startswith("execucao_"):
            return self._payload_de_execucao(bruto)
        carga = bruto.payload
        if bruto.tipo_evento.startswith("aresta_"):
            return self._payload_de_aresta(bruto.tipo_evento, carga)
        if str(carga.get("id")) not in self._recorte.nos:
            return None
        if bruto.tipo_evento == "no_removido":
            return {"id": self._ids[str(carga["id"])]}
        return self._payload_de_no(bruto.tipo_evento, carga)

    def _payload_de_no(self, tipo_evento: str, carga: Mapping[str, Any]) -> dict[str, Any] | None:
        """Criacao ou atualizacao de no: so as propriedades da lista branca."""
        id_no = str(carga["id"])
        propriedades = self.propriedades(carga.get("propriedades") or {})
        removidas = self.nomes_removidos(carga.get("propriedades_removidas") or ())
        if tipo_evento == "no_criado":
            return {"id": self._ids[id_no], "tipo": carga["tipo"], "propriedades": propriedades}
        if not propriedades and not removidas:
            return None
        saida: dict[str, Any] = {"id": self._ids[id_no], "propriedades": propriedades}
        if removidas:
            saida["propriedades_removidas"] = removidas
        return saida

    def _payload_de_aresta(self, tipo_evento: str, carga: Mapping[str, Any]) -> dict[str, Any] | None:
        """Aresta so entra se foi escolhida no recorte, o que garante as duas pontas."""
        id_aresta = str(carga["id"])
        if id_aresta not in self._recorte.arestas:
            return None
        if tipo_evento == "aresta_removida":
            return {"id": self._ids[id_aresta]}
        return {
            "id": self._ids[id_aresta],
            "origem_id": self._ids[str(carga["origem_id"])],
            "destino_id": self._ids[str(carga["destino_id"])],
            "tipo": carga["tipo"],
        }

    def _payload_de_execucao(self, bruto: EventoBruto) -> dict[str, Any] | None:
        """Do Run ficam o id e a sessao; o resto do payload e texto do harness."""
        id_run = id_do_run(bruto)
        if id_run not in self._recorte.nos:
            return None
        saida = {"id": self._ids[id_run]}
        sessao = str(bruto.payload.get("id_sessao") or "")
        if sessao in self._recorte.nos:
            saida["id_sessao"] = self._ids[sessao]
        return saida

    def propriedades(self, propriedades: Mapping[str, Any]) -> dict[str, Any]:
        """Aplica a lista branca as propriedades de um no."""
        saida: dict[str, Any] = {}
        for chave, valor in propriedades.items():
            saida.update(self._valor(str(chave), valor))
        return saida

    def _valor(self, chave: str, valor: Any) -> dict[str, Any]:
        """Uma propriedade convertida, ou vazio se ela nao pode sair do banco."""
        if chave in CONTAGENS:
            return _contagem(chave, valor)
        if valor is None and (chave in CATEGORICAS or chave in AUTORES or chave in CAMPOS_DE_REFERENCIA):
            return {chave: None}
        if chave in CATEGORICAS:
            return {chave: valor} if isinstance(valor, str) and IDENTIFICADOR.match(valor) else {}
        if chave in AUTORES:
            return {chave: self._autores.de(valor)} if isinstance(valor, str) else {}
        if chave in CAMPOS_DE_REFERENCIA:
            return {chave: self._ids[valor]} if isinstance(valor, str) and valor in self._ids else {}
        if chave == "governanca":
            return _governanca_limpa(valor)
        if chave == "planos":
            return _planos_limpos(valor)
        return {}

    def nomes_removidos(self, chaves: Sequence[str]) -> list[str]:
        """Nomes de propriedade removida conhecidos pela lista branca."""
        nomes: list[str] = []
        for chave in map(str, chaves):
            nomes += _nomes_gravados(chave)
        return nomes


def _governanca_limpa(valor: Any) -> dict[str, Any]:
    """Da propriedade `governanca`, sobrevive apenas o `preset` categorico."""
    if not isinstance(valor, Mapping):
        return {}
    preset = valor.get("preset")
    if isinstance(preset, str) and IDENTIFICADOR.match(preset):
        return {"governanca": {"preset": preset}}
    return {}


def _planos_limpos(valor: Any) -> dict[str, Any]:
    """Das versoes em `planos`, sobrevivem `versao`, `seq` e `papel` (sem autor)."""
    if not isinstance(valor, Sequence) or isinstance(valor, (str, bytes)):
        return {}
    entradas: list[dict[str, Any]] = []
    for item in valor:
        if not isinstance(item, Mapping):
            continue
        entrada: dict[str, Any] = {}
        if isinstance(item.get("versao"), int) and not isinstance(item.get("versao"), bool):
            entrada["versao"] = item["versao"]
        if isinstance(item.get("seq"), int) and not isinstance(item.get("seq"), bool):
            entrada["seq"] = item["seq"]
        papel = item.get("papel")
        if isinstance(papel, str) and IDENTIFICADOR.match(papel):
            entrada["papel"] = papel
        if entrada:
            entradas.append(entrada)
    return {"planos": entradas} if entradas else {}


def _nomes_gravados(chave: str) -> list[str]:
    """Como a propriedade de origem aparece no recorte: contagem vira dois nomes."""
    if chave in CONTAGENS:
        return [f"n_{chave}", f"tem_{chave}"]
    if chave in CATEGORICAS or chave in AUTORES or chave in CAMPOS_DE_REFERENCIA or chave in ESTRUTURADAS:
        return [chave]
    return []


def _contagem(chave: str, valor: Any) -> dict[str, Any]:
    """Tamanho da lista ou do mapa; presenca do texto. Nunca o conteudo."""
    if isinstance(valor, (list, tuple, dict)):
        return {f"n_{chave}": len(valor)}
    if isinstance(valor, str) and valor.strip():
        return {f"tem_{chave}": True}
    return {}


def anonimizar_eventos(
    linhas: Sequence[Mapping[str, Any]],
    *,
    runs_mantidos: frozenset[str] | None = None,
) -> list[dict[str, Any]]:
    """Anonimiza o log inteiro (ou com Runs amostrados) na ordem de `seq`."""
    eventos, _ = _anonimizar_com_recorte(linhas, runs_mantidos=runs_mantidos)
    return eventos


def _anonimizar_com_recorte(
    linhas: Sequence[Mapping[str, Any]],
    *,
    runs_mantidos: frozenset[str] | None = None,
) -> tuple[list[dict[str, Any]], Recorte]:
    """Executa o recorte e a anonimizacao, devolvendo eventos e metadados do recorte."""
    ordenadas = sorted(linhas, key=lambda linha: int(linha["seq"]))
    brutos = eventos_brutos(ordenadas)
    historia = levantar_historia(brutos)
    recorte = calcular_recorte(historia, runs_mantidos=runs_mantidos)
    anonimizador = Anonimizador(recorte, RotulosDeAutor(papeis_por_autor(ordenadas)))
    convertidos = (anonimizador.converter(linha, bruto) for linha, bruto in zip(ordenadas, brutos))
    return [evento for evento in convertidos if evento is not None], recorte


def validar_caminho_leitura(caminho_banco: Path) -> Path:
    """Recusa caminhos dentro de `AppData\\Local\\graphow` para proteger o banco real."""
    for candidato in (caminho_banco, caminho_banco.resolve()):
        partes = tuple(parte.lower() for parte in candidato.parts)
        for i in range(len(partes) - 2):
            if partes[i : i + 3] == ("appdata", "local", "graphow"):
                raise ValueError(f"Caminho recusado (dentro de AppData\\Local\\graphow): {candidato}")
    return caminho_banco.resolve()


def ler_linhas(caminho_banco: Path) -> list[dict[str, Any]]:
    """Le o ramo principal do banco em modo somente leitura (`mode=ro`)."""
    caminho = validar_caminho_leitura(caminho_banco)
    conexao = sqlite3.connect(f"{caminho.as_uri()}?mode=ro", uri=True)
    try:
        cursor = conexao.execute(f"SELECT {COLUNAS} FROM eventos WHERE ramo_id = 'main' ORDER BY seq")
        nomes = [coluna[0] for coluna in cursor.description]
        return [dict(zip(nomes, linha)) for linha in cursor.fetchall()]
    finally:
        conexao.close()


def _comprimir_jsonl(eventos: Sequence[dict[str, Any]]) -> bytes:
    """Serializa os eventos em JSONL comprimido com gzip de forma deterministica."""
    linhas = (json.dumps(evento, sort_keys=True, separators=(",", ":")) for evento in eventos)
    conteudo = ("\n".join(linhas) + "\n").encode("utf-8") if eventos else b""
    buffer = io.BytesIO()
    with gzip.GzipFile(fileobj=buffer, mode="wb", mtime=0, filename="") as comprimido:
        comprimido.write(conteudo)
    return buffer.getvalue()


def _para_evento_log(registro: Mapping[str, Any]) -> EventoLog:
    """Converte registro anonimizado em EventoLog para montar o manifesto."""
    return EventoLog(
        id=str(registro["id"]),
        seq=int(registro["seq"]),
        timestamp_utc=str(registro["timestamp_utc"]),
        autor=str(registro["autor"]),
        papel=PapelAutor(str(registro["papel"])),
        origem=OrigemEvento(str(registro["origem"])),
        tipo_evento=TipoEvento(str(registro["tipo_evento"])),
        payload=dict(registro["payload"]),
        ramo_id="main",
        versao_ontologia=str(registro["versao_ontologia"]),
    )


def montar_manifesto(
    eventos: Sequence[dict[str, Any]],
    recorte: Recorte,
    total_eventos_origem: int,
) -> dict[str, Any]:
    """Projeta os eventos anonimizados em memoria e monta as contagens do manifesto."""
    acumulador = AcumuladorProjecao(GrafoEstado())
    acumulador.aplicar_todos([_para_evento_log(item) for item in eventos])
    view = GrafoView(acumulador.congelar())
    nos = view.listar_todos_os_nos()
    estado = view.estado
    goals_info = []
    for goal in sorted((n for n in nos if n.tipo == TipoNo.GOAL), key=lambda n: n.id):
        resumo = view.obter_resumo(goal.id)
        tarefas_por_status = dict(sorted(resumo.tarefas_por_status.items())) if resumo else {}
        goals_info.append(
            {
                "id": goal.id,
                "status": goal.propriedades.get("status"),
                "tarefas_por_status": tarefas_por_status,
            }
        )
    return {
        "ramo_id": "main",
        "runs_amostrados": recorte.runs_mantidos < recorte.runs_total,
        "runs_total": recorte.runs_total,
        "runs_no_recorte": recorte.runs_mantidos,
        "total_nos": len(nos),
        "total_arestas": len(estado.arestas),
        "total_eventos_origem": total_eventos_origem,
        "total_eventos_recorte": len(eventos),
        "nos_por_tipo": dict(sorted(Counter(n.tipo.value for n in nos).items())),
        "arestas_por_tipo": dict(sorted(Counter(a.tipo.value for a in estado.arestas.values()).items())),
        "nos_por_papel": dict(sorted(Counter(str(n.proveniencia.papel) for n in nos).items())),
        "eventos_por_tipo_recorte": dict(sorted(Counter(str(e["tipo_evento"]) for e in eventos).items())),
        "eventos_por_papel_recorte": dict(sorted(Counter(str(e["papel"]) for e in eventos).items())),
        "eventos_por_origem_recorte": dict(sorted(Counter(str(e["origem"]) for e in eventos).items())),
        "eventos_por_versao_ontologia_recorte": dict(
            sorted(Counter(str(e["versao_ontologia"]) for e in eventos).items())
        ),
        "tipos_no_presentes": sorted({n.tipo.value for n in nos}),
        "tipos_aresta_presentes": sorted({a.tipo.value for a in estado.arestas.values()}),
        "papeis_autor_presentes": sorted({str(e["papel"]) for e in eventos}),
        "origens_evento_presentes": sorted({str(e["origem"]) for e in eventos}),
        "versoes_ontologia_presentes": sorted({str(e["versao_ontologia"]) for e in eventos}),
        "goals": goals_info,
    }


def _ajustar_runs_para_limite(
    linhas: Sequence[Mapping[str, Any]],
    limite_bytes: int,
) -> tuple[list[dict[str, Any]], Recorte, bytes]:
    """Anonimiza tudo; se passar de `limite_bytes`, amostra os Runs ate caber."""
    eventos, recorte = _anonimizar_com_recorte(linhas)
    dados_gz = _comprimir_jsonl(eventos)
    if len(dados_gz) <= limite_bytes or recorte.runs_total == 0:
        return eventos, recorte, dados_gz
    historia = levantar_historia(eventos_brutos(sorted(linhas, key=lambda linha: int(linha["seq"]))))
    meta_runs = max(1, recorte.runs_total // 2)
    while len(dados_gz) > limite_bytes:
        mantidos = amostrar_runs(historia, meta_runs)
        eventos, recorte = _anonimizar_com_recorte(linhas, runs_mantidos=mantidos)
        dados_gz = _comprimir_jsonl(eventos)
        if meta_runs == 0:
            break
        meta_runs = meta_runs // 2
    return eventos, recorte, dados_gz


def gerar_recorte(
    caminho_banco: Path,
    pasta_saida: Path,
    *,
    limite_bytes: int = LIMITE_COMPRIMIDO_BYTES,
) -> tuple[Path, Path, dict[str, Any]]:
    """Le a copia congelada em `mode=ro`, gera o recorte comprimido e o manifesto."""
    linhas = ler_linhas(caminho_banco)
    eventos, recorte, dados_gz = _ajustar_runs_para_limite(linhas, limite_bytes)
    manifesto = montar_manifesto(eventos, recorte, len(linhas))
    pasta_saida.mkdir(parents=True, exist_ok=True)
    arquivo_recorte = pasta_saida / "recorte_do_banco.jsonl.gz"
    arquivo_manifesto = pasta_saida / "manifesto.json"
    arquivo_recorte.write_bytes(dados_gz)
    arquivo_manifesto.write_text(
        json.dumps(manifesto, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return arquivo_recorte, arquivo_manifesto, manifesto


def main(argv: Sequence[str] | None = None) -> int:
    """CLI para gerar `recorte_do_banco.jsonl.gz` e `manifesto.json` a partir de uma copia."""
    analisador = argparse.ArgumentParser(description="Gera recorte anonimizado do banco para testes de compat.")
    analisador.add_argument("banco", type=Path, help="caminho da copia congelada do banco")
    analisador.add_argument("saida", type=Path, help="pasta de destino (ex.: tests/compat/dados)")
    argumentos = analisador.parse_args(argv)
    recorte_path, manifesto_path, manifesto = gerar_recorte(argumentos.banco, argumentos.saida)
    tamanho = recorte_path.stat().st_size
    print(
        f"{manifesto['total_eventos_recorte']} eventos, {tamanho} bytes em {recorte_path}; "
        f"manifesto em {manifesto_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
