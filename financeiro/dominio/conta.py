from __future__ import annotations

from collections.abc import Iterable
from decimal import Decimal
from typing import TYPE_CHECKING

from financeiro.dominio.dinheiro import dinheiro
from financeiro.dominio.identidade import Identificavel
from financeiro.dominio.tipo_lancamento import TipoLancamento

if TYPE_CHECKING:
    from financeiro.dominio.lancamento import Lancamento


class Conta(Identificavel):
    """Uma conta tem nome e saldo inicial. O saldo atual **não é guardado**: é calculado
    a partir dos lançamentos. Assim, registrar um lançamento é uma única gravação, e o
    saldo nunca fica fora de sincronia com o que foi lançado."""

    _rotulo = "Conta"

    def __init__(self, nome: str, saldo_inicial: Decimal | int | float | str = 0) -> None:
        super().__init__()
        self._nome = self._validar_nome(nome)
        self._saldo_inicial = dinheiro(saldo_inicial)

    @staticmethod
    def _validar_nome(nome: str) -> str:
        if not isinstance(nome, str) or not nome.strip():
            raise ValueError("Nome da conta não pode ser vazio!")
        return nome.strip()

    @property
    def nome(self) -> str:
        return self._nome

    @property
    def saldo_inicial(self) -> Decimal:
        return self._saldo_inicial

    def alterar_nome(self, novo_nome: str) -> None:
        self._nome = self._validar_nome(novo_nome)

    def calcular_saldo(self, lancamentos: Iterable[Lancamento]) -> Decimal:
        """Saldo inicial + créditos − débitos dos lançamentos (já filtrados para esta conta)."""
        saldo = self._saldo_inicial
        for lancamento in lancamentos:
            if lancamento.tipo is TipoLancamento.CREDITO:
                saldo += lancamento.valor
            else:
                saldo -= lancamento.valor
        return saldo

    def __repr__(self) -> str:
        return f"Conta: {self._nome}"
