from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conta import Conta
from financeiro.dominio.dinheiro import dinheiro
from financeiro.dominio.estrategia_correcao import EstrategiaCorrecao
from financeiro.dominio.estrategia_juros import EstrategiaJuros
from financeiro.dominio.identidade import Identificavel
from financeiro.dominio.tipo_lancamento import TipoLancamento

FORMATOS_DE_DATA = ("%d/%m/%Y", "%Y-%m-%d")


def converter_data(data: date | str) -> date:
    """Aceita `date` ou texto (`dd/mm/aaaa` ou `aaaa-mm-dd`) e devolve sempre `date`."""
    if isinstance(data, datetime):
        return data.date()
    if isinstance(data, date):
        return data
    if isinstance(data, str):
        for formato in FORMATOS_DE_DATA:
            try:
                return datetime.strptime(data.strip(), formato).date()
            except ValueError:
                continue
    raise ValueError(f"Data inválida: {data!r}")


class Lancamento(Identificavel):
    """Um débito ou crédito em uma conta, em uma data, classificado em uma categoria."""

    _rotulo = "Lançamento"

    def __init__(
        self,
        descricao: str,
        valor: Decimal | int | float | str,
        data: date | str,
        categoria: Categoria,
        conta: Conta,
        tipo: TipoLancamento | str,
    ) -> None:
        super().__init__()
        self._descricao = self._validar_descricao(descricao)
        self._valor = self._validar_valor(valor)
        self._data = converter_data(data)
        self._categoria = self._validar_categoria(categoria)
        if not isinstance(conta, Conta):
            raise TypeError("Conta inválida!")
        self._conta = conta
        try:
            self._tipo = TipoLancamento(tipo)
        except ValueError as erro:
            raise ValueError("Tipo deve ser debito ou credito") from erro

    @staticmethod
    def _validar_descricao(descricao: str) -> str:
        if not isinstance(descricao, str) or not descricao.strip():
            raise ValueError("Descrição não pode ser vazia")
        return descricao.strip()

    @staticmethod
    def _validar_valor(valor: Decimal | int | float | str) -> Decimal:
        convertido = dinheiro(valor)
        if convertido <= 0:
            raise ValueError("O valor do lançamento deve ser maior que zero")
        return convertido

    @staticmethod
    def _validar_categoria(categoria: Categoria) -> Categoria:
        if not isinstance(categoria, Categoria):
            raise TypeError("Categoria Inválida!")
        return categoria

    @property
    def descricao(self) -> str:
        return self._descricao

    @property
    def valor(self) -> Decimal:
        return self._valor

    @property
    def data(self) -> date:
        return self._data

    @property
    def categoria(self) -> Categoria:
        return self._categoria

    @property
    def conta(self) -> Conta:
        return self._conta

    @property
    def tipo(self) -> TipoLancamento:
        return self._tipo

    def alterar_descricao(self, nova_descricao: str) -> None:
        self._descricao = self._validar_descricao(nova_descricao)

    def alterar_valor(self, novo_valor: Decimal | int | float | str) -> None:
        self._valor = self._validar_valor(novo_valor)

    def alterar_categoria(self, nova_categoria: Categoria) -> None:
        self._categoria = self._validar_categoria(nova_categoria)

    def alterar_data(self, nova_data: date | str) -> None:
        self._data = converter_data(nova_data)

    def valor_atualizado(
        self,
        meses: int,
        correcao: EstrategiaCorrecao | None = None,
        juros: EstrategiaJuros | None = None,
    ) -> Decimal:
        """Quanto este valor vale daqui a `meses`: primeiro corrigido pelo índice,
        depois acrescido dos juros. As estratégias são **parâmetros** porque dependem
        de quem está perguntando agora (como o desconto em `Pedido.calcular_total`)."""
        valor = self._valor
        if correcao is not None:
            valor = correcao.corrigir(valor, meses)
        if juros is not None:
            valor = valor + juros.calcular(valor, meses)
        return dinheiro(valor)

    def __repr__(self) -> str:
        return f"Lançamento: {self._descricao}"
