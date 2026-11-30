from datetime import date
from decimal import Decimal

from financeiro.aplicacao.barramento_eventos import BarramentoEventos
from financeiro.dominio.eventos import LancamentoRegistrado
from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.repositorio_categoria import RepositorioCategoria
from financeiro.dominio.repositorio_conta import RepositorioConta
from financeiro.dominio.repositorio_lancamento import RepositorioLancamento
from financeiro.dominio.tipo_lancamento import TipoLancamento


class RegistrarLancamento:
    """Caso de uso: registrar um lançamento e anunciar que ele aconteceu.

    Só guardar o lançamento faz parte de "registrar". Verificar metas, auditar e
    avisar são reações ao fato, e vivem em manipuladores inscritos no barramento.
    """

    def __init__(
        self,
        repositorio_lancamento: RepositorioLancamento,
        repositorio_conta: RepositorioConta,
        repositorio_categoria: RepositorioCategoria,
        barramento: BarramentoEventos,
    ) -> None:
        self._repositorio_lancamento = repositorio_lancamento
        self._repositorio_conta = repositorio_conta
        self._repositorio_categoria = repositorio_categoria
        self._barramento = barramento

    def executar(
        self,
        descricao: str,
        valor: Decimal | int | float | str,
        data: date | str,
        categoria_id: int,
        conta_id: int,
        tipo: TipoLancamento | str,
    ) -> Lancamento:
        conta = self._repositorio_conta.obter(conta_id)
        categoria = self._repositorio_categoria.obter(categoria_id)
        lancamento = Lancamento(descricao, valor, data, categoria, conta, tipo)
        self._repositorio_lancamento.adicionar(lancamento)
        self._barramento.publicar(LancamentoRegistrado.de(lancamento))
        return lancamento
