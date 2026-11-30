from decimal import Decimal

from financeiro.dominio.dinheiro import ZERO
from financeiro.dominio.erros import ErroDeDominio
from financeiro.dominio.lancamento import Lancamento


class ConciliacaoPendenteError(ErroDeDominio):
    pass


class Conciliacao:
    """Confere se o total de débitos é igual ao total de créditos.

    É uma classe própria (e não um método de `Fechamento`): `Fechamento` consolida,
    `Conciliacao` valida. `verifica_conciliacao()` responde sim ou não; quem precisa de
    um erro claro chama `validar()`.
    """

    def __init__(self, debito: list[Lancamento], credito: list[Lancamento]) -> None:
        if not isinstance(debito, list) or not isinstance(credito, list):
            raise TypeError("Débitos e créditos devem ser listas de lançamentos")
        self.debitos = debito
        self.creditos = credito

    def total_debitos(self) -> Decimal:
        return sum((d.valor for d in self.debitos), ZERO)

    def total_creditos(self) -> Decimal:
        return sum((c.valor for c in self.creditos), ZERO)

    def diferenca(self) -> Decimal:
        """Créditos − débitos: zero quando a conciliação fecha."""
        return self.total_creditos() - self.total_debitos()

    def verifica_conciliacao(self) -> bool:
        return self.total_creditos() == self.total_debitos()

    def validar(self) -> None:
        if not self.verifica_conciliacao():
            raise ConciliacaoPendenteError(
                f"Conciliação pendente: créditos {self.total_creditos()} "
                f"e débitos {self.total_debitos()} (diferença {self.diferenca()})"
            )
