import pytest

from financeiro.composicao import montar_aplicacao
from financeiro.entrada.cenario import CENARIOS


@pytest.mark.parametrize("armazenamento", ["memoria", "sqlite"])
@pytest.mark.parametrize("nome", list(CENARIOS))
def test_cada_cenario_roda_nas_duas_configuracoes(nome, armazenamento) -> None:
    saidas: list[str] = []
    CENARIOS[nome](montar_aplicacao(armazenamento, registrar=lambda m: None), saidas.append)
    assert saidas


@pytest.mark.parametrize("armazenamento", ["memoria", "sqlite"])
def test_cenario_do_mes_alerta_e_fecha(armazenamento) -> None:
    saidas: list[str] = []
    CENARIOS["mes"](montar_aplicacao(armazenamento), saidas.append)
    texto = "\n".join(saidas)
    assert "ALERTA: Meta estourada em Alimentação" in texto
    assert "Saldo da conta: R$ 3350.00" in texto
    assert "fechado" in texto


def test_cenario_de_importacao_mostra_o_tudo_ou_nada() -> None:
    saidas: list[str] = []
    CENARIOS["importacao"](montar_aplicacao("memoria"), saidas.append)
    texto = "\n".join(saidas)
    assert "Importados 3 lançamentos" in texto and "Importação recusada: Linha 2" in texto
    assert "Lançamentos na conta depois da falha: 3" in texto
