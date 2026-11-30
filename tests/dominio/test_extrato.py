from decimal import Decimal

import pytest

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conta import Conta
from financeiro.dominio.extrato import Extrato
from financeiro.dominio.fechamento import Fechamento
from financeiro.dominio.lancamento import Lancamento


class TestExtrato:

    def setup_method(self) -> None:
        self.cat, self.conta = Categoria("Geral"), Conta("C")
        self.fechamento = Fechamento(8, 2026)
        for descricao, valor, data, tipo in [
            ("Fornecedor", 150, "01/08/2026", "debito"), ("Material", 50, "15/08/2026", "debito"),
            ("Cliente", 100, "02/08/2026", "credito"), ("Cliente 2", 100, "20/08/2026", "credito"),
        ]:
            self.fechamento.adicionar_lancamento(self._lanc(descricao, valor, data, tipo))

    def _lanc(self, descricao, valor, data, tipo) -> Lancamento:
        return Lancamento(descricao, valor, data, self.cat, self.conta, tipo)

    def test_cria_extrato_com_mes_e_ano(self) -> None:
        extrato = Extrato(8, 2026)
        assert (extrato.mes, extrato.ano) == (8, 2026)

    @pytest.mark.parametrize("mes", [0, 13, True])
    def test_mes_invalido(self, mes) -> None:
        with pytest.raises(ValueError):
            Extrato(mes, 2026)

    def test_adicionar_fechamento_invalido(self) -> None:
        with pytest.raises(TypeError):
            Extrato(8, 2026).adicionar_fechamento("não é um fechamento")

    def test_totais_e_saldo(self) -> None:
        extrato = Extrato(8, 2026)
        extrato.adicionar_fechamento(self.fechamento)
        assert extrato.total_lancamentos() == 4
        assert extrato.total_debitos() == Decimal("200.00")
        assert extrato.total_creditos() == Decimal("200.00")
        assert extrato.saldo_final() == Decimal("0.00")

    def test_ignora_lancamentos_de_fora_do_periodo(self) -> None:
        extrato = Extrato(9, 2026)  # o fechamento é de agosto
        extrato.adicionar_fechamento(self.fechamento)
        assert extrato.total_lancamentos() == 0

    def test_saldo_negativo_quando_debitos_maiores(self) -> None:
        fechamento = Fechamento(8, 2026)
        fechamento.adicionar_lancamento(self._lanc("Aluguel", 300, "10/08/2026", "debito"))
        fechamento.adicionar_lancamento(self._lanc("Salário", 100, "05/08/2026", "credito"))
        extrato = Extrato(8, 2026)
        extrato.adicionar_fechamento(fechamento)
        assert extrato.saldo_final() == Decimal("-200.00")

    def test_sem_fechamentos_fica_zerado(self) -> None:
        extrato = Extrato(8, 2026)
        assert extrato.total_lancamentos() == 0
        assert extrato.saldo_final() == Decimal("0.00")
        assert extrato.possui_conciliacao_pendente() is False

    def test_conciliacao_pendente_quando_totais_nao_batem(self) -> None:
        fechamento = Fechamento(8, 2026)
        fechamento.adicionar_lancamento(self._lanc("Compra", 80, "10/08/2026", "debito"))
        fechamento.adicionar_lancamento(self._lanc("Recebimento", 50, "12/08/2026", "credito"))
        extrato = Extrato(8, 2026)
        extrato.adicionar_fechamento(fechamento)
        assert extrato.possui_conciliacao_pendente() is True

    def test_agrega_varios_fechamentos(self) -> None:
        extra = Fechamento(8, 2026)
        extra.adicionar_lancamento(self._lanc("Extra", 30, "22/08/2026", "credito"))
        extrato = Extrato(8, 2026)
        extrato.adicionar_fechamento(self.fechamento)
        extrato.adicionar_fechamento(extra)
        assert extrato.total_lancamentos() == 5
        assert extrato.total_creditos() == Decimal("230.00")

    def test_lancamentos_vem_ordenados_por_data(self) -> None:
        extrato = Extrato(8, 2026)
        extrato.adicionar_fechamento(self.fechamento)
        datas = [l.data for l in extrato.lancamentos()]
        assert datas == sorted(datas)

    def test_resumo(self) -> None:
        extrato = Extrato(8, 2026)
        extrato.adicionar_fechamento(self.fechamento)
        assert extrato.resumo() == {
            "periodo": "08/2026", "total_lancamentos": 4,
            "total_debitos": Decimal("200.00"), "total_creditos": Decimal("200.00"),
            "saldo_final": Decimal("0.00"), "conciliacao_pendente": False,
        }
