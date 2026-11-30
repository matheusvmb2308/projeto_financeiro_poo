from financeiro.dominio.conta import Conta
from financeiro.dominio.repositorio_conta import RepositorioConta


class ListarContas:
    """Caso de uso: as contas cadastradas."""

    def __init__(self, repositorio_conta: RepositorioConta) -> None:
        self._repositorio_conta = repositorio_conta

    def executar(self) -> list[Conta]:
        return self._repositorio_conta.listar()
