"""Servidor de Protocolo MCP (Model Context Protocol) para interação com agentes."""

from collections.abc import Callable, Mapping
import sqlite3
from typing import Any

from graphow.context.materializer import MaterializadorContexto
from graphow.core.exceptions import GraphowError
from graphow.kernel.write_kernel import WriteKernel
from graphow.mcp.ferramentas_escalacao import FerramentasEscalacao
from graphow.mcp.ferramentas_do_gerente import FerramentasDoGerente
from graphow.mcp.ferramentas_exclusao import FerramentasExclusao
from graphow.mcp.ferramentas_leitura import FerramentasLeitura
from graphow.mcp.ferramentas_memoria import FerramentasMemoria
from graphow.mcp.ferramentas_navegacao import FerramentasNavegacao
from graphow.mcp.ferramentas_posse import FerramentasPosse
from graphow.mcp.ferramentas_trabalho import FerramentasTrabalho
from graphow.core.governanca import ID_GOVERNANCA_GLOBAL, PoliticaGovernanca
from graphow.mcp.identidade_sessao import (
    RAMO_PADRAO_DA_POLITICA,
    IdentidadeSessaoMCP,
    PoliticaIdentidadeMCP,
    ResolvedorDePolitica,
    resolvedor_do_kernel,
)
from graphow.mcp.submissao import ContextoFerramentaMCP
from graphow.mcp.definicoes_da_memoria import DEFINICOES_DA_MEMORIA
from graphow.mcp.definicoes_do_gerente_e_do_humano import DEFINICOES_DO_GERENTE_E_DO_HUMANO
from graphow.mcp.tool_definitions import DEFINICOES_FERRAMENTAS_MCP
from graphow.mcp.validacao_dos_argumentos import recusa_dos_argumentos

ManipuladorFerramenta = Callable[[Mapping[str, Any]], dict[str, Any]]

# O papel do autor vem da sessão, nunca dos argumentos. Aceitar o campo em silêncio
# faria o agente crer que ele surte efeito; recusá-lo torna a garantia observável.
CAMPO_PAPEL_RECUSADO: str = "papel"

# As oito ferramentas do gerente e do humano e as de registro da memória têm o schema completo, e o servidor confere
# os argumentos contra ele. As antigas, que a T4g2 apaga, seguem lendo só o que esperam.
ESQUEMAS_CONFERIDOS: Mapping[str, Mapping[str, Any]] = {
    definicao["name"]: definicao["inputSchema"] for definicao in (*DEFINICOES_DO_GERENTE_E_DO_HUMANO, *DEFINICOES_DA_MEMORIA)
}


class GraphowMCPServer:
    """Servidor MCP que disponibiliza ferramentas para agentes IA lerem e mutarem o grafo."""

    def __init__(
        self,
        kernel: WriteKernel,
        identidade: IdentidadeSessaoMCP,
        materializador: MaterializadorContexto | None = None,
    ) -> None:
        self._identidade: IdentidadeSessaoMCP = identidade
        self._resolvedor: ResolvedorDePolitica = resolvedor_do_kernel(kernel)
        self._politica: PoliticaIdentidadeMCP = PoliticaIdentidadeMCP(self._resolvedor)
        contexto = ContextoFerramentaMCP(kernel=kernel, identidade=identidade)
        self._manipuladores: dict[str, ManipuladorFerramenta] = self._montar_manipuladores(
            contexto, materializador
        )

    def _montar_manipuladores(
        self,
        contexto: ContextoFerramentaMCP,
        materializador: MaterializadorContexto | None,
    ) -> dict[str, ManipuladorFerramenta]:
        """Agrega os manipuladores de todos os grupos de ferramentas disponíveis."""
        grupos = (
            FerramentasLeitura(contexto, materializador).obter_manipuladores(),
            FerramentasDoGerente(contexto).obter_manipuladores(),
            FerramentasNavegacao(contexto).obter_manipuladores(),
            FerramentasTrabalho(contexto).obter_manipuladores(),
            FerramentasPosse(contexto).obter_manipuladores(),
            FerramentasEscalacao(contexto).obter_manipuladores(),
            FerramentasExclusao(contexto).obter_manipuladores(),
            FerramentasMemoria(contexto).obter_manipuladores(),
        )
        agregado: dict[str, ManipuladorFerramenta] = {}
        for grupo in grupos:
            agregado.update(grupo)
        return agregado

    @property
    def identidade(self) -> IdentidadeSessaoMCP:
        """Identidade imutável sob a qual esta sessão opera."""
        return self._identidade

    def politica_de_abertura(self) -> PoliticaGovernanca:
        """A política global vigente, a única que o aperto de mão conhece: a conexão ainda não tem projeto.

        Um Projeto pode ter a própria; a vista de cada Sessao, Task e Goal diz a efetiva.
        """
        return self._resolvedor(ID_GOVERNANCA_GLOBAL, RAMO_PADRAO_DA_POLITICA)

    def listar_ferramentas(self) -> list[dict[str, Any]]:
        """Retorna os metadados de todas as ferramentas MCP disponíveis."""
        return list(DEFINICOES_FERRAMENTAS_MCP)

    def executar_ferramenta(self, nome_ferramenta: str, argumentos: Mapping[str, Any]) -> dict[str, Any]:
        """Executa a ferramenta MCP sob a identidade da sessão e retorna resposta estruturada."""
        recusa = self._recusar_se_invalida(nome_ferramenta, argumentos)
        if recusa is not None:
            return recusa
        return self._executar_manipulador(self._manipuladores[nome_ferramenta], nome_ferramenta, argumentos)

    def _recusar_se_invalida(
        self,
        nome_ferramenta: str,
        argumentos: Mapping[str, Any],
    ) -> dict[str, Any] | None:
        """Aplica as recusas anteriores à execução: ferramenta, papel declarado e autorização."""
        if nome_ferramenta not in self._manipuladores:
            return {"sucesso": False, "erro": f"Ferramenta desconhecida: '{nome_ferramenta}'"}
        if CAMPO_PAPEL_RECUSADO in argumentos:
            return {
                "sucesso": False,
                "erro": (
                    "O campo 'papel' nao e aceito. O papel desta sessao e "
                    f"'{self._identidade.papel.value}' e foi fixado na abertura do servidor."
                ),
            }
        recusa_de_schema = self._recusar_argumentos(nome_ferramenta, argumentos)
        if recusa_de_schema:
            return {"sucesso": False, "erro": recusa_de_schema}
        autorizacao = self._politica.autorizar(nome_ferramenta, self._identidade, argumentos)
        if not autorizacao.autorizado:
            return {"sucesso": False, "erro": autorizacao.motivo}
        return None

    def _recusar_argumentos(self, nome_ferramenta: str, argumentos: Mapping[str, Any]) -> str:
        """A recusa do schema nas ferramentas que o têm completo; vazia nas outras e quando os argumentos conferem."""
        esquema = ESQUEMAS_CONFERIDOS.get(nome_ferramenta)
        return recusa_dos_argumentos(nome_ferramenta, argumentos, esquema) if esquema is not None else ""

    def _executar_manipulador(
        self,
        manipulador: ManipuladorFerramenta,
        nome_ferramenta: str,
        argumentos: Mapping[str, Any],
    ) -> dict[str, Any]:
        """Invoca o manipulador convertendo falhas conhecidas em respostas estruturadas.

        Só GraphowError, KeyError e ValueError viravam resposta; qualquer outra
        exceção subia até o laço stdio e matava o processo. `operacoes` enviado
        como texto, erro comum de LLM, dava TypeError, e um banco travado por
        outro escritor dava sqlite3.OperationalError: o agente perdia o servidor
        inteiro. As duas famílias, argumento mal formado e ambiente, voltam como
        falha da chamada, e o agente corrige ou tenta de novo.
        """
        try:
            return manipulador(argumentos)
        except GraphowError as erro:
            return {"sucesso": False, "erro": erro.formatar_para_llm()}
        except KeyError as erro:
            return {"sucesso": False, "erro": f"Argumento obrigatorio ausente em '{nome_ferramenta}': {erro}"}
        except (ValueError, TypeError, AttributeError, IndexError) as erro:
            return {"sucesso": False, "erro": f"Argumento invalido em '{nome_ferramenta}': {type(erro).__name__}: {erro}"}
        except (sqlite3.Error, OSError) as erro:
            return {
                "sucesso": False,
                "erro": f"Falha do banco ao executar '{nome_ferramenta}': {erro}. Tente de novo em instantes",
            }
