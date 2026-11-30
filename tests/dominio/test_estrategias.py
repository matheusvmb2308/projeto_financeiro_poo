from decimal import Decimal

import pytest

from financeiro.dominio.estrategia_correcao import (
    CorrecaoINPC, CorrecaoIPCA, CorrecaoPorIndices, CorrecaoSelic, EstrategiaCorrecao,
)
from financeiro.dominio.estrategia_juros import EstrategiaJuros, JurosCompostos, JurosSimples
from financeiro.dominio.estrategia_rendimento import (
    EstrategiaRendimento, RendimentoCDBPos, RendimentoCDBPre, RendimentoPoupanca,
)
from financeiro.dominio.investimento import Investimento


class TestJuros:

    def test_interfaces_sao_abstratas(self) -> None:
        for contrato in (EstrategiaJuros, EstrategiaRendimento, EstrategiaCorrecao):
            with pytest.raises(TypeError):
                contrato()

    def test_juros_simples(self) -> None:
        assert JurosSimples(1).calcular(Decimal(1000), 6) == Decimal("60.00")

    def test_juros_compostos(self) -> None:
        assert JurosCompostos(1).calcular(Decimal(1000), 6) == Decimal("61.52")

    def test_compostos_rendem_mais_que_simples_em_prazos_longos(self) -> None:
        assert JurosCompostos(1).calcular(Decimal(1000), 24) > JurosSimples(1).calcular(Decimal(1000), 24)

    def test_prazo_zero_nao_gera_juros(self) -> None:
        assert JurosSimples(1).calcular(Decimal(1000), 0) == Decimal("0.00")
        assert JurosCompostos(1).calcular(Decimal(1000), 0) == Decimal("0.00")

    @pytest.mark.parametrize("classe", [JurosSimples, JurosCompostos])
    def test_taxa_negativa_invalida(self, classe) -> None:
        with pytest.raises(ValueError):
            classe(-1)

    @pytest.mark.parametrize("meses", [-1, 1.5, True])
    def test_prazo_invalido(self, meses) -> None:
        with pytest.raises(ValueError):
            JurosSimples(1).calcular(Decimal(100), meses)


class TestRendimento:

    def test_poupanca(self) -> None:
        assert RendimentoPoupanca("0.5").calcular(Decimal(10000), 12) == Decimal("616.78")

    def test_poupanca_tem_taxa_padrao(self) -> None:
        assert RendimentoPoupanca().calcular(Decimal(10000), 1) == Decimal("50.00")

    def test_cdb_pre_rende_a_taxa_anual_em_doze_meses(self) -> None:
        assert RendimentoCDBPre(12).calcular(Decimal(10000), 12) == Decimal("1200.00")

    def test_cdb_pos_acompanha_o_indice(self) -> None:
        rendimento = RendimentoCDBPos(100, [1, 1]).calcular(Decimal(1000), 2)
        assert rendimento == Decimal("20.10")

    def test_cdb_pos_usa_o_percentual_do_indice(self) -> None:
        assert RendimentoCDBPos(50, [2, 2]).calcular(Decimal(1000), 2) == Decimal("20.10")

    def test_cdb_pos_sem_indices_suficientes(self) -> None:
        with pytest.raises(ValueError):
            RendimentoCDBPos(100, [1]).calcular(Decimal(1000), 2)

    def test_novo_tipo_de_rendimento_sem_editar_nenhuma_classe(self) -> None:
        class RendimentoFixo(EstrategiaRendimento):
            def calcular(self, valor_aplicado, meses):
                return Decimal("5.00") * meses

        assert Investimento("Novo", 100, RendimentoFixo()).rendimento(3) == Decimal("15.00")


class TestCorrecao:

    def test_ipca(self) -> None:
        assert CorrecaoIPCA(["0.4", "0.5"]).corrigir(Decimal(1000), 2) == Decimal("1009.02")

    def test_usa_so_os_primeiros_meses_da_serie(self) -> None:
        assert CorrecaoSelic([1, 1, 1]).corrigir(Decimal(100), 1) == Decimal("101.00")

    def test_faltam_indices(self) -> None:
        with pytest.raises(ValueError):
            CorrecaoINPC([1]).corrigir(Decimal(100), 2)

    def test_prazo_zero_nao_corrige(self) -> None:
        assert CorrecaoIPCA([]).corrigir(Decimal(100), 0) == Decimal("100.00")

    def test_indice_invalido(self) -> None:
        with pytest.raises(ValueError):
            CorrecaoPorIndices(["NaN"])

    def test_nomes(self) -> None:
        assert [c.nome for c in (CorrecaoIPCA, CorrecaoINPC, CorrecaoSelic)] == ["IPCA", "INPC", "Selic"]


class TestInvestimento:

    def test_montante_e_rendimento(self) -> None:
        investimento = Investimento("Poupança", 10000, RendimentoPoupanca("0.5"))
        assert investimento.rendimento(12) == Decimal("616.78")
        assert investimento.montante(12) == Decimal("10616.78")

    @pytest.mark.parametrize("nome,valor", [("", 100), ("X", 0), ("X", -1)])
    def test_dados_invalidos(self, nome, valor) -> None:
        with pytest.raises(ValueError):
            Investimento(nome, valor, RendimentoPoupanca())

    def test_estrategia_invalida(self) -> None:
        with pytest.raises(TypeError):
            Investimento("X", 100, "poupança")
