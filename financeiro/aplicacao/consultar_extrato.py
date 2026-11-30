from financeiro.dominio.extrato import Extrato
from financeiro.dominio.fechamento import Fechamento
from financeiro.dominio.repositorio_fechamento import RepositorioFechamento
from financeiro.dominio.repositorio_lancamento import RepositorioLancamento


class ConsultarExtrato:
    """Caso de uso: o extrato de um mês. Usa os fechamentos do período; se o mês ainda
    não foi fechado, monta um fechamento provisório (não guardado) com o que existe."""

    def __init__(
        self,
        repositorio_fechamento: RepositorioFechamento,
        repositorio_lancamento: RepositorioLancamento,
    ) -> None:
        self._repositorio_fechamento = repositorio_fechamento
        self._repositorio_lancamento = repositorio_lancamento

    def executar(self, mes: int, ano: int) -> Extrato:
        extrato = Extrato(mes, ano)
        fechamentos = self._repositorio_fechamento.listar_por_periodo(mes, ano)
        if not fechamentos:
            provisorio = Fechamento(mes, ano)
            for lancamento in self._repositorio_lancamento.listar_por_periodo(mes, ano):
                provisorio.adicionar_lancamento(lancamento)
            fechamentos = [provisorio]
        for fechamento in fechamentos:
            extrato.adicionar_fechamento(fechamento)
        return extrato
