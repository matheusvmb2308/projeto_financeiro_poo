from collections.abc import Iterable
from datetime import date
from decimal import Decimal

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.dinheiro import dinheiro
from financeiro.dominio.identidade import Identificavel
from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.tipo_lancamento import TipoLancamento


class Meta(Identificavel):
    """Limite de gasto de uma categoria em um mês. Como categorias são um Composite,
    a meta de 'Alimentação' conta também o que foi gasto em 'Restaurantes' e 'Mercado'."""

    _rotulo = "Meta"

    def __init__(
        self, categoria: Categoria, limite: Decimal | int | float | str, mes: int, ano: int
    ) -> None:
        super().__init__()
        if not isinstance(categoria, Categoria):
            raise TypeError("Categoria Inválida!")
        valor_limite = dinheiro(limite)
        if valor_limite <= 0:
            raise ValueError("O limite da meta deve ser maior que zero")
        if isinstance(mes, bool) or not isinstance(mes, int) or not 1 <= mes <= 12:
            raise ValueError("Mês inválido")
        if isinstance(ano, bool) or not isinstance(ano, int) or ano < 1:
            raise ValueError("Ano inválido")
        self._categoria = categoria
        self._limite = valor_limite
        self._mes = mes
        self._ano = ano

    @property
    def categoria(self) -> Categoria:
        return self._categoria

    @property
    def limite(self) -> Decimal:
        return self._limite

    @property
    def mes(self) -> int:
        return self._mes

    @property
    def ano(self) -> int:
        return self._ano

    def e_do_periodo(self, data: date) -> bool:
        return (data.month, data.year) == (self._mes, self._ano)

    def cobre(self, categoria: Categoria) -> bool:
        return self._categoria.abrange(categoria)

    def gasto(self, lancamentos: Iterable[Lancamento]) -> Decimal:
        do_periodo = [l for l in lancamentos if self.e_do_periodo(l.data)]
        return self._categoria.total(do_periodo, TipoLancamento.DEBITO)

    def foi_estourada_por(self, lancamento: Lancamento, lancamentos: Iterable[Lancamento]) -> bool:
        """True se `lancamento` foi o que fez o gasto passar do limite. `lancamentos`
        deve incluir o próprio lançamento. Só o lançamento que cruza o limite conta, para
        a meta não avisar de novo a cada gasto seguinte."""
        if (
            lancamento.tipo is not TipoLancamento.DEBITO
            or not self.e_do_periodo(lancamento.data)
            or not self.cobre(lancamento.categoria)
        ):
            return False
        gasto = self.gasto(lancamentos)
        return gasto > self._limite and gasto - lancamento.valor <= self._limite

    def __repr__(self) -> str:
        return f"Meta {self._categoria.nome} {self._mes:02d}/{self._ano}: {self._limite}"
