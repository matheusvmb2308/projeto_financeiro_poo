from financeiro.dominio.meta import Meta
from financeiro.dominio.repositorio_meta import MetaNaoEncontradaError, RepositorioMeta


class RepositorioMetaMemoria(RepositorioMeta):

    def __init__(self) -> None:
        self._metas: dict[int, Meta] = {}
        self._proximo_id = 1

    def adicionar(self, meta: Meta) -> None:
        if meta.id is not None:
            raise ValueError("Meta já possui identidade")
        if meta.categoria.id is None:
            raise ValueError("A categoria precisa ser guardada antes da meta")
        meta.atribuir_id(self._proximo_id)
        self._metas[self._proximo_id] = meta
        self._proximo_id += 1

    def obter(self, id: int) -> Meta:
        if id not in self._metas:
            raise MetaNaoEncontradaError(f"Meta {id} não encontrada")
        return self._metas[id]

    def listar(self) -> list[Meta]:
        return list(self._metas.values())

    def atualizar(self, meta: Meta) -> None:
        if meta.id is None or meta.id not in self._metas:
            raise MetaNaoEncontradaError("Meta nunca foi adicionada")
        self._metas[meta.id] = meta

    def listar_por_periodo(self, mes: int, ano: int) -> list[Meta]:
        return [m for m in self._metas.values() if (m.mes, m.ano) == (mes, ano)]
