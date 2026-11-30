from financeiro.aplicacao.importador import Importador, OrigemExtrato
from financeiro.infraestrutura.importadores import ImportadorBancoA, ImportadorBancoB, ImportadorOFX


class CriadorImportador:
    """Simple Factory: a origem do extrato é um dado, e cada origem tem seu layout."""

    _IMPORTADORES: dict[OrigemExtrato, type[Importador]] = {
        OrigemExtrato.BANCO_A: ImportadorBancoA,
        OrigemExtrato.BANCO_B: ImportadorBancoB,
        OrigemExtrato.OFX: ImportadorOFX,
    }

    def criar(self, origem: OrigemExtrato) -> Importador:
        if origem not in self._IMPORTADORES:
            raise ValueError(f"Origem de extrato desconhecida: {origem}")
        return self._IMPORTADORES[origem]()
