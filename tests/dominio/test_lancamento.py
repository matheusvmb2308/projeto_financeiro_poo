from datetime import date
from decimal import Decimal

import pytest

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conta import Conta
from financeiro.dominio.estrategia_correcao import CorrecaoIPCA
from financeiro.dominio.estrategia_juros import JurosSimples
from financeiro.dominio.lancamento import Lancamento, converter_data
from financeiro.dominio.tipo_lancamento import TipoLancamento


class TestLancamento:

    def setup_method(self) -> None:
        self.cat = Categoria("Alimentação")
        self.conta = Conta("Corrente")

    def _novo(self, **mudancas) -> Lancamento:
        dados = dict(descricao="Marmita", valor=10, data="10/10/2026", categoria=self.cat,
                     conta=self.conta, tipo="debito")
        dados.update(mudancas)
        return Lancamento(**dados)

    def test_cria_lancamento(self) -> None:
        lanc = self._novo()
        assert lanc.descricao == "Marmita"
        assert lanc.valor == Decimal("10.00")
        assert lanc.data == date(2026, 10, 10)
        assert lanc.categoria is self.cat
        assert lanc.conta is self.conta
        assert lanc.tipo is TipoLancamento.DEBITO

    @pytest.mark.parametrize("entrada", ["10/10/2026", "2026-10-10", date(2026, 10, 10)])
    def test_aceita_varias_formas_de_data(self, entrada) -> None:
        assert converter_data(entrada) == date(2026, 10, 10)

    @pytest.mark.parametrize("invalida", ["31/02/2026", "ontem", "", 20261010, None])
    def test_data_invalida(self, invalida) -> None:
        with pytest.raises(ValueError):
            converter_data(invalida)

    @pytest.mark.parametrize("valor", [0, -5, "0.00"])
    def test_valor_deve_ser_positivo(self, valor) -> None:
        with pytest.raises(ValueError):
            self._novo(valor=valor)

    def test_descricao_vazia_invalida(self) -> None:
        with pytest.raises(ValueError):
            self._novo(descricao="  ")

    def test_tipo_invalido(self) -> None:
        with pytest.raises(ValueError):
            self._novo(tipo="transferencia")

    def test_aceita_tipo_como_enum_ou_texto(self) -> None:
        assert self._novo(tipo=TipoLancamento.CREDITO).tipo is TipoLancamento.CREDITO
        assert self._novo(tipo="credito").tipo is TipoLancamento.CREDITO

    def test_categoria_e_conta_precisam_ser_do_tipo_certo(self) -> None:
        with pytest.raises(TypeError):
            self._novo(categoria="Transporte")
        with pytest.raises(TypeError):
            self._novo(conta="Corrente")

    def test_alterar_categoria_valida_e_invalida(self) -> None:
        lanc = self._novo()
        nova = Categoria("Transporte")
        lanc.alterar_categoria(nova)
        assert lanc.categoria is nova
        with pytest.raises(TypeError):
            lanc.alterar_categoria("Transporte")

    def test_alterar_valor_data_e_descricao(self) -> None:
        lanc = self._novo()
        lanc.alterar_valor("20.5")
        lanc.alterar_data("11/10/2026")
        lanc.alterar_descricao("Almoço")
        assert (lanc.valor, lanc.data, lanc.descricao) == (Decimal("20.50"), date(2026, 10, 11), "Almoço")
        with pytest.raises(ValueError):
            lanc.alterar_valor(-1)
        with pytest.raises(ValueError):
            lanc.alterar_data("não é data")

    def test_valor_atualizado_aplica_correcao_e_depois_juros(self) -> None:
        lanc = self._novo(valor=1000)
        correcao = CorrecaoIPCA(["1", "1"])  # 1000 -> 1020,10
        juros = JurosSimples("1")  # 1% x 2 meses sobre 1020,10 = 20,40
        assert lanc.valor_atualizado(2, correcao=correcao) == Decimal("1020.10")
        assert lanc.valor_atualizado(2, correcao=correcao, juros=juros) == Decimal("1040.50")

    def test_valor_atualizado_sem_estrategias_e_o_proprio_valor(self) -> None:
        assert self._novo(valor=10).valor_atualizado(6) == Decimal("10.00")

    def test_repr(self) -> None:
        assert repr(self._novo()) == "Lançamento: Marmita"
