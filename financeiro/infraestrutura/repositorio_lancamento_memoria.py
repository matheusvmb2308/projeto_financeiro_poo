from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.repositorio_lancamento import (
    LancamentoNaoEncontradoError,
    RepositorioLancamento,
)


def validar_lancamento_novo(lancamento: Lancamento) -> None:
    """Regras do contrato para guardar um lançamento (iguais em toda implementação)."""
    if lancamento.id is not None:
        raise ValueError("Lançamento já possui identidade")
    if lancamento.conta.id is None or lancamento.categoria.id is None:
        raise ValueError("A conta e a categoria precisam ser guardadas antes do lançamento")


class RepositorioLancamentoMemoria(RepositorioLancamento):

    def __init__(self) -> None:
        self._lancamentos: dict[int, Lancamento] = {}
        self._proximo_id = 1

    def adicionar(self, lancamento: Lancamento) -> None:
        self.adicionar_varios([lancamento])

    def adicionar_varios(self, lancamentos: list[Lancamento]) -> None:
        for lancamento in lancamentos:
            validar_lancamento_novo(lancamento)
        if len({id(l) for l in lancamentos}) != len(lancamentos):
            raise ValueError("O mesmo lançamento aparece mais de uma vez")
        for lancamento in lancamentos:
            lancamento.atribuir_id(self._proximo_id)
            self._lancamentos[self._proximo_id] = lancamento
            self._proximo_id += 1

    def obter(self, id: int) -> Lancamento:
        if id not in self._lancamentos:
            raise LancamentoNaoEncontradoError(f"Lançamento {id} não encontrado")
        return self._lancamentos[id]

    def listar(self) -> list[Lancamento]:
        return list(self._lancamentos.values())

    def atualizar(self, lancamento: Lancamento) -> None:
        if lancamento.id is None or lancamento.id not in self._lancamentos:
            raise LancamentoNaoEncontradoError("Lançamento nunca foi adicionado")
        self._lancamentos[lancamento.id] = lancamento

    def listar_por_conta(self, conta_id: int) -> list[Lancamento]:
        return [l for l in self._lancamentos.values() if l.conta.id == conta_id]

    def listar_por_periodo(self, mes: int, ano: int) -> list[Lancamento]:
        do_periodo = [
            l for l in self._lancamentos.values() if (l.data.month, l.data.year) == (mes, ano)
        ]
        return sorted(do_periodo, key=lambda l: (l.data, l.id))
