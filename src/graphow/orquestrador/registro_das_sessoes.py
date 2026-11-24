"""O que o laço guarda das sessões de papel que fogem do esperado: a trava mexida e o repositório do humano mexido.

Eram Notes da Sessao do Goal nas fases 1 a 3. Na ontologia 2.0 são Evidence
do Goal (e da fatia, quando há), com `acao` e o `commit` do clone na hora, como
a do rebase e a do cancelamento tardio: a Evidence do orquestrador sempre fala
de um commit, e o kernel a recusa sem ele. A do repositório do humano guarda
onde está a salvaguarda (`guardada_em`): o fechamento a lê para não apagar a
pasta (orquestrador/verificacao_do_goal.py).
"""

from dataclasses import dataclass
from pathlib import Path
import secrets

from graphow.core.types import TipoAresta, TipoNo
from graphow.orquestrador import modelo_do_goal as m
from graphow.orquestrador.git_do_goal import FalhaDoGitDoGoal, GitDoGoal
from graphow.orquestrador.humano_mexido import HumanoMexido, resumo
from graphow.orquestrador.livro_razao import LivroRazaoDoGoal, aresta


@dataclass(frozen=True)
class RegistroDasSessoes:
    """Grava no livro-razão do Goal o que as sessões de papel deixaram de estranho, ancorado no HEAD do clone."""

    livro: LivroRazaoDoGoal
    area: Path
    repositorio: Path

    def trava_mexida(self, papel: str, fatia: str, motivo: str) -> None:
        """A sessão de papel que mexeu na trava do git vira Evidence do Goal (e da fatia, quando há), com o papel e o motivo."""
        id_evidencia = f"trava-mexida-{papel}-{secrets.token_hex(4)}"
        propriedades = {"acao": m.ACAO_DA_TRAVA_MEXIDA, "papel": papel, "fatia": fatia, "motivo": motivo, m.CAMPO_COMMIT: self._commit()}
        self._gravar(id_evidencia, f"A sessao do {papel} mexeu na trava do git", propriedades, fatia=fatia)

    def humano_mexido(self, papel: str, fatia: str, mexido: HumanoMexido) -> None:
        """A janela da foto em que o repositório do humano mudou vira Evidence do Goal (e da fatia), com o que rodou nela:
        a que perdeu trabalho, com a salvaguarda e os comandos que a recuperam; a que só avançou, com o avanço, que não para
        o laço; as duas, com o hash da salvaguarda e o `git show` que mostra o conteúdo de antes do que mudou."""
        perdeu = bool(mexido.perdas)
        id_evidencia = f"humano-{'mexido' if perdeu else 'avancou'}-{papel}-{secrets.token_hex(4)}"
        propriedades = {"acao": m.ACAO_DO_HUMANO_MEXIDO if perdeu else m.ACAO_DO_HUMANO_QUE_AVANCOU, "papel": papel, "fatia": fatia,
                        "durante": mexido.durante_o(papel), "perdas": list(resumo(mexido.perdas)),
                        "avancos": list(resumo(mexido.avancos)), "salvaguarda": mexido.salvaguarda.stash,
                        "soltos": mexido.salvaguarda.soltos, "guardada_em": mexido.salvaguarda.pasta,
                        "recuperar": list(mexido.recuperar), "ver_o_de_antes": list(mexido.ver_o_de_antes),
                        "repositorio": str(mexido.repositorio), m.CAMPO_COMMIT: self._commit()}
        rotulo = f"O repositorio do humano {'perdeu trabalho' if perdeu else 'avancou'} durante {mexido.durante_o(papel)}"
        self._gravar(id_evidencia, rotulo, propriedades, fatia=fatia)

    def _gravar(self, id_evidencia: str, rotulo: str, propriedades: dict[str, object], *, fatia: str) -> None:
        """A Evidence contida no Goal, derivada dele e da fatia."""
        livro = self.livro
        derivadas = [aresta(id_evidencia, livro.id_goal, TipoAresta.DERIVA_DE)]
        derivadas += [aresta(id_evidencia, fatia, TipoAresta.DERIVA_DE)] if fatia else []
        livro.gravar([*livro.contido(id_evidencia, TipoNo.EVIDENCE, rotulo, propriedades=propriedades), *derivadas], rotulo)

    def _commit(self) -> str:
        """O HEAD do clone na hora; sem clone legível (a retomada que o apagou), o do repositório do humano."""
        try:
            return GitDoGoal(self.area).head()
        except FalhaDoGitDoGoal:
            return GitDoGoal(self.repositorio).head()
