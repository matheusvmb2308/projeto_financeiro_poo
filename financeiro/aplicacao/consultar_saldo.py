from decimal import Decimal

from financeiro.dominio.repositorio_conta import RepositorioConta
from financeiro.dominio.repositorio_lancamento import RepositorioLancamento


class ConsultarSaldo:
    """Caso de uso: o saldo atual de uma conta (saldo inicial + lançamentos)."""

    def __init__(
        self, repositorio_conta: RepositorioConta, repositorio_lancamento: RepositorioLancamento
    ) -> None:
        self._repositorio_conta = repositorio_conta
        self._repositorio_lancamento = repositorio_lancamento

    def executar(self, conta_id: int) -> Decimal:
        conta = self._repositorio_conta.obter(conta_id)
        return conta.calcular_saldo(self._repositorio_lancamento.listar_por_conta(conta_id))
