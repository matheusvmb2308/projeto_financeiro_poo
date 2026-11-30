from decimal import Decimal

import pytest

from financeiro.aplicacao.registrar_lancamento import RegistrarLancamento
from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conta import Conta
from financeiro.dominio.eventos import LancamentoRegistrado
from financeiro.dominio.repositorio_categoria import CategoriaNaoEncontradaError
from financeiro.dominio.repositorio_conta import ContaNaoEncontradaError
from financeiro.dominio.tipo_lancamento import TipoLancamento
from tests.aplicacao.dubles import BarramentoEspiao


@pytest.fixture
def caso(infra, conta, categoria):
    barramento = BarramentoEspiao()
    return RegistrarLancamento(infra.lancamentos, infra.contas, infra.categorias, barramento), barramento


class TestRegistrarLancamento:
    """Testa quem PUBLICA o evento: o barramento é um dublê que só anota."""

    def test_guarda_o_lancamento(self, infra, conta, categoria, caso) -> None:
        executar, _ = caso
        lanc = executar.executar("Feira", "25.50", "05/11/2026", categoria.id, conta.id, "debito")
        assert infra.lancamentos.obter(lanc.id).valor == Decimal("25.50")

    def test_publica_um_fato_com_identificadores(self, conta, categoria, caso) -> None:
        executar, barramento = caso
        lanc = executar.executar("Feira", "25.50", "05/11/2026", categoria.id, conta.id, "debito")
        [evento] = barramento.publicados
        assert isinstance(evento, LancamentoRegistrado)
        assert (evento.lancamento_id, evento.conta_id, evento.categoria_id) == (lanc.id, conta.id, categoria.id)
        assert (evento.tipo, evento.valor) == (TipoLancamento.DEBITO, Decimal("25.50"))

    def test_nao_publica_nada_se_o_lancamento_for_invalido(self, infra, conta, categoria, caso) -> None:
        executar, barramento = caso
        with pytest.raises(ValueError):
            executar.executar("Feira", "-1", "05/11/2026", categoria.id, conta.id, "debito")
        assert barramento.publicados == [] and infra.lancamentos.listar() == []

    def test_conta_inexistente(self, categoria, caso) -> None:
        executar, barramento = caso
        with pytest.raises(ContaNaoEncontradaError):
            executar.executar("x", "1", "05/11/2026", categoria.id, 99, "debito")
        assert barramento.publicados == []

    def test_categoria_inexistente(self, conta, caso) -> None:
        executar, _ = caso
        with pytest.raises(CategoriaNaoEncontradaError):
            executar.executar("x", "1", "05/11/2026", 99, conta.id, "debito")
