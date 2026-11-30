from abc import ABC, abstractmethod
from collections.abc import Sequence
from decimal import Decimal

from financeiro.dominio.dinheiro import dinheiro
from financeiro.dominio.estrategia_juros import validar_prazo


class EstrategiaCorrecao(ABC):
    """Contrato: dado um valor e um prazo, quanto ele vale corrigido pelo índice."""

    @abstractmethod
    def corrigir(self, valor: Decimal, meses: int) -> Decimal:
        ...


class CorrecaoPorIndices(EstrategiaCorrecao):
    """Aplica, mês a mês, uma série de índices percentuais (ex.: 0,45 = 0,45% no mês)."""

    nome = "Índice"

    def __init__(self, indices_mensais: Sequence[Decimal | int | float | str]) -> None:
        indices = [Decimal(str(indice)) for indice in indices_mensais]
        if any(not indice.is_finite() for indice in indices):
            raise ValueError("Índice inválido")
        self._indices = indices

    @property
    def indices(self) -> tuple[Decimal, ...]:
        return tuple(self._indices)

    def corrigir(self, valor: Decimal, meses: int) -> Decimal:
        validar_prazo(meses)
        if meses > len(self._indices):
            raise ValueError(
                f"Faltam índices: pedidos {meses} meses, mas a série tem {len(self._indices)}"
            )
        corrigido = Decimal(valor)
        for indice in self._indices[:meses]:
            corrigido *= 1 + indice / 100
        return dinheiro(corrigido)


class CorrecaoIPCA(CorrecaoPorIndices):
    nome = "IPCA"


class CorrecaoINPC(CorrecaoPorIndices):
    nome = "INPC"


class CorrecaoSelic(CorrecaoPorIndices):
    nome = "Selic"
