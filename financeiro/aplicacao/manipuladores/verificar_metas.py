from financeiro.aplicacao.barramento_eventos import BarramentoEventos
from financeiro.dominio.eventos import LancamentoRegistrado, MetaEstourada
from financeiro.dominio.repositorio_lancamento import RepositorioLancamento
from financeiro.dominio.repositorio_meta import RepositorioMeta
from financeiro.dominio.tipo_lancamento import TipoLancamento


class VerificarMetas:
    """Reage a LancamentoRegistrado: se o gasto fez alguma meta do mês estourar,
    anuncia MetaEstourada. Quem registrou o lançamento não sabe que metas existem."""

    def __init__(
        self,
        repositorio_meta: RepositorioMeta,
        repositorio_lancamento: RepositorioLancamento,
        barramento: BarramentoEventos,
    ) -> None:
        self._repositorio_meta = repositorio_meta
        self._repositorio_lancamento = repositorio_lancamento
        self._barramento = barramento

    def __call__(self, evento: LancamentoRegistrado) -> None:
        if evento.tipo is not TipoLancamento.DEBITO:
            return
        mes, ano = evento.data.month, evento.data.year
        metas = self._repositorio_meta.listar_por_periodo(mes, ano)
        if not metas:
            return
        lancamento = self._repositorio_lancamento.obter(evento.lancamento_id)
        lancamentos = self._repositorio_lancamento.listar_por_periodo(mes, ano)
        for meta in metas:
            if meta.foi_estourada_por(lancamento, lancamentos):
                self._barramento.publicar(
                    MetaEstourada(
                        meta_id=meta.id,
                        categoria_id=meta.categoria.id,
                        limite=meta.limite,
                        gasto=meta.gasto(lancamentos),
                        mes=mes,
                        ano=ano,
                    )
                )
