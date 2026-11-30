from financeiro.dominio.categoria import Categoria, CategoriaComposta
from financeiro.dominio.repositorio_categoria import RepositorioCategoria


class CadastrarCategoria:
    """Caso de uso: criar uma categoria, na raiz ou dentro de uma categoria agrupadora."""

    def __init__(self, repositorio_categoria: RepositorioCategoria) -> None:
        self._repositorio_categoria = repositorio_categoria

    def executar(
        self, nome: str, pai_id: int | None = None, agrupadora: bool = False
    ) -> Categoria:
        categoria = CategoriaComposta(nome) if agrupadora else Categoria(nome)
        if pai_id is None:
            self._repositorio_categoria.adicionar(categoria)
            return categoria
        pai = self._repositorio_categoria.obter(pai_id)
        if not isinstance(pai, CategoriaComposta):
            raise ValueError(f"'{pai.nome}' não é uma categoria agrupadora e não aceita subcategorias")
        pai.adicionar_filha(categoria)
        self._repositorio_categoria.atualizar(pai)
        return categoria
