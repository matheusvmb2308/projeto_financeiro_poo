from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class ResultadoSimulacao:
    nome: str
    valor_aplicado: Decimal
    meses: int
    rendimento: Decimal
    montante: Decimal
