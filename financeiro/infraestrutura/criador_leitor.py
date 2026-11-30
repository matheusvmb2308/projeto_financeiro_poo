from pathlib import Path

from financeiro.aplicacao.leitor import Leitor
from financeiro.infraestrutura.leitores import LeitorCSV, LeitorJSON, LeitorOFX


class CriadorLeitor:
    """Simple Factory: o formato é um **dado** (a extensão do arquivo), então um
    dicionário concentra a decisão num lugar só."""

    _LEITORES: dict[str, type[Leitor]] = {".csv": LeitorCSV, ".json": LeitorJSON, ".ofx": LeitorOFX}

    def criar(self, caminho: str) -> Leitor:
        extensao = Path(caminho).suffix.lower()
        if extensao not in self._LEITORES:
            raise ValueError(f"Formato de arquivo não suportado: '{extensao}'")
        return self._LEITORES[extensao]()
