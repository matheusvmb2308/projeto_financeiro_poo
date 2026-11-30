from abc import ABC, abstractmethod
from typing import Protocol

Linha = dict[str, str]


class Leitor(ABC):
    """Porta: sabe ler **um formato** de arquivo (CSV, JSON, OFX) e devolve as linhas
    como dicionários de texto. Interpretar o que cada campo significa é trabalho do
    `Importador` do banco de origem."""

    @abstractmethod
    def ler(self, caminho: str) -> list[Linha]:
        ...


class FabricaLeitor(Protocol):
    """O que a aplicação exige de quem sabe escolher o leitor certo para um arquivo."""

    def criar(self, caminho: str) -> Leitor:
        ...
