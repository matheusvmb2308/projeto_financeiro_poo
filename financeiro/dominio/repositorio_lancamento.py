from abc import ABC, abstractmethod

from financeiro.dominio.erros import ErroDeDominio
from financeiro.dominio.lancamento import Lancamento


class LancamentoNaoEncontradoError(ErroDeDominio):
    pass


class RepositorioLancamento(ABC):
    """Um lançamento só pode ser guardado se a conta e a categoria dele já foram
    guardadas (têm `id`); caso contrário, `ValueError`."""

    @abstractmethod
    def adicionar(self, lancamento: Lancamento) -> None:
        """Guarda um lançamento novo e atribui a ele uma identidade."""

    @abstractmethod
    def adicionar_varios(self, lancamentos: list[Lancamento]) -> None:
        """Guarda todos os lançamentos ou nenhum: se um deles for inválido, `ValueError`
        e nada é guardado nem recebe identidade."""

    @abstractmethod
    def obter(self, id: int) -> Lancamento: ...

    @abstractmethod
    def listar(self) -> list[Lancamento]:
        """Todos, por ordem de identidade."""

    @abstractmethod
    def atualizar(self, lancamento: Lancamento) -> None:
        """Registra as mudanças feitas em um lançamento que já foi guardado."""

    @abstractmethod
    def listar_por_conta(self, conta_id: int) -> list[Lancamento]:
        """Os lançamentos de uma conta, por ordem de identidade."""

    @abstractmethod
    def listar_por_periodo(self, mes: int, ano: int) -> list[Lancamento]:
        """Os lançamentos de um mês/ano, por data e depois por identidade."""
