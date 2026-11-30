from decimal import Decimal
from enum import Enum

from financeiro.dominio.dinheiro import ZERO
from financeiro.dominio.erros import ErroDeDominio
from financeiro.dominio.identidade import Identificavel
from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.tipo_lancamento import TipoLancamento


class StatusFechamento(Enum):
    ABERTO = "aberto"
    FECHADO = "fechado"


# Tabela de transições: o que é permitido a partir de cada estado.
_TRANSICOES: dict[StatusFechamento, set[StatusFechamento]] = {
    StatusFechamento.ABERTO: {StatusFechamento.FECHADO},
    StatusFechamento.FECHADO: {StatusFechamento.ABERTO},
}


class TransicaoInvalidaError(ErroDeDominio):
    pass


class FechamentoFechadoError(ErroDeDominio):
    pass


class Fechamento(Identificavel):
    """Consolida os lançamentos de um mês/ano.

    Enquanto está ABERTO aceita lançamentos; depois de FECHADO fica congelado, para que
    um período já fechado não mude por baixo de quem o consultou. Os lançamentos são
    **referenciados**, não copiados: um lançamento é um só fato, que apenas aparece em
    mais de um agrupamento.
    """

    _rotulo = "Fechamento"

    def __init__(self, mes: int, ano: int) -> None:
        super().__init__()
        if isinstance(mes, bool) or not isinstance(mes, int) or not 1 <= mes <= 12:
            raise ValueError("Mês inválido")
        if isinstance(ano, bool) or not isinstance(ano, int) or ano < 1:
            raise ValueError("Ano inválido")
        self._mes = mes
        self._ano = ano
        self._lancamentos: list[Lancamento] = []
        self._status = StatusFechamento.ABERTO

    @property
    def mes(self) -> int:
        return self._mes

    @property
    def ano(self) -> int:
        return self._ano

    @property
    def status(self) -> StatusFechamento:
        return self._status

    @property
    def lancamentos(self) -> list[Lancamento]:
        # Cópia da lista: protege a lista interna, mas os objetos continuam os mesmos.
        return list(self._lancamentos)

    def _exigir_aberto(self) -> None:
        if self._status is not StatusFechamento.ABERTO:
            raise FechamentoFechadoError(
                f"O período {self._mes:02d}/{self._ano} está fechado; reabra para alterar"
            )

    @staticmethod
    def _mesmo_lancamento(a: Lancamento, b: Lancamento) -> bool:
        return a is b or (a.id is not None and a.id == b.id)

    def contem(self, lancamento: Lancamento) -> bool:
        return any(self._mesmo_lancamento(item, lancamento) for item in self._lancamentos)

    def adicionar_lancamento(self, lancamento: Lancamento) -> None:
        self._exigir_aberto()
        if not isinstance(lancamento, Lancamento):
            raise TypeError("Lancamento Inválido")
        if (lancamento.data.month, lancamento.data.year) != (self._mes, self._ano):
            raise ValueError(
                f"O lançamento de {lancamento.data:%d/%m/%Y} não pertence ao período "
                f"{self._mes:02d}/{self._ano}"
            )
        if self.contem(lancamento):
            raise ValueError("Esse lançamento já está no fechamento")
        self._lancamentos.append(lancamento)

    def remover_lancamento(self, lancamento: Lancamento) -> None:
        self._exigir_aberto()
        if not isinstance(lancamento, Lancamento):
            raise TypeError("Lancamento Inválido")
        self._lancamentos = [
            item for item in self._lancamentos if not self._mesmo_lancamento(item, lancamento)
        ]

    def quantidade_lancamentos(self) -> int:
        return len(self._lancamentos)

    def total_debitos(self) -> Decimal:
        return sum((l.valor for l in self._lancamentos if l.tipo is TipoLancamento.DEBITO), ZERO)

    def total_creditos(self) -> Decimal:
        return sum((l.valor for l in self._lancamentos if l.tipo is TipoLancamento.CREDITO), ZERO)

    def calcular_total(self) -> Decimal:
        """Resultado do período: créditos − débitos (zero quando não há lançamentos)."""
        return self.total_creditos() - self.total_debitos()

    def _transicionar(self, novo_status: StatusFechamento) -> None:
        if novo_status not in _TRANSICOES[self._status]:
            raise TransicaoInvalidaError(
                f"Transição inválida: {self._status.value} -> {novo_status.value}"
            )
        self._status = novo_status

    def fechar(self) -> None:
        self._transicionar(StatusFechamento.FECHADO)

    def reabrir(self) -> None:
        self._transicionar(StatusFechamento.ABERTO)

    def __repr__(self) -> str:
        return f"Fechamento {self._mes:02d}/{self._ano} ({self._status.value})"
