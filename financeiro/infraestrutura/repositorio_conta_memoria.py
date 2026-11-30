from financeiro.dominio.conta import Conta
from financeiro.dominio.repositorio_conta import ContaNaoEncontradaError, RepositorioConta


class RepositorioContaMemoria(RepositorioConta):

    def __init__(self) -> None:
        self._contas: dict[int, Conta] = {}
        self._proximo_id = 1

    def adicionar(self, conta: Conta) -> None:
        conta.atribuir_id(self._proximo_id)
        self._contas[self._proximo_id] = conta
        self._proximo_id += 1

    def obter(self, id: int) -> Conta:
        if id not in self._contas:
            raise ContaNaoEncontradaError(f"Conta {id} não encontrada")
        return self._contas[id]

    def listar(self) -> list[Conta]:
        return list(self._contas.values())

    def atualizar(self, conta: Conta) -> None:
        if conta.id is None or conta.id not in self._contas:
            raise ContaNaoEncontradaError("Conta nunca foi adicionada")
        self._contas[conta.id] = conta
