from abc import ABC, abstractmethod

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.erros import ErroDeDominio


class CategoriaNaoEncontradaError(ErroDeDominio):
    pass


class RepositorioCategoria(ABC):
    """Guarda a árvore de categorias. Guardar uma categoria é guardar também as
    subcategorias que estiverem abaixo dela."""

    @abstractmethod
    def adicionar(self, categoria: Categoria) -> None:
        """Guarda uma categoria nova (e as filhas dela), atribuindo as identidades.
        Se ela tiver um pai, o pai precisa já ter sido guardado."""

    @abstractmethod
    def obter(self, id: int) -> Categoria:
        """Devolve a categoria com `id`, já com as filhas, em qualquer nível da árvore."""

    @abstractmethod
    def listar(self) -> list[Categoria]:
        """Devolve as categorias de nível mais alto (cada uma com a sua árvore)."""

    @abstractmethod
    def atualizar(self, categoria: Categoria) -> None:
        """Registra o nome da categoria e das filhas; filhas novas ganham identidade."""

    @abstractmethod
    def buscar_por_nome(self, nome: str) -> Categoria | None:
        """Primeira categoria (em qualquer nível) com esse nome, sem diferenciar
        maiúsculas de minúsculas. `None` se não existir."""
