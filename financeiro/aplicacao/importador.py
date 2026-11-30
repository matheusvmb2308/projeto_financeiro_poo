from abc import ABC, abstractmethod
from enum import Enum
from typing import Protocol

from financeiro.aplicacao.leitor import Linha
from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conta import Conta
from financeiro.dominio.lancamento import Lancamento


class OrigemExtrato(Enum):
    """De qual banco (ou padrão) veio o arquivo: define o layout dos campos."""

    BANCO_A = "banco_a"
    BANCO_B = "banco_b"
    OFX = "ofx"


class Importador(ABC):
    """Porta: sabe o **layout de um banco** (nomes das colunas, formato de data e valor,
    como se indica débito e crédito) e converte as linhas lidas em lançamentos.

    `importar` é o método-molde: percorre as linhas e identifica a linha com erro.
    Só `converter_linha` varia de banco para banco.
    """

    def importar(self, linhas: list[Linha], conta: Conta, categoria: Categoria) -> list[Lancamento]:
        lancamentos = []
        for numero, linha in enumerate(linhas, start=1):
            try:
                lancamentos.append(self.converter_linha(linha, conta, categoria))
            except KeyError as erro:
                raise ValueError(f"Linha {numero}: campo {erro} ausente") from erro
            except (ValueError, TypeError) as erro:
                raise ValueError(f"Linha {numero}: {erro}") from erro
        return lancamentos

    @abstractmethod
    def converter_linha(self, linha: Linha, conta: Conta, categoria: Categoria) -> Lancamento:
        ...


class FabricaImportador(Protocol):
    """O que a aplicação exige de quem sabe criar o importador de um banco de origem."""

    def criar(self, origem: OrigemExtrato) -> Importador:
        ...
