from decimal import Decimal

from financeiro.dominio.conta import Conta
from financeiro.dominio.repositorio_conta import RepositorioConta


class CadastrarConta:
    """Caso de uso: abrir uma conta nova."""

    def __init__(self, repositorio_conta: RepositorioConta) -> None:
        self._repositorio_conta = repositorio_conta

    def executar(self, nome: str, saldo_inicial: Decimal | int | float | str = 0) -> Conta:
        conta = Conta(nome, saldo_inicial)
        self._repositorio_conta.adicionar(conta)
        return conta
