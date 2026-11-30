import sqlite3
from dataclasses import dataclass

import pytest

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conta import Conta
from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.repositorio_categoria import RepositorioCategoria
from financeiro.dominio.repositorio_conta import RepositorioConta
from financeiro.dominio.repositorio_fechamento import RepositorioFechamento
from financeiro.dominio.repositorio_lancamento import RepositorioLancamento
from financeiro.dominio.repositorio_meta import RepositorioMeta
from financeiro.dominio.tipo_lancamento import TipoLancamento
from financeiro.infraestrutura.esquema_sqlite import criar_esquema
from financeiro.infraestrutura.repositorio_categoria_memoria import RepositorioCategoriaMemoria
from financeiro.infraestrutura.repositorio_categoria_sqlite import RepositorioCategoriaSQLite
from financeiro.infraestrutura.repositorio_conta_memoria import RepositorioContaMemoria
from financeiro.infraestrutura.repositorio_conta_sqlite import RepositorioContaSQLite
from financeiro.infraestrutura.repositorio_fechamento_memoria import RepositorioFechamentoMemoria
from financeiro.infraestrutura.repositorio_fechamento_sqlite import RepositorioFechamentoSQLite
from financeiro.infraestrutura.repositorio_lancamento_memoria import RepositorioLancamentoMemoria
from financeiro.infraestrutura.repositorio_lancamento_sqlite import RepositorioLancamentoSQLite
from financeiro.infraestrutura.repositorio_meta_memoria import RepositorioMetaMemoria
from financeiro.infraestrutura.repositorio_meta_sqlite import RepositorioMetaSQLite


@dataclass
class Infra:
    contas: RepositorioConta
    categorias: RepositorioCategoria
    lancamentos: RepositorioLancamento
    metas: RepositorioMeta
    fechamentos: RepositorioFechamento


def montar_infra_sqlite(conexao: sqlite3.Connection) -> Infra:
    criar_esquema(conexao)
    contas = RepositorioContaSQLite(conexao)
    categorias = RepositorioCategoriaSQLite(conexao)
    lancamentos = RepositorioLancamentoSQLite(conexao, contas, categorias)
    return Infra(
        contas, categorias, lancamentos,
        RepositorioMetaSQLite(conexao, categorias),
        RepositorioFechamentoSQLite(conexao, lancamentos),
    )


@pytest.fixture(params=["memoria", "sqlite"])
def infra(request: pytest.FixtureRequest) -> Infra:
    """Um único contrato, várias implementações: os testes rodam em todas."""
    if request.param == "memoria":
        return Infra(
            RepositorioContaMemoria(), RepositorioCategoriaMemoria(),
            RepositorioLancamentoMemoria(), RepositorioMetaMemoria(), RepositorioFechamentoMemoria(),
        )
    return montar_infra_sqlite(sqlite3.connect(":memory:"))


@pytest.fixture
def conta(infra: Infra) -> Conta:
    conta = Conta("Corrente", 100)
    infra.contas.adicionar(conta)
    return conta


@pytest.fixture
def categoria(infra: Infra) -> Categoria:
    categoria = Categoria("Mercado")
    infra.categorias.adicionar(categoria)
    return categoria


def novo_lancamento(
    conta: Conta, categoria: Categoria, valor="10.00", data="05/11/2026",
    tipo=TipoLancamento.DEBITO, descricao="Compra",
) -> Lancamento:
    return Lancamento(descricao, valor, data, categoria, conta, tipo)
