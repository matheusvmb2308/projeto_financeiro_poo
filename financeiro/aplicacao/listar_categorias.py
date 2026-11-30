from financeiro.dominio.categoria import Categoria
from financeiro.dominio.repositorio_categoria import RepositorioCategoria


class ListarCategorias:
    """Caso de uso: todas as categorias, em qualquer nível da árvore, em ordem."""

    def __init__(self, repositorio_categoria: RepositorioCategoria) -> None:
        self._repositorio_categoria = repositorio_categoria

    def executar(self) -> list[Categoria]:
        return [c for raiz in self._repositorio_categoria.listar() for c in raiz.todas()]
