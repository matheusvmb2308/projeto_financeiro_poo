from decimal import Decimal

import pytest

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conciliacao import Conciliacao, ConciliacaoPendenteError
from financeiro.dominio.conta import Conta
from financeiro.dominio.lancamento import Lancamento


class TestConciliacao:

    def setup_method(self) -> None:
        cat, conta = Categoria("Geral"), Conta("C")
        self.debito1 = Lancamento("Fornecedor", 150, "01/08/2026", cat, conta, "debito")
        self.debito2 = Lancamento("Material", 50, "02/08/2026", cat, conta, "debito")
        self.credito1 = Lancamento("Cliente", 100, "01/08/2026", cat, conta, "credito")
        self.credito2 = Lancamento("Cliente 2", 100, "03/08/2026", cat, conta, "credito")

    def test_totais(self) -> None:
        c = Conciliacao([self.debito1, self.debito2], [self.credito1, self.credito2])
        assert c.total_debitos() == Decimal("200.00")
        assert c.total_creditos() == Decimal("200.00")

    def test_listas_vazias_somam_zero(self) -> None:
        assert Conciliacao([], [self.credito1]).total_debitos() == Decimal("0.00")
        assert Conciliacao([self.debito1], []).total_creditos() == Decimal("0.00")

    def test_confere_quando_os_totais_batem(self) -> None:
        assert Conciliacao([self.debito1], [self.credito1, self.debito2]).verifica_conciliacao() is True
        assert Conciliacao([], []).verifica_conciliacao() is True

    def test_nao_confere_quando_os_totais_diferem(self) -> None:
        c = Conciliacao([self.debito1, self.debito2], [self.credito1])
        assert c.verifica_conciliacao() is False
        assert c.diferenca() == Decimal("-100.00")

    def test_validar_nao_faz_nada_quando_confere(self) -> None:
        Conciliacao([self.debito1], [self.credito1, self.debito2]).validar()

    def test_validar_lanca_erro_claro_quando_nao_confere(self) -> None:
        with pytest.raises(ConciliacaoPendenteError, match="diferença -100.00"):
            Conciliacao([self.debito1, self.debito2], [self.credito1]).validar()

    def test_exige_listas(self) -> None:
        with pytest.raises(TypeError):
            Conciliacao(self.debito1, self.debito2)
