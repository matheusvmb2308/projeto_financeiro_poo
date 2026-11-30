from decimal import Decimal

from financeiro.dominio.conciliacao import Conciliacao
from financeiro.dominio.dinheiro import ZERO
from financeiro.dominio.fechamento import Fechamento
from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.tipo_lancamento import TipoLancamento


class Extrato:
    """Resume os fechamentos de um mês/ano. Só olha os lançamentos do próprio período."""

    def __init__(self, mes: int, ano: int) -> None:
        if isinstance(mes, bool) or not isinstance(mes, int) or not 1 <= mes <= 12:
            raise ValueError("Mês inválido")
        self.mes = mes
        self.ano = ano
        self.fechamentos: list[Fechamento] = []

    def adicionar_fechamento(self, fechamento: Fechamento) -> None:
        if not isinstance(fechamento, Fechamento):
            raise TypeError("Fechamento inválido")
        self.fechamentos.append(fechamento)

    def lancamentos(self) -> list[Lancamento]:
        encontrados = []
        for fechamento in self.fechamentos:
            for lancamento in fechamento.lancamentos:
                if (lancamento.data.month, lancamento.data.year) == (self.mes, self.ano):
                    encontrados.append(lancamento)
        return sorted(encontrados, key=lambda l: (l.data, l.id or 0))

    def total_lancamentos(self) -> int:
        return len(self.lancamentos())

    def total_debitos(self) -> Decimal:
        return sum((l.valor for l in self.lancamentos() if l.tipo is TipoLancamento.DEBITO), ZERO)

    def total_creditos(self) -> Decimal:
        return sum((l.valor for l in self.lancamentos() if l.tipo is TipoLancamento.CREDITO), ZERO)

    def saldo_final(self) -> Decimal:
        return self.total_creditos() - self.total_debitos()

    def possui_conciliacao_pendente(self) -> bool:
        lancamentos = self.lancamentos()
        debitos = [l for l in lancamentos if l.tipo is TipoLancamento.DEBITO]
        creditos = [l for l in lancamentos if l.tipo is TipoLancamento.CREDITO]
        return not Conciliacao(debitos, creditos).verifica_conciliacao()

    def resumo(self) -> dict:
        return {
            "periodo": f"{self.mes:02d}/{self.ano}",
            "total_lancamentos": self.total_lancamentos(),
            "total_debitos": self.total_debitos(),
            "total_creditos": self.total_creditos(),
            "saldo_final": self.saldo_final(),
            "conciliacao_pendente": self.possui_conciliacao_pendente(),
        }

    def __repr__(self) -> str:
        return f"Extrato {self.mes:02d}/{self.ano}"
