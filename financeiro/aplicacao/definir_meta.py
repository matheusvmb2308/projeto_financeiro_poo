from decimal import Decimal

from financeiro.dominio.meta import Meta
from financeiro.dominio.repositorio_categoria import RepositorioCategoria
from financeiro.dominio.repositorio_meta import RepositorioMeta


class DefinirMeta:
    """Caso de uso: definir o limite de gasto de uma categoria em um mês."""

    def __init__(
        self, repositorio_meta: RepositorioMeta, repositorio_categoria: RepositorioCategoria
    ) -> None:
        self._repositorio_meta = repositorio_meta
        self._repositorio_categoria = repositorio_categoria

    def executar(
        self, categoria_id: int, limite: Decimal | int | float | str, mes: int, ano: int
    ) -> Meta:
        categoria = self._repositorio_categoria.obter(categoria_id)
        meta = Meta(categoria, limite, mes, ano)
        for existente in self._repositorio_meta.listar_por_periodo(mes, ano):
            if existente.categoria.e_a_mesma(categoria):
                raise ValueError(f"Já existe uma meta para '{categoria.nome}' em {mes:02d}/{ano}")
        self._repositorio_meta.adicionar(meta)
        return meta
