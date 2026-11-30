from financeiro.dominio.fechamento import Fechamento
from financeiro.dominio.repositorio_fechamento import (
    FechamentoNaoEncontradoError,
    RepositorioFechamento,
)


def validar_lancamentos_guardados(fechamento: Fechamento) -> None:
    if any(l.id is None for l in fechamento.lancamentos):
        raise ValueError("Os lançamentos do fechamento precisam ser guardados antes")


class RepositorioFechamentoMemoria(RepositorioFechamento):

    def __init__(self) -> None:
        self._fechamentos: dict[int, Fechamento] = {}
        self._proximo_id = 1

    def adicionar(self, fechamento: Fechamento) -> None:
        validar_lancamentos_guardados(fechamento)
        fechamento.atribuir_id(self._proximo_id)
        self._fechamentos[self._proximo_id] = fechamento
        self._proximo_id += 1

    def obter(self, id: int) -> Fechamento:
        if id not in self._fechamentos:
            raise FechamentoNaoEncontradoError(f"Fechamento {id} não encontrado")
        return self._fechamentos[id]

    def listar(self) -> list[Fechamento]:
        return list(self._fechamentos.values())

    def atualizar(self, fechamento: Fechamento) -> None:
        if fechamento.id is None or fechamento.id not in self._fechamentos:
            raise FechamentoNaoEncontradoError("Fechamento nunca foi adicionado")
        validar_lancamentos_guardados(fechamento)
        self._fechamentos[fechamento.id] = fechamento

    def listar_por_periodo(self, mes: int, ano: int) -> list[Fechamento]:
        return [f for f in self._fechamentos.values() if (f.mes, f.ano) == (mes, ano)]
