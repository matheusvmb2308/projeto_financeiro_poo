from abc import ABC, abstractmethod

from financeiro.dominio.erros import ErroDeDominio
from financeiro.dominio.meta import Meta


class MetaNaoEncontradaError(ErroDeDominio):
    pass


class RepositorioMeta(ABC):

    @abstractmethod
    def adicionar(self, meta: Meta) -> None:
        """Guarda uma meta nova. A categoria dela já precisa ter sido guardada."""

    @abstractmethod
    def obter(self, id: int) -> Meta: ...

    @abstractmethod
    def listar(self) -> list[Meta]: ...

    @abstractmethod
    def atualizar(self, meta: Meta) -> None: ...

    @abstractmethod
    def listar_por_periodo(self, mes: int, ano: int) -> list[Meta]:
        """As metas de um mês/ano, por ordem de identidade."""
