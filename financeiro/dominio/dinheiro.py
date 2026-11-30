"""Dinheiro como `Decimal` com duas casas.

`float` não representa 0,1 + 0,2 com exatidão, e num sistema financeiro um centavo a
mais ou a menos é um erro de verdade. Por isso o domínio usa `Decimal`, e o SQLite
guarda centavos inteiros.
"""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

CENTAVO = Decimal("0.01")
ZERO = Decimal("0.00")


def dinheiro(valor: Decimal | int | float | str) -> Decimal:
    """Converte para `Decimal` com duas casas, ou falha com uma mensagem clara."""
    if isinstance(valor, bool) or not isinstance(valor, (Decimal, int, float, str)):
        raise TypeError(f"Valor monetário inválido: {valor!r}")
    try:
        decimal = Decimal(str(valor)) if isinstance(valor, float) else Decimal(valor)
    except InvalidOperation as erro:
        raise ValueError(f"Valor monetário inválido: {valor!r}") from erro
    if not decimal.is_finite():
        raise ValueError(f"Valor monetário inválido: {valor!r}")
    return decimal.quantize(CENTAVO, rounding=ROUND_HALF_UP)


def para_centavos(valor: Decimal) -> int:
    return int(dinheiro(valor) * 100)


def de_centavos(centavos: int) -> Decimal:
    return (Decimal(centavos) / 100).quantize(CENTAVO)
