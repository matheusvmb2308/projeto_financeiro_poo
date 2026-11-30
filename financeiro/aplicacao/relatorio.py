from dataclasses import dataclass


@dataclass(frozen=True)
class Relatorio:
    """O relatório mensal já em forma de texto, pronto para qualquer formato de saída."""

    titulo: str
    periodo: str
    colunas: tuple[str, ...]
    linhas: tuple[tuple[str, ...], ...]
    resumo: tuple[tuple[str, str], ...]
