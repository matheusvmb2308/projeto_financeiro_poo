import sqlite3

from financeiro.dominio.conta import Conta
from financeiro.dominio.dinheiro import de_centavos, para_centavos
from financeiro.dominio.repositorio_conta import ContaNaoEncontradaError, RepositorioConta


class RepositorioContaSQLite(RepositorioConta):

    def __init__(self, conexao: sqlite3.Connection) -> None:
        self._conexao = conexao

    def adicionar(self, conta: Conta) -> None:
        if conta.id is not None:
            raise ValueError("Conta já possui identidade")
        with self._conexao:
            cursor = self._conexao.execute(
                "INSERT INTO conta (nome, saldo_inicial_centavos) VALUES (?, ?)",
                (conta.nome, para_centavos(conta.saldo_inicial)),
            )
        conta.atribuir_id(cursor.lastrowid)

    def obter(self, id: int) -> Conta:
        linha = self._conexao.execute(
            "SELECT id, nome, saldo_inicial_centavos FROM conta WHERE id = ?", (id,)
        ).fetchone()
        if linha is None:
            raise ContaNaoEncontradaError(f"Conta {id} não encontrada")
        return self._reconstituir(linha)

    def listar(self) -> list[Conta]:
        linhas = self._conexao.execute(
            "SELECT id, nome, saldo_inicial_centavos FROM conta ORDER BY id"
        ).fetchall()
        return [self._reconstituir(linha) for linha in linhas]

    def atualizar(self, conta: Conta) -> None:
        with self._conexao:
            cursor = self._conexao.execute(
                "UPDATE conta SET nome = ?, saldo_inicial_centavos = ? WHERE id = ?",
                (conta.nome, para_centavos(conta.saldo_inicial), conta.id),
            )
        if conta.id is None or cursor.rowcount == 0:
            raise ContaNaoEncontradaError("Conta nunca foi adicionada")

    @staticmethod
    def _reconstituir(linha: tuple) -> Conta:
        id, nome, centavos = linha
        conta = Conta(nome, de_centavos(centavos))
        conta.atribuir_id(id)
        return conta
