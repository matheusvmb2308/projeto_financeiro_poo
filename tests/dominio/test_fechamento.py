from decimal import Decimal

import pytest

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conta import Conta
from financeiro.dominio.fechamento import (
    Fechamento,
    FechamentoFechadoError,
    StatusFechamento,
    TransicaoInvalidaError,
)
from financeiro.dominio.lancamento import Lancamento


def _lanc(valor=10, data="10/10/2026", tipo="debito") -> Lancamento:
    return Lancamento("Marmita", valor, data, Categoria("Alimentação"), Conta("C"), tipo)


class TestFechamento:

    def test_nasce_aberto_e_vazio(self) -> None:
        fechamento = Fechamento(10, 2026)
        assert fechamento.status is StatusFechamento.ABERTO
        assert fechamento.quantidade_lancamentos() == 0
        assert fechamento.calcular_total() == Decimal("0.00")

    def test_adiciona_e_remove_lancamento(self) -> None:
        fechamento, lanc = Fechamento(10, 2026), _lanc()
        fechamento.adicionar_lancamento(lanc)
        assert fechamento.lancamentos == [lanc]
        fechamento.remover_lancamento(lanc)
        assert fechamento.lancamentos == []

    def test_lancamentos_sao_referenciados_e_a_lista_devolvida_e_copia(self) -> None:
        fechamento, lanc = Fechamento(10, 2026), _lanc()
        fechamento.adicionar_lancamento(lanc)
        fechamento.lancamentos.clear()
        assert fechamento.lancamentos[0] is lanc

    def test_total_debitos_creditos_e_resultado(self) -> None:
        fechamento = Fechamento(10, 2026)
        fechamento.adicionar_lancamento(_lanc(30))
        fechamento.adicionar_lancamento(_lanc(5, tipo="debito"))
        fechamento.adicionar_lancamento(_lanc(100, tipo="credito"))
        assert fechamento.total_debitos() == Decimal("35.00")
        assert fechamento.total_creditos() == Decimal("100.00")
        assert fechamento.calcular_total() == Decimal("65.00")

    def test_rejeita_lancamento_de_outro_periodo(self) -> None:
        with pytest.raises(ValueError):
            Fechamento(10, 2026).adicionar_lancamento(_lanc(data="01/11/2026"))

    def test_rejeita_o_mesmo_lancamento_duas_vezes(self) -> None:
        fechamento, lanc = Fechamento(10, 2026), _lanc()
        fechamento.adicionar_lancamento(lanc)
        with pytest.raises(ValueError):
            fechamento.adicionar_lancamento(lanc)

    def test_reconhece_o_mesmo_lancamento_pelo_id(self) -> None:
        fechamento, a, b = Fechamento(10, 2026), _lanc(), _lanc()
        a.atribuir_id(7)
        b.atribuir_id(7)
        fechamento.adicionar_lancamento(a)
        assert fechamento.contem(b)

    def test_tipo_invalido_lanca_type_error(self) -> None:
        with pytest.raises(TypeError):
            Fechamento(10, 2026).adicionar_lancamento("")
        with pytest.raises(TypeError):
            Fechamento(10, 2026).remover_lancamento("")

    @pytest.mark.parametrize("mes,ano", [(0, 2026), (13, 2026), (True, 2026), (5, 0), (5, "2026")])
    def test_periodo_invalido(self, mes, ano) -> None:
        with pytest.raises(ValueError):
            Fechamento(mes, ano)

    def test_fechar_congela_o_periodo(self) -> None:
        fechamento, lanc = Fechamento(10, 2026), _lanc()
        fechamento.adicionar_lancamento(lanc)
        fechamento.fechar()
        assert fechamento.status is StatusFechamento.FECHADO
        with pytest.raises(FechamentoFechadoError):
            fechamento.adicionar_lancamento(_lanc())
        with pytest.raises(FechamentoFechadoError):
            fechamento.remover_lancamento(lanc)

    def test_fechar_duas_vezes_e_transicao_invalida(self) -> None:
        fechamento = Fechamento(10, 2026)
        fechamento.fechar()
        with pytest.raises(TransicaoInvalidaError):
            fechamento.fechar()

    def test_reabrir_um_periodo_aberto_e_transicao_invalida(self) -> None:
        with pytest.raises(TransicaoInvalidaError):
            Fechamento(10, 2026).reabrir()

    def test_reabrir_devolve_a_possibilidade_de_alterar(self) -> None:
        fechamento = Fechamento(10, 2026)
        fechamento.fechar()
        fechamento.reabrir()
        fechamento.adicionar_lancamento(_lanc())
        assert fechamento.quantidade_lancamentos() == 1
