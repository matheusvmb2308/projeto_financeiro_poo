import sqlite3

from financeiro.dominio.fechamento import Fechamento, StatusFechamento
from financeiro.dominio.repositorio_fechamento import (
    FechamentoNaoEncontradoError,
    RepositorioFechamento,
)
from financeiro.dominio.repositorio_lancamento import RepositorioLancamento
from financeiro.infraestrutura.repositorio_fechamento_memoria import validar_lancamentos_guardados


class RepositorioFechamentoSQLite(RepositorioFechamento):
    """O fechamento guarda mês, ano e estado; os lançamentos dele ficam em uma tabela de
    ligação (`fechamento_lancamento`), porque são **referenciados**, não copiados."""

    def __init__(
        self, conexao: sqlite3.Connection, repositorio_lancamento: RepositorioLancamento
    ) -> None:
        self._conexao = conexao
        self._repositorio_lancamento = repositorio_lancamento

    def adicionar(self, fechamento: Fechamento) -> None:
        if fechamento.id is not None:
            raise ValueError("Fechamento já possui identidade")
        validar_lancamentos_guardados(fechamento)
        with self._conexao:
            cursor = self._conexao.execute(
                "INSERT INTO fechamento (mes, ano, status) VALUES (?, ?, ?)",
                (fechamento.mes, fechamento.ano, fechamento.status.value),
            )
            self._gravar_ligacoes(cursor.lastrowid, fechamento)
        fechamento.atribuir_id(cursor.lastrowid)

    def _gravar_ligacoes(self, fechamento_id: int, fechamento: Fechamento) -> None:
        self._conexao.execute(
            "DELETE FROM fechamento_lancamento WHERE fechamento_id = ?", (fechamento_id,)
        )
        self._conexao.executemany(
            "INSERT INTO fechamento_lancamento (fechamento_id, lancamento_id) VALUES (?, ?)",
            [(fechamento_id, l.id) for l in fechamento.lancamentos],
        )

    def obter(self, id: int) -> Fechamento:
        linha = self._conexao.execute(
            "SELECT id, mes, ano, status FROM fechamento WHERE id = ?", (id,)
        ).fetchone()
        if linha is None:
            raise FechamentoNaoEncontradoError(f"Fechamento {id} não encontrado")
        return self._reconstituir(linha)

    def listar(self) -> list[Fechamento]:
        linhas = self._conexao.execute(
            "SELECT id, mes, ano, status FROM fechamento ORDER BY id"
        ).fetchall()
        return [self._reconstituir(linha) for linha in linhas]

    def atualizar(self, fechamento: Fechamento) -> None:
        if fechamento.id is None:
            raise FechamentoNaoEncontradoError("Fechamento nunca foi adicionado")
        validar_lancamentos_guardados(fechamento)
        with self._conexao:
            cursor = self._conexao.execute(
                "UPDATE fechamento SET mes = ?, ano = ?, status = ? WHERE id = ?",
                (fechamento.mes, fechamento.ano, fechamento.status.value, fechamento.id),
            )
            if cursor.rowcount == 0:
                raise FechamentoNaoEncontradoError("Fechamento nunca foi adicionado")
            self._gravar_ligacoes(fechamento.id, fechamento)

    def listar_por_periodo(self, mes: int, ano: int) -> list[Fechamento]:
        linhas = self._conexao.execute(
            "SELECT id, mes, ano, status FROM fechamento WHERE mes = ? AND ano = ? ORDER BY id",
            (mes, ano),
        ).fetchall()
        return [self._reconstituir(linha) for linha in linhas]

    def _reconstituir(self, linha: tuple) -> Fechamento:
        id, mes, ano, status = linha
        fechamento = Fechamento(mes, ano)
        ids = self._conexao.execute(
            "SELECT lancamento_id FROM fechamento_lancamento "
            "WHERE fechamento_id = ? ORDER BY lancamento_id",
            (id,),
        ).fetchall()
        for (lancamento_id,) in ids:
            fechamento.adicionar_lancamento(self._repositorio_lancamento.obter(lancamento_id))
        if StatusFechamento(status) is StatusFechamento.FECHADO:
            fechamento.fechar()  # o estado é restaurado pelas transições válidas
        fechamento.atribuir_id(id)
        return fechamento
