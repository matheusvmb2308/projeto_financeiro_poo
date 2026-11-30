from abc import ABC, abstractmethod
from enum import Enum
from typing import Protocol

from financeiro.aplicacao.relatorio import Relatorio


class FormatoRelatorio(Enum):
    CSV = "csv"
    HTML = "html"
    TEXTO = "txt"


class Documento(ABC):
    """O produto do factory method: um documento em construção, em um formato."""

    @abstractmethod
    def cabecalho(self, titulo: str, periodo: str) -> None: ...

    @abstractmethod
    def tabela(self, colunas: tuple[str, ...], linhas: tuple[tuple[str, ...], ...]) -> None: ...

    @abstractmethod
    def rodape(self, resumo: tuple[tuple[str, str], ...]) -> None: ...

    @abstractmethod
    def salvar(self, caminho: str) -> None: ...


class ExportadorRelatorio(ABC):
    """Factory Method: `exportar` descreve o fluxo comum a todo formato (cabeçalho,
    corpo, rodapé, salvar) e **não sabe** qual documento está montando. Cada subclasse
    decide, em `criar_documento`, qual `Documento` criar."""

    def exportar(self, relatorio: Relatorio, caminho: str) -> str:
        documento = self.criar_documento()
        documento.cabecalho(relatorio.titulo, relatorio.periodo)
        documento.tabela(relatorio.colunas, relatorio.linhas)
        documento.rodape(relatorio.resumo)
        documento.salvar(caminho)
        return caminho

    @abstractmethod
    def criar_documento(self) -> Documento:
        ...


class FabricaExportador(Protocol):
    """O que a aplicação exige de quem sabe escolher o exportador de um formato."""

    def criar(self, formato: FormatoRelatorio) -> ExportadorRelatorio:
        ...
