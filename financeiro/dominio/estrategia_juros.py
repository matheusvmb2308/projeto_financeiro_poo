from abc import ABC, abstractmethod
from decimal import Decimal

from financeiro.dominio.dinheiro import dinheiro


def validar_prazo(meses: int) -> None:
    if isinstance(meses, bool) or not isinstance(meses, int) or meses < 0:
        raise ValueError("O prazo deve ser um número inteiro de meses, maior ou igual a zero")


def validar_taxa(taxa_percentual: Decimal | int | float | str, nome: str = "taxa") -> Decimal:
    taxa = Decimal(str(taxa_percentual))
    if not taxa.is_finite() or taxa < 0:
        raise ValueError(f"A {nome} não pode ser negativa")
    return taxa


class EstrategiaJuros(ABC):
    """Contrato: dado um capital e um prazo, quanto de juros foi gerado."""

    @abstractmethod
    def calcular(self, capital: Decimal, meses: int) -> Decimal:
        ...


class JurosSimples(EstrategiaJuros):
    """Juros sempre sobre o capital inicial: capital × taxa × meses."""

    def __init__(self, taxa_mensal: Decimal | int | float | str) -> None:
        self._taxa = validar_taxa(taxa_mensal, "taxa mensal")

    def calcular(self, capital: Decimal, meses: int) -> Decimal:
        validar_prazo(meses)
        return dinheiro(Decimal(capital) * self._taxa / 100 * meses)


class JurosCompostos(EstrategiaJuros):
    """Juros sobre juros: capital × ((1 + taxa) ^ meses − 1)."""

    def __init__(self, taxa_mensal: Decimal | int | float | str) -> None:
        self._taxa = validar_taxa(taxa_mensal, "taxa mensal")

    def calcular(self, capital: Decimal, meses: int) -> Decimal:
        validar_prazo(meses)
        fator = (1 + self._taxa / 100) ** meses
        return dinheiro(Decimal(capital) * (fator - 1))
