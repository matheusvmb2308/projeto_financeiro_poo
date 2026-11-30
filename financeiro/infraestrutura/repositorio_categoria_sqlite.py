import sqlite3

from financeiro.dominio.categoria import Categoria, CategoriaComposta
from financeiro.dominio.repositorio_categoria import (
    CategoriaNaoEncontradaError,
    RepositorioCategoria,
)


class RepositorioCategoriaSQLite(RepositorioCategoria):
    """Guarda a árvore em uma tabela só, com `pai_id`. Ler é reconstruir a árvore:
    carrega todas as linhas, cria folhas e nós, e liga cada filha ao seu pai."""

    def __init__(self, conexao: sqlite3.Connection) -> None:
        self._conexao = conexao

    def adicionar(self, categoria: Categoria) -> None:
        if categoria.id is not None:
            raise ValueError("Categoria já possui identidade")
        if categoria.pai is not None and categoria.pai.id is None:
            raise ValueError("A categoria pai precisa ser guardada antes")
        self._gravar_arvore(categoria)

    def atualizar(self, categoria: Categoria) -> None:
        if categoria.id is None:
            raise CategoriaNaoEncontradaError("Categoria nunca foi adicionada")
        self._gravar_arvore(categoria)

    def _gravar_arvore(self, categoria: Categoria) -> None:
        atribuicoes: list[tuple[Categoria, int]] = []
        pai_id = categoria.pai.id if categoria.pai is not None else None
        with self._conexao:  # uma transação: a árvore inteira ou nada
            self._gravar(categoria, pai_id, atribuicoes)
        for item, id in atribuicoes:  # só depois do commit: sem identidade pela metade
            item.atribuir_id(id)

    def _gravar(
        self, categoria: Categoria, pai_id: int | None, atribuicoes: list[tuple[Categoria, int]]
    ) -> None:
        if categoria.id is None:
            cursor = self._conexao.execute(
                "INSERT INTO categoria (nome, agrupadora, pai_id) VALUES (?, ?, ?)",
                (categoria.nome, int(categoria.agrupadora), pai_id),
            )
            id = cursor.lastrowid
            atribuicoes.append((categoria, id))
        else:
            cursor = self._conexao.execute(
                "UPDATE categoria SET nome = ?, agrupadora = ?, pai_id = ? WHERE id = ?",
                (categoria.nome, int(categoria.agrupadora), pai_id, categoria.id),
            )
            if cursor.rowcount == 0:
                raise CategoriaNaoEncontradaError("Categoria nunca foi adicionada")
            id = categoria.id
        for filha in categoria.filhas:
            self._gravar(filha, id, atribuicoes)

    def _carregar(self) -> dict[int, Categoria]:
        linhas = self._conexao.execute(
            "SELECT id, nome, agrupadora, pai_id FROM categoria ORDER BY id"
        ).fetchall()
        por_id: dict[int, Categoria] = {}
        for id, nome, agrupadora, _ in linhas:
            categoria = CategoriaComposta(nome) if agrupadora else Categoria(nome)
            categoria.atribuir_id(id)
            por_id[id] = categoria
        for id, _, _, pai_id in linhas:
            if pai_id is not None:
                pai = por_id[pai_id]
                if not isinstance(pai, CategoriaComposta):
                    raise ValueError(f"A categoria {pai_id} tem filhas, mas não é agrupadora")
                pai.adicionar_filha(por_id[id])
        return por_id

    def obter(self, id: int) -> Categoria:
        categorias = self._carregar()
        if id not in categorias:
            raise CategoriaNaoEncontradaError(f"Categoria {id} não encontrada")
        return categorias[id]

    def listar(self) -> list[Categoria]:
        return [c for c in self._carregar().values() if c.pai is None]

    def buscar_por_nome(self, nome: str) -> Categoria | None:
        for categoria in self._carregar().values():
            if categoria.nome.casefold() == nome.strip().casefold():
                return categoria
        return None
