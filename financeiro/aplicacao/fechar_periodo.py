from financeiro.aplicacao.barramento_eventos import BarramentoEventos
from financeiro.dominio.eventos import PeriodoFechado
from financeiro.dominio.fechamento import Fechamento, FechamentoFechadoError, StatusFechamento
from financeiro.dominio.repositorio_fechamento import RepositorioFechamento
from financeiro.dominio.repositorio_lancamento import RepositorioLancamento


class FecharPeriodo:
    """Caso de uso: consolidar os lançamentos de um mês e fechá-lo."""

    def __init__(
        self,
        repositorio_fechamento: RepositorioFechamento,
        repositorio_lancamento: RepositorioLancamento,
        barramento: BarramentoEventos,
    ) -> None:
        self._repositorio_fechamento = repositorio_fechamento
        self._repositorio_lancamento = repositorio_lancamento
        self._barramento = barramento

    def executar(self, mes: int, ano: int) -> Fechamento:
        existentes = self._repositorio_fechamento.listar_por_periodo(mes, ano)
        fechamento = existentes[0] if existentes else None
        if fechamento is not None and fechamento.status is StatusFechamento.FECHADO:
            raise FechamentoFechadoError(f"O período {mes:02d}/{ano} já está fechado")

        novo = fechamento is None
        if fechamento is None:
            fechamento = Fechamento(mes, ano)
        for lancamento in self._repositorio_lancamento.listar_por_periodo(mes, ano):
            if not fechamento.contem(lancamento):
                fechamento.adicionar_lancamento(lancamento)
        fechamento.fechar()

        if novo:
            self._repositorio_fechamento.adicionar(fechamento)
        else:
            self._repositorio_fechamento.atualizar(fechamento)
        self._barramento.publicar(
            PeriodoFechado(
                fechamento.id, mes, ano, fechamento.calcular_total(), fechamento.quantidade_lancamentos()
            )
        )
        return fechamento
