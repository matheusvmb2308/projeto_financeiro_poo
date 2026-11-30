from decimal import Decimal

import pytest

from financeiro.dominio.categoria import Categoria, CategoriaComposta
from financeiro.dominio.conta import Conta
from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.meta import Meta


class TestMeta:

    def setup_method(self) -> None:
        self.alimentacao = CategoriaComposta("Alimentação")
        self.mercado = Categoria("Mercado")
        self.alimentacao.adicionar_filha(self.mercado)
        self.transporte = Categoria("Transporte")
        self.conta = Conta("C")
        self.meta = Meta(self.alimentacao, 100, 11, 2026)

    def _gasto(self, valor, categoria=None, data="05/11/2026", tipo="debito") -> Lancamento:
        return Lancamento("x", valor, data, categoria or self.mercado, self.conta, tipo)

    def test_cria_meta(self) -> None:
        assert (self.meta.limite, self.meta.mes, self.meta.ano) == (Decimal("100.00"), 11, 2026)

    @pytest.mark.parametrize("limite,mes,ano", [(0, 11, 2026), (-1, 11, 2026), (10, 13, 2026), (10, 11, 0)])
    def test_dados_invalidos(self, limite, mes, ano) -> None:
        with pytest.raises(ValueError):
            Meta(self.alimentacao, limite, mes, ano)

    def test_categoria_invalida(self) -> None:
        with pytest.raises(TypeError):
            Meta("Alimentação", 100, 11, 2026)

    def test_gasto_inclui_subcategorias_e_so_do_mes(self) -> None:
        lancamentos = [
            self._gasto(40), self._gasto(30, self.alimentacao), self._gasto(500, self.transporte),
            self._gasto(70, data="05/12/2026"), self._gasto(90, tipo="credito"),
        ]
        assert self.meta.gasto(lancamentos) == Decimal("70.00")

    def test_so_o_lancamento_que_cruza_o_limite_estoura(self) -> None:
        primeiro, segundo, terceiro = self._gasto(60), self._gasto(60), self._gasto(10)
        todos = [primeiro, segundo, terceiro]
        assert self.meta.foi_estourada_por(primeiro, todos[:1]) is False
        assert self.meta.foi_estourada_por(segundo, todos[:2]) is True
        assert self.meta.foi_estourada_por(terceiro, todos) is False  # já tinha estourado antes

    def test_gasto_exatamente_no_limite_nao_estoura(self) -> None:
        lanc = self._gasto(100)
        assert self.meta.foi_estourada_por(lanc, [lanc]) is False

    def test_lancamento_de_outra_categoria_credito_ou_outro_mes_nao_estoura(self) -> None:
        for lanc in (self._gasto(500, self.transporte), self._gasto(500, tipo="credito"),
                     self._gasto(500, data="01/12/2026")):
            assert self.meta.foi_estourada_por(lanc, [lanc]) is False
