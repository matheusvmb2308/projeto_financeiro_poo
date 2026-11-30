import sqlite3

from financeiro.dominio.dinheiro import de_centavos, para_centavos
from financeiro.dominio.meta import Meta
from financeiro.dominio.repositorio_categoria import RepositorioCategoria
from financeiro.dominio.repositorio_meta import MetaNaoEncontradaError, RepositorioMeta

COLUNAS = "id, categoria_id, limite_centavos, mes, ano"


class RepositorioMetaSQLite(RepositorioMeta):

    def __init__(
        self, conexao: sqlite3.Connection, repositorio_categoria: RepositorioCategoria
    ) -> None:
        self._conexao = conexao
        self._repositorio_categoria = repositorio_categoria

    def adicionar(self, meta: Meta) -> None:
        if meta.id is not None:
            raise ValueError("Meta já possui identidade")
        if meta.categoria.id is None:
            raise ValueError("A categoria precisa ser guardada antes da meta")
        with self._conexao:
            cursor = self._conexao.execute(
                "INSERT INTO meta (categoria_id, limite_centavos, mes, ano) VALUES (?, ?, ?, ?)",
                (meta.categoria.id, para_centavos(meta.limite), meta.mes, meta.ano),
            )
        meta.atribuir_id(cursor.lastrowid)

    def obter(self, id: int) -> Meta:
        linha = self._conexao.execute(f"SELECT {COLUNAS} FROM meta WHERE id = ?", (id,)).fetchone()
        if linha is None:
            raise MetaNaoEncontradaError(f"Meta {id} não encontrada")
        return self._reconstituir([linha])[0]

    def listar(self) -> list[Meta]:
        linhas = self._conexao.execute(f"SELECT {COLUNAS} FROM meta ORDER BY id").fetchall()
        return self._reconstituir(linhas)

    def atualizar(self, meta: Meta) -> None:
        with self._conexao:
            cursor = self._conexao.execute(
                "UPDATE meta SET categoria_id = ?, limite_centavos = ?, mes = ?, ano = ? WHERE id = ?",
                (meta.categoria.id, para_centavos(meta.limite), meta.mes, meta.ano, meta.id),
            )
        if meta.id is None or cursor.rowcount == 0:
            raise MetaNaoEncontradaError("Meta nunca foi adicionada")

    def listar_por_periodo(self, mes: int, ano: int) -> list[Meta]:
        linhas = self._conexao.execute(
            f"SELECT {COLUNAS} FROM meta WHERE mes = ? AND ano = ? ORDER BY id", (mes, ano)
        ).fetchall()
        return self._reconstituir(linhas)

    def _reconstituir(self, linhas: list[tuple]) -> list[Meta]:
        metas = []
        categorias: dict[int, object] = {}
        for id, categoria_id, centavos, mes, ano in linhas:
            if categoria_id not in categorias:
                categorias[categoria_id] = self._repositorio_categoria.obter(categoria_id)
            meta = Meta(categorias[categoria_id], de_centavos(centavos), mes, ano)
            meta.atribuir_id(id)
            metas.append(meta)
        return metas
