import sqlite3

from financeiro.dominio.dinheiro import de_centavos, para_centavos
from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.repositorio_categoria import RepositorioCategoria
from financeiro.dominio.repositorio_conta import RepositorioConta
from financeiro.dominio.repositorio_lancamento import (
    LancamentoNaoEncontradoError,
    RepositorioLancamento,
)
from financeiro.infraestrutura.esquema_sqlite import intervalo_do_mes
from financeiro.infraestrutura.repositorio_lancamento_memoria import validar_lancamento_novo

COLUNAS = "id, descricao, valor_centavos, data, tipo, conta_id, categoria_id"


class RepositorioLancamentoSQLite(RepositorioLancamento):
    """A conta e a categoria de cada lançamento são guardadas por `id` (chave
    estrangeira); ao ler, o repositório as busca nos repositórios delas."""

    def __init__(
        self,
        conexao: sqlite3.Connection,
        repositorio_conta: RepositorioConta,
        repositorio_categoria: RepositorioCategoria,
    ) -> None:
        self._conexao = conexao
        self._repositorio_conta = repositorio_conta
        self._repositorio_categoria = repositorio_categoria

    def adicionar(self, lancamento: Lancamento) -> None:
        self.adicionar_varios([lancamento])

    def adicionar_varios(self, lancamentos: list[Lancamento]) -> None:
        for lancamento in lancamentos:
            validar_lancamento_novo(lancamento)
        if len({id(l) for l in lancamentos}) != len(lancamentos):
            raise ValueError("O mesmo lançamento aparece mais de uma vez")
        with self._conexao:  # uma transação: todos ou nenhum
            ids = [self._inserir(lancamento) for lancamento in lancamentos]
        for lancamento, novo_id in zip(lancamentos, ids):
            lancamento.atribuir_id(novo_id)

    def _inserir(self, lancamento: Lancamento) -> int:
        cursor = self._conexao.execute(
            "INSERT INTO lancamento (descricao, valor_centavos, data, tipo, conta_id, categoria_id) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                lancamento.descricao,
                para_centavos(lancamento.valor),
                lancamento.data.isoformat(),
                lancamento.tipo.value,
                lancamento.conta.id,
                lancamento.categoria.id,
            ),
        )
        return cursor.lastrowid

    def obter(self, id: int) -> Lancamento:
        linha = self._conexao.execute(
            f"SELECT {COLUNAS} FROM lancamento WHERE id = ?", (id,)
        ).fetchone()
        if linha is None:
            raise LancamentoNaoEncontradoError(f"Lançamento {id} não encontrado")
        return self._reconstituir([linha])[0]

    def listar(self) -> list[Lancamento]:
        linhas = self._conexao.execute(f"SELECT {COLUNAS} FROM lancamento ORDER BY id").fetchall()
        return self._reconstituir(linhas)

    def atualizar(self, lancamento: Lancamento) -> None:
        with self._conexao:
            cursor = self._conexao.execute(
                "UPDATE lancamento SET descricao = ?, valor_centavos = ?, data = ?, tipo = ?, "
                "conta_id = ?, categoria_id = ? WHERE id = ?",
                (
                    lancamento.descricao,
                    para_centavos(lancamento.valor),
                    lancamento.data.isoformat(),
                    lancamento.tipo.value,
                    lancamento.conta.id,
                    lancamento.categoria.id,
                    lancamento.id,
                ),
            )
        if lancamento.id is None or cursor.rowcount == 0:
            raise LancamentoNaoEncontradoError("Lançamento nunca foi adicionado")

    def listar_por_conta(self, conta_id: int) -> list[Lancamento]:
        linhas = self._conexao.execute(
            f"SELECT {COLUNAS} FROM lancamento WHERE conta_id = ? ORDER BY id", (conta_id,)
        ).fetchall()
        return self._reconstituir(linhas)

    def listar_por_periodo(self, mes: int, ano: int) -> list[Lancamento]:
        inicio, fim = intervalo_do_mes(mes, ano)
        linhas = self._conexao.execute(
            f"SELECT {COLUNAS} FROM lancamento WHERE data >= ? AND data < ? ORDER BY data, id",
            (inicio, fim),
        ).fetchall()
        return self._reconstituir(linhas)

    def _reconstituir(self, linhas: list[tuple]) -> list[Lancamento]:
        contas: dict[int, object] = {}
        categorias: dict[int, object] = {}
        lancamentos = []
        for id, descricao, centavos, data, tipo, conta_id, categoria_id in linhas:
            if conta_id not in contas:
                contas[conta_id] = self._repositorio_conta.obter(conta_id)
            if categoria_id not in categorias:
                categorias[categoria_id] = self._repositorio_categoria.obter(categoria_id)
            lancamento = Lancamento(
                descricao,
                de_centavos(centavos),
                data,
                categorias[categoria_id],
                contas[conta_id],
                tipo,
            )
            lancamento.atribuir_id(id)
            lancamentos.append(lancamento)
        return lancamentos
