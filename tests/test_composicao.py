from decimal import Decimal

import pytest

from financeiro.aplicacao.exportador_relatorio import FormatoRelatorio
from financeiro.composicao import montar_aplicacao


@pytest.mark.parametrize("armazenamento", ["memoria", "sqlite"])
def test_aplicacao_montada_executa_o_fluxo_completo(armazenamento: str, tmp_path) -> None:
    app = montar_aplicacao(armazenamento)
    conta = app.cadastrar_conta.executar("Corrente", 500)
    pai = app.cadastrar_categoria.executar("Alimentação", agrupadora=True)
    mercado = app.cadastrar_categoria.executar("Mercado", pai_id=pai.id)
    app.registrar_lancamento.executar("Feira", "80.25", "05/11/2026", mercado.id, conta.id, "debito")
    assert app.consultar_saldo.executar(conta.id) == Decimal("419.75")
    app.fechar_periodo.executar(11, 2026)
    resumo = app.consultar_extrato.executar(11, 2026).resumo()
    assert resumo["total_debitos"] == Decimal("80.25")
    destino = str(tmp_path / "r.csv")
    assert app.gerar_relatorio_mensal.executar(11, 2026, FormatoRelatorio.CSV, destino) == destino


def test_armazenamento_desconhecido() -> None:
    with pytest.raises(ValueError):
        montar_aplicacao("nuvem")


def test_cada_montagem_tem_o_seu_proprio_estado() -> None:
    a, b = montar_aplicacao("memoria"), montar_aplicacao("memoria")
    a.cadastrar_conta.executar("So na A")
    assert b.listar_contas.executar() == []
