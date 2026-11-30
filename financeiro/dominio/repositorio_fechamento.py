from abc import ABC, abstractmethod

from financeiro.dominio.erros import ErroDeDominio
from financeiro.dominio.fechamento import Fechamento


class FechamentoNaoEncontradoError(ErroDeDominio):
    pass


class RepositorioFechamento(ABC):

    @abstractmethod
    def adicionar(self, fechamento: Fechamento) -> None:
        """Guarda um fechamento novo. Os lançamentos dele já precisam ter sido guardados."""

    @abstractmethod
    def obter(self, id: int) -> Fechamento: ...

    @abstractmethod
    def listar(self) -> list[Fechamento]: ...

    @abstractmethod
    def atualizar(self, fechamento: Fechamento) -> None:
        """Registra o estado e os lançamentos do fechamento."""

    @abstractmethod
    def listar_por_periodo(self, mes: int, ano: int) -> list[Fechamento]:
        """Os fechamentos de um mês/ano, por ordem de identidade."""
