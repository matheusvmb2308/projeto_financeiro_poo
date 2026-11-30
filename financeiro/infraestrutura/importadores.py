from datetime import datetime
from decimal import Decimal

from financeiro.aplicacao.importador import Importador
from financeiro.aplicacao.leitor import Linha
from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conta import Conta
from financeiro.dominio.dinheiro import dinheiro
from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.tipo_lancamento import TipoLancamento


def _tipo_pelo_sinal(valor: Decimal) -> TipoLancamento:
    return TipoLancamento.DEBITO if valor < 0 else TipoLancamento.CREDITO


class ImportadorBancoA(Importador):
    """Layout do Banco A: `data` (dd/mm/aaaa), `historico` e `valor` em português
    (`-1.234,56`), onde o sinal negativo indica débito."""

    def converter_linha(self, linha: Linha, conta: Conta, categoria: Categoria) -> Lancamento:
        valor = dinheiro(linha["valor"].replace(".", "").replace(",", "."))
        return Lancamento(
            linha["historico"], abs(valor), linha["data"], categoria, conta, _tipo_pelo_sinal(valor)
        )


class ImportadorBancoB(Importador):
    """Layout do Banco B: `date` (aaaa-mm-dd), `description`, `amount` positivo
    (`1234.56`) e `type` com `D` (débito) ou `C` (crédito)."""

    _TIPOS = {"D": TipoLancamento.DEBITO, "C": TipoLancamento.CREDITO}

    def converter_linha(self, linha: Linha, conta: Conta, categoria: Categoria) -> Lancamento:
        tipo = self._TIPOS.get(linha["type"].upper())
        if tipo is None:
            raise ValueError(f"tipo desconhecido: {linha['type']!r}")
        return Lancamento(
            linha["description"], linha["amount"], linha["date"], categoria, conta, tipo
        )


class ImportadorOFX(Importador):
    """Layout OFX: `dtposted` (aaaammdd...), `trnamt` com sinal (`-45.90`) e `memo`."""

    def converter_linha(self, linha: Linha, conta: Conta, categoria: Categoria) -> Lancamento:
        data = datetime.strptime(linha["dtposted"][:8], "%Y%m%d").date()
        valor = dinheiro(linha["trnamt"].replace(",", "."))
        descricao = linha.get("memo") or linha["name"]
        return Lancamento(descricao, abs(valor), data, categoria, conta, _tipo_pelo_sinal(valor))
