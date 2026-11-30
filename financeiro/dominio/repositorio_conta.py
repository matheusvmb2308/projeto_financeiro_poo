from abc import ABC, abstractmethod

from financeiro.dominio.conta import Conta
from financeiro.dominio.erros import ErroDeDominio


class ContaNaoEncontradaError(ErroDeDominio):
    pass


class RepositorioConta(ABC):

    @abstractmethod
    def adicionar(self, conta: Conta) -> None:
        """Guarda uma conta nova e atribui a ela uma identidade."""

    @abstractmethod
    def obter(self, id: int) -> Conta: ...

    @abstractmethod
    def listar(self) -> list[Conta]: ...

    @abstractmethod
    def atualizar(self, conta: Conta) -> None:
        """Registra as mudanças feitas em uma conta que já foi guardada."""
