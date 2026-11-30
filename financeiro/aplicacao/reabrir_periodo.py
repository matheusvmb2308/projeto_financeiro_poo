from financeiro.dominio.fechamento import Fechamento
from financeiro.dominio.repositorio_fechamento import (
    FechamentoNaoEncontradoError,
    RepositorioFechamento,
)


class ReabrirPeriodo:
    """Caso de uso: reabrir um mês fechado para corrigir lançamentos."""

    def __init__(self, repositorio_fechamento: RepositorioFechamento) -> None:
        self._repositorio_fechamento = repositorio_fechamento

    def executar(self, mes: int, ano: int) -> Fechamento:
        existentes = self._repositorio_fechamento.listar_por_periodo(mes, ano)
        if not existentes:
            raise FechamentoNaoEncontradoError(f"Não há fechamento para {mes:02d}/{ano}")
        fechamento = existentes[0]
        fechamento.reabrir()
        self._repositorio_fechamento.atualizar(fechamento)
        return fechamento
