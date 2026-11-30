"""Os dados sobrevivem a um reinício: arquivo real, conexão fechada e aberta de novo."""

import sqlite3
from decimal import Decimal
from pathlib import Path

import pytest

from financeiro.composicao import montar_aplicacao
from financeiro.dominio.categoria import Categoria, CategoriaComposta
from financeiro.dominio.conta import Conta
from financeiro.infraestrutura.esquema_sqlite import criar_esquema, intervalo_do_mes
from tests.conftest import montar_infra_sqlite, novo_lancamento


def _abrir(caminho: Path):
    conexao = sqlite3.connect(caminho)
    return conexao, montar_infra_sqlite(conexao)


def test_dados_principais_sobrevivem_ao_reinicio(tmp_path: Path) -> None:
    arquivo = tmp_path / "financeiro.db"
    conexao, infra = _abrir(arquivo)
    conta = Conta("Corrente", "1500.75")
    infra.contas.adicionar(conta)
    alimentacao = CategoriaComposta("Alimentação")
    mercado = Categoria("Mercado")
    alimentacao.adicionar_filha(mercado)
    infra.categorias.adicionar(alimentacao)
    lanc = novo_lancamento(conta, mercado, valor="33.33", descricao="Feira")
    infra.lancamentos.adicionar(lanc)
    conexao.close()

    conexao, infra = _abrir(arquivo)
    [conta_lida] = infra.contas.listar()
    [lanc_lido] = infra.lancamentos.listar()
    assert conta_lida.saldo_inicial == Decimal("1500.75")
    assert (lanc_lido.descricao, lanc_lido.valor) == ("Feira", Decimal("33.33"))
    assert lanc_lido.categoria.caminho == "Alimentação / Mercado"
    conexao.close()


def test_aplicacao_montada_de_novo_enxerga_o_que_foi_guardado(tmp_path: Path) -> None:
    arquivo = str(tmp_path / "financeiro.db")
    app = montar_aplicacao("sqlite", arquivo)
    conta = app.cadastrar_conta.executar("Corrente", 100)
    categoria = app.cadastrar_categoria.executar("Lazer")
    app.registrar_lancamento.executar("Cinema", 40, "20/11/2026", categoria.id, conta.id, "debito")

    outra = montar_aplicacao("sqlite", arquivo)
    [conta_lida] = outra.listar_contas.executar()
    assert outra.consultar_saldo.executar(conta_lida.id) == Decimal("60.00")


def test_valores_sao_guardados_em_centavos_inteiros_sem_erro_de_ponto_flutuante() -> None:
    conexao = sqlite3.connect(":memory:")
    infra = montar_infra_sqlite(conexao)
    conta, categoria = Conta("C"), Categoria("X")
    infra.contas.adicionar(conta)
    infra.categorias.adicionar(categoria)
    infra.lancamentos.adicionar(novo_lancamento(conta, categoria, valor="0.10"))
    infra.lancamentos.adicionar(novo_lancamento(conta, categoria, valor="0.20"))
    (centavos,) = conexao.execute("SELECT SUM(valor_centavos) FROM lancamento").fetchone()
    assert centavos == 30
    assert conta.calcular_saldo(infra.lancamentos.listar()) == Decimal("-0.30")


def test_banco_recusa_lancamento_de_conta_inexistente() -> None:
    conexao = sqlite3.connect(":memory:")
    criar_esquema(conexao)
    with pytest.raises(sqlite3.IntegrityError):
        conexao.execute(
            "INSERT INTO lancamento (descricao, valor_centavos, data, tipo, conta_id, categoria_id) "
            "VALUES ('x', 100, '2026-11-01', 'debito', 99, 99)"
        )


def test_banco_recusa_valor_zero_e_tipo_invalido() -> None:
    conexao = sqlite3.connect(":memory:")
    criar_esquema(conexao)
    conexao.execute("INSERT INTO conta (nome, saldo_inicial_centavos) VALUES ('c', 0)")
    conexao.execute("INSERT INTO categoria (nome) VALUES ('x')")
    for valor, tipo in [(0, "debito"), (100, "outro")]:
        with pytest.raises(sqlite3.IntegrityError):
            conexao.execute(
                "INSERT INTO lancamento (descricao, valor_centavos, data, tipo, conta_id, categoria_id) "
                f"VALUES ('x', {valor}, '2026-11-01', '{tipo}', 1, 1)"
            )


def test_esquema_pode_ser_criado_duas_vezes() -> None:
    conexao = sqlite3.connect(":memory:")
    criar_esquema(conexao)
    criar_esquema(conexao)


@pytest.mark.parametrize("mes,ano,esperado", [
    (11, 2026, ("2026-11-01", "2026-12-01")),
    (12, 2026, ("2026-12-01", "2027-01-01")),
    (1, 2027, ("2027-01-01", "2027-02-01")),
])
def test_intervalo_do_mes(mes, ano, esperado) -> None:
    assert intervalo_do_mes(mes, ano) == esperado
