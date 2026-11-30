"""Eventos de domínio: fatos que já aconteceram, com nome no passado.

São imutáveis e carregam **identificadores e valores**, não entidades: tudo o que
existe aqui é persistido, então quem reage pode buscar o que precisa nos repositórios,
e o evento não guarda estado que possa envelhecer.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.tipo_lancamento import TipoLancamento


@dataclass(frozen=True)
class LancamentoRegistrado:
    """Fato: um lançamento foi registrado e guardado."""

    lancamento_id: int
    conta_id: int
    categoria_id: int
    tipo: TipoLancamento
    valor: Decimal
    data: date

    @classmethod
    def de(cls, lancamento: Lancamento) -> "LancamentoRegistrado":
        """Monta o fato a partir de um lançamento que já foi guardado."""
        if lancamento.id is None:
            raise ValueError("O lançamento ainda não foi guardado")
        return cls(
            lancamento_id=lancamento.id,
            conta_id=lancamento.conta.id,
            categoria_id=lancamento.categoria.id,
            tipo=lancamento.tipo,
            valor=lancamento.valor,
            data=lancamento.data,
        )


@dataclass(frozen=True)
class MetaEstourada:
    """Fato: o gasto de uma categoria passou do limite da meta do mês."""

    meta_id: int
    categoria_id: int
    limite: Decimal
    gasto: Decimal
    mes: int
    ano: int


@dataclass(frozen=True)
class PeriodoFechado:
    """Fato: um mês foi fechado."""

    fechamento_id: int
    mes: int
    ano: int
    saldo: Decimal
    quantidade_lancamentos: int


@dataclass(frozen=True)
class ExtratoImportado:
    """Fato: um arquivo de extrato foi importado para uma conta."""

    conta_id: int
    origem: str
    quantidade_lancamentos: int
