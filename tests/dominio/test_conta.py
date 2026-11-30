from decimal import Decimal

import pytest

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conta import Conta
from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.tipo_lancamento import TipoLancamento


class TestConta:

    def test_cria_conta_com_nome_e_saldo_inicial(self) -> None:
        conta = Conta("Matheus", 2500)
        assert conta.nome == "Matheus"
        assert conta.saldo_inicial == Decimal("2500.00")
        assert conta.id is None

    def test_saldo_inicial_pode_ser_zero(self) -> None:
        assert Conta("Nova").saldo_inicial == Decimal("0.00")

    def test_alterar_nome(self) -> None:
        conta = Conta("Matheus")
        conta.alterar_nome("Josué")
        assert conta.nome == "Josué"

    @pytest.mark.parametrize("nome", ["", "   ", None])
    def test_nome_invalido(self, nome: object) -> None:
        with pytest.raises(ValueError):
            Conta(nome)
        with pytest.raises(ValueError):
            Conta("Ok").alterar_nome(nome)

    def test_identidade_so_pode_ser_atribuida_uma_vez(self) -> None:
        conta = Conta("Matheus")
        conta.atribuir_id(1)
        with pytest.raises(ValueError):
            conta.atribuir_id(2)

    def test_saldo_e_calculado_a_partir_dos_lancamentos(self) -> None:
        conta = Conta("Corrente", 100)
        cat = Categoria("Geral")
        lancamentos = [
            Lancamento("Salário", 1000, "01/11/2026", cat, conta, TipoLancamento.CREDITO),
            Lancamento("Mercado", "250.50", "02/11/2026", cat, conta, TipoLancamento.DEBITO),
        ]
        assert conta.calcular_saldo(lancamentos) == Decimal("849.50")

    def test_saldo_sem_lancamentos_e_o_inicial(self) -> None:
        assert Conta("Corrente", 100).calcular_saldo([]) == Decimal("100.00")
