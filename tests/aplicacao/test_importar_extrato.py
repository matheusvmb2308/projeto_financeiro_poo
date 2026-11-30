import pytest

from financeiro.aplicacao.importar_extrato import CATEGORIA_PADRAO, ImportarExtrato
from financeiro.aplicacao.importador import OrigemExtrato
from financeiro.dominio.eventos import ExtratoImportado, LancamentoRegistrado
from tests.aplicacao.dubles import (
    BarramentoEspiao, FabricaImportadorFalsa, FabricaLeitorFalsa, LeitorFalso,
)


def _caso(infra, linhas):
    barramento, leitor = BarramentoEspiao(), LeitorFalso(linhas)
    caso = ImportarExtrato(
        infra.lancamentos, infra.contas, infra.categorias,
        FabricaLeitorFalsa(leitor), FabricaImportadorFalsa(), barramento,
    )
    return caso, barramento, leitor


class TestImportarExtrato:
    """Leitor e importador são dublês: o caso de uso não sabe de arquivo nem de banco."""

    def test_le_converte_guarda_e_anuncia(self, infra, conta) -> None:
        caso, barramento, leitor = _caso(infra, [{"d": "A", "v": "10"}, {"d": "B", "v": "20"}])
        importados = caso.executar("x.csv", OrigemExtrato.BANCO_A, conta.id)
        assert leitor.lido == "x.csv"
        assert [l.id for l in importados] == [l.id for l in infra.lancamentos.listar()]
        tipos = [type(e) for e in barramento.publicados]
        assert tipos == [LancamentoRegistrado, LancamentoRegistrado, ExtratoImportado]
        assert barramento.publicados[-1] == ExtratoImportado(conta.id, "banco_a", 2)

    def test_cria_a_categoria_padrao_uma_unica_vez(self, infra, conta) -> None:
        caso, _, _ = _caso(infra, [{"d": "A", "v": "10"}])
        caso.executar("x.csv", OrigemExtrato.BANCO_A, conta.id)
        caso.executar("x.csv", OrigemExtrato.BANCO_A, conta.id)
        assert [c.nome for c in infra.categorias.listar()] == [CATEGORIA_PADRAO]

    def test_usa_a_categoria_escolhida(self, infra, conta, categoria) -> None:
        caso, _, _ = _caso(infra, [{"d": "A", "v": "10"}])
        [lanc] = caso.executar("x.csv", OrigemExtrato.BANCO_A, conta.id, categoria.id)
        assert lanc.categoria.id == categoria.id

    def test_uma_linha_invalida_nao_guarda_nada_nem_anuncia(self, infra, conta) -> None:
        caso, barramento, _ = _caso(infra, [{"d": "Boa", "v": "10"}, {"d": "Ruim", "v": "-5"}])
        with pytest.raises(ValueError, match="Linha 2"):
            caso.executar("x.csv", OrigemExtrato.BANCO_A, conta.id)
        assert infra.lancamentos.listar() == []
        assert barramento.publicados == []

    def test_arquivo_vazio_importa_zero(self, infra, conta) -> None:
        caso, barramento, _ = _caso(infra, [])
        assert caso.executar("x.csv", OrigemExtrato.BANCO_A, conta.id) == []
        assert barramento.publicados == [ExtratoImportado(conta.id, "banco_a", 0)]
