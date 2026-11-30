from decimal import Decimal

from financeiro.dominio.dinheiro import dinheiro
from financeiro.dominio.estrategia_rendimento import EstrategiaRendimento


class Investimento:
    """Uma aplicação financeira. A estratégia de rendimento é um **atributo**, e não um
    parâmetro de `rendimento()`, porque a regra faz parte do que foi contratado (a taxa
    do CDB pré-fixado é combinada no momento da aplicação)."""

    def __init__(
        self,
        nome: str,
        valor_aplicado: Decimal | int | float | str,
        estrategia: EstrategiaRendimento,
    ) -> None:
        if not isinstance(nome, str) or not nome.strip():
            raise ValueError("Nome do investimento não pode ser vazio")
        valor = dinheiro(valor_aplicado)
        if valor <= 0:
            raise ValueError("O valor aplicado deve ser maior que zero")
        if not isinstance(estrategia, EstrategiaRendimento):
            raise TypeError("Estratégia de rendimento inválida")
        self._nome = nome.strip()
        self._valor_aplicado = valor
        self._estrategia = estrategia

    @property
    def nome(self) -> str:
        return self._nome

    @property
    def valor_aplicado(self) -> Decimal:
        return self._valor_aplicado

    def rendimento(self, meses: int) -> Decimal:
        return self._estrategia.calcular(self._valor_aplicado, meses)

    def montante(self, meses: int) -> Decimal:
        return self._valor_aplicado + self.rendimento(meses)
