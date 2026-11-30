from decimal import Decimal

import pytest

from financeiro.dominio.categoria import Categoria, CategoriaComposta
from financeiro.dominio.conta import Conta
from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.tipo_lancamento import TipoLancamento


def _gasto(valor, categoria, tipo=TipoLancamento.DEBITO) -> Lancamento:
    return Lancamento("x", valor, "01/11/2026", categoria, Conta("C"), tipo)


class TestCategoriaFolha:

    def test_cria_categoria_com_nome(self) -> None:
        assert Categoria("Alimentação").nome == "Alimentação"

    def test_nome_vazio_invalido(self) -> None:
        with pytest.raises(ValueError):
            Categoria(" ")

    def test_folha_nao_tem_filhas_e_so_abrange_a_si_mesma(self) -> None:
        folha = Categoria("Mercado")
        assert folha.filhas == ()
        assert folha.todas() == [folha]
        assert folha.abrange(folha)
        assert not folha.abrange(Categoria("Mercado"))

    def test_total_soma_so_o_tipo_pedido_da_propria_categoria(self) -> None:
        mercado, outra = Categoria("Mercado"), Categoria("Outra")
        lancamentos = [
            _gasto(30, mercado), _gasto(20, mercado), _gasto(99, outra),
            _gasto(500, mercado, TipoLancamento.CREDITO),
        ]
        assert mercado.total(lancamentos) == Decimal("50.00")
        assert mercado.total(lancamentos, TipoLancamento.CREDITO) == Decimal("500.00")

    def test_total_sem_lancamentos_e_zero(self) -> None:
        assert Categoria("Mercado").total([]) == Decimal("0.00")

    def test_identidade_por_id_guardado(self) -> None:
        a, b = Categoria("A"), Categoria("A")
        a.atribuir_id(1)
        b.atribuir_id(1)
        assert a.e_a_mesma(b)


class TestCategoriaComposta:
    """Composite: o nó responde às mesmas perguntas que a folha, somando as filhas."""

    def setup_method(self) -> None:
        self.alimentacao = CategoriaComposta("Alimentação")
        self.restaurantes = Categoria("Restaurantes")
        self.mercado = Categoria("Mercado")
        self.alimentacao.adicionar_filha(self.restaurantes)
        self.alimentacao.adicionar_filha(self.mercado)

    def test_total_do_no_soma_o_proprio_e_as_filhas(self) -> None:
        lancamentos = [
            _gasto(10, self.alimentacao), _gasto(40, self.restaurantes), _gasto(25, self.mercado),
            _gasto(999, Categoria("Transporte")),
        ]
        assert self.alimentacao.total(lancamentos) == Decimal("75.00")

    def test_total_da_folha_nao_inclui_o_pai(self) -> None:
        lancamentos = [_gasto(10, self.alimentacao), _gasto(40, self.restaurantes)]
        assert self.restaurantes.total(lancamentos) == Decimal("40.00")

    def test_total_percorre_varios_niveis(self) -> None:
        fast_food = Categoria("Fast food")
        sub = CategoriaComposta("Comer fora")
        self.alimentacao._filhas.remove(self.restaurantes)  # reorganiza a árvore do teste
        self.alimentacao.adicionar_filha(sub)
        sub.adicionar_filha(fast_food)
        assert self.alimentacao.total([_gasto(15, fast_food)]) == Decimal("15.00")

    def test_funciona_com_gerador(self) -> None:
        assert self.alimentacao.total(_gasto(v, self.mercado) for v in (1, 2)) == Decimal("3.00")

    def test_todas_lista_o_no_e_todos_os_descendentes(self) -> None:
        assert self.alimentacao.todas() == [self.alimentacao, self.restaurantes, self.mercado]

    def test_abrange_descendentes_mas_nao_o_contrario(self) -> None:
        assert self.alimentacao.abrange(self.mercado)
        assert not self.mercado.abrange(self.alimentacao)

    def test_caminho_mostra_a_hierarquia(self) -> None:
        assert self.restaurantes.caminho == "Alimentação / Restaurantes"
        assert self.restaurantes.pai is self.alimentacao

    def test_nao_aceita_categoria_que_ja_tem_pai(self) -> None:
        outra = CategoriaComposta("Outra")
        with pytest.raises(ValueError):
            outra.adicionar_filha(self.mercado)

    def test_nao_aceita_ciclo(self) -> None:
        with pytest.raises(ValueError):
            self.alimentacao.adicionar_filha(self.alimentacao)
        raiz = CategoriaComposta("Raiz")
        raiz.adicionar_filha(self.alimentacao)
        with pytest.raises(ValueError):
            self.alimentacao.adicionar_filha(raiz)

    def test_nao_aceita_nome_repetido_entre_irmas(self) -> None:
        with pytest.raises(ValueError):
            self.alimentacao.adicionar_filha(Categoria("mercado"))

    def test_nao_aceita_objeto_que_nao_e_categoria(self) -> None:
        with pytest.raises(TypeError):
            self.alimentacao.adicionar_filha("Mercado")

    def test_so_a_composta_aceita_filhas(self) -> None:
        assert not hasattr(Categoria("Folha"), "adicionar_filha")
        assert Categoria("Folha").agrupadora is False
        assert self.alimentacao.agrupadora is True
