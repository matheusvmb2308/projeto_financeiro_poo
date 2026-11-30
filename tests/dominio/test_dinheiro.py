from decimal import Decimal

import pytest

from financeiro.dominio.dinheiro import de_centavos, dinheiro, para_centavos


class TestDinheiro:

    def test_converte_inteiro_texto_e_float(self) -> None:
        assert dinheiro(10) == Decimal("10.00")
        assert dinheiro("10.5") == Decimal("10.50")
        assert dinheiro(0.1) == Decimal("0.10")

    def test_soma_de_floats_classica_fica_exata(self) -> None:
        assert dinheiro(0.1) + dinheiro(0.2) == dinheiro("0.3")

    def test_arredonda_para_cima_na_metade(self) -> None:
        assert dinheiro("1.005") == Decimal("1.01")

    @pytest.mark.parametrize("invalido", ["abc", "", "NaN", "Infinity"])
    def test_texto_invalido_lanca_value_error(self, invalido: str) -> None:
        with pytest.raises(ValueError):
            dinheiro(invalido)

    @pytest.mark.parametrize("invalido", [None, True, [1]])
    def test_tipo_invalido_lanca_type_error(self, invalido: object) -> None:
        with pytest.raises(TypeError):
            dinheiro(invalido)

    def test_ida_e_volta_em_centavos(self) -> None:
        assert para_centavos(Decimal("12.34")) == 1234
        assert de_centavos(1234) == Decimal("12.34")
