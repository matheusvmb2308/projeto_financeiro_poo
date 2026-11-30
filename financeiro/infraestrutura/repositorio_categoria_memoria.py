from financeiro.dominio.categoria import Categoria
from financeiro.dominio.repositorio_categoria import (
    CategoriaNaoEncontradaError,
    RepositorioCategoria,
)


class RepositorioCategoriaMemoria(RepositorioCategoria):

    def __init__(self) -> None:
        self._categorias: dict[int, Categoria] = {}
        self._proximo_id = 1

    def _guardar_arvore(self, categoria: Categoria) -> None:
        # `todas()` devolve o pai antes das filhas; quem já tem identidade só é regravado.
        for item in categoria.todas():
            if item.id is None:
                item.atribuir_id(self._proximo_id)
                self._proximo_id += 1
            self._categorias[item.id] = item

    def adicionar(self, categoria: Categoria) -> None:
        if categoria.id is not None:
            raise ValueError("Categoria já possui identidade")
        if categoria.pai is not None and categoria.pai.id is None:
            raise ValueError("A categoria pai precisa ser guardada antes")
        self._guardar_arvore(categoria)

    def obter(self, id: int) -> Categoria:
        if id not in self._categorias:
            raise CategoriaNaoEncontradaError(f"Categoria {id} não encontrada")
        return self._categorias[id]

    def listar(self) -> list[Categoria]:
        return [c for _, c in sorted(self._categorias.items()) if c.pai is None]

    def atualizar(self, categoria: Categoria) -> None:
        if categoria.id is None or categoria.id not in self._categorias:
            raise CategoriaNaoEncontradaError("Categoria nunca foi adicionada")
        self._guardar_arvore(categoria)

    def buscar_por_nome(self, nome: str) -> Categoria | None:
        for _, categoria in sorted(self._categorias.items()):
            if categoria.nome.casefold() == nome.strip().casefold():
                return categoria
        return None
