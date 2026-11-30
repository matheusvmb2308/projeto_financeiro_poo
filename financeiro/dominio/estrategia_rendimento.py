from abc import ABC, abstractmethod
from collections.abc import Sequence
from decimal import Decimal

from financeiro.dominio.dinheiro import dinheiro
from financeiro.dominio.estrategia_correcao import CorrecaoPorIndices
from financeiro.dominio.estrategia_juros import (
    JurosCompostos,
    validar_prazo,
    validar_taxa,
)


class EstrategiaRendimento(ABC):
    """Contrato: dado um valor aplicado e um prazo, quanto a aplicação rendeu."""

    @abstractmethod
    def calcular(self, valor_aplicado: Decimal, meses: int) -> Decimal:
        ...


class RendimentoPoupanca(EstrategiaRendimento):
    """Percentual fixo ao mês. Reaproveita `JurosCompostos` por composição."""

    def __init__(self, taxa_mensal: Decimal | int | float | str = "0.5") -> None:
        self._juros = JurosCompostos(taxa_mensal)

    def calcular(self, valor_aplicado: Decimal, meses: int) -> Decimal:
        return self._juros.calcular(valor_aplicado, meses)


class RendimentoCDBPre(EstrategiaRendimento):
    """Taxa anual combinada na aplicação. Converte para a taxa mensal equivalente e
    reaproveita `JurosCompostos`."""

    def __init__(self, taxa_anual: Decimal | int | float | str) -> None:
        taxa = validar_taxa(taxa_anual, "taxa anual")
        taxa_mensal = ((1 + taxa / 100) ** (Decimal(1) / Decimal(12)) - 1) * 100
        self._juros = JurosCompostos(taxa_mensal)

    def calcular(self, valor_aplicado: Decimal, meses: int) -> Decimal:
        return self._juros.calcular(valor_aplicado, meses)


class RendimentoCDBPos(EstrategiaRendimento):
    """Rende um percentual de um índice que muda todo mês (ex.: 110% do CDI).

    Reaproveita `CorrecaoPorIndices`: render é corrigir o valor pelos índices
    proporcionais e descontar o que foi aplicado.
    """

    def __init__(
        self,
        percentual_do_indice: Decimal | int | float | str,
        indices_mensais: Sequence[Decimal | int | float | str],
    ) -> None:
        percentual = validar_taxa(percentual_do_indice, "percentual do índice")
        self._correcao = CorrecaoPorIndices(
            [Decimal(str(indice)) * percentual / 100 for indice in indices_mensais]
        )

    def calcular(self, valor_aplicado: Decimal, meses: int) -> Decimal:
        validar_prazo(meses)
        return dinheiro(self._correcao.corrigir(valor_aplicado, meses) - dinheiro(valor_aplicado))
