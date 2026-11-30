from dataclasses import FrozenInstanceError
from datetime import date
from decimal import Decimal

import pytest

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conta import Conta
from financeiro.dominio.eventos import LancamentoRegistrado, MetaEstourada
from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.tipo_lancamento import TipoLancamento


def test_evento_e_imutavel() -> None:
    evento = MetaEstourada(1, 2, Decimal("10"), Decimal("20"), 11, 2026)
    with pytest.raises(FrozenInstanceError):
        evento.gasto = Decimal("0")


def test_lancamento_registrado_carrega_identificadores_e_valores() -> None:
    conta, categoria = Conta("C"), Categoria("X")
    conta.atribuir_id(3)
    categoria.atribuir_id(4)
    lancamento = Lancamento("Café", "5", "01/11/2026", categoria, conta, "debito")
    lancamento.atribuir_id(9)
    assert LancamentoRegistrado.de(lancamento) == LancamentoRegistrado(
        9, 3, 4, TipoLancamento.DEBITO, Decimal("5.00"), date(2026, 11, 1)
    )


def test_so_se_anuncia_lancamento_guardado() -> None:
    lancamento = Lancamento("Café", "5", "01/11/2026", Categoria("X"), Conta("C"), "debito")
    with pytest.raises(ValueError):
        LancamentoRegistrado.de(lancamento)
