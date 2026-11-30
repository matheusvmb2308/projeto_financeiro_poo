from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.repositorio_lancamento import RepositorioLancamento


class ListarLancamentos:
    """Caso de uso: consultar lançamentos, de tudo, de uma conta e/ou de um mês."""

    def __init__(self, repositorio_lancamento: RepositorioLancamento) -> None:
        self._repositorio_lancamento = repositorio_lancamento

    def executar(
        self, conta_id: int | None = None, mes: int | None = None, ano: int | None = None
    ) -> list[Lancamento]:
        if (mes is None) != (ano is None):
            raise ValueError("Informe o mês e o ano juntos")
        if mes is not None:
            lancamentos = self._repositorio_lancamento.listar_por_periodo(mes, ano)
        elif conta_id is not None:
            lancamentos = self._repositorio_lancamento.listar_por_conta(conta_id)
            conta_id = None
        else:
            lancamentos = self._repositorio_lancamento.listar()
        if conta_id is not None:
            lancamentos = [l for l in lancamentos if l.conta.id == conta_id]
        return lancamentos
