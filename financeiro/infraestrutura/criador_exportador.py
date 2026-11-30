from financeiro.aplicacao.exportador_relatorio import ExportadorRelatorio, FormatoRelatorio
from financeiro.infraestrutura.exportadores import ExportadorCSV, ExportadorHTML, ExportadorTexto


class CriadorExportador:
    """Simple Factory: escolhe **o exportador** pelo formato pedido. Quem cria o
    **documento** de cada formato é o factory method `criar_documento`, dentro do exportador."""

    _EXPORTADORES: dict[FormatoRelatorio, type[ExportadorRelatorio]] = {
        FormatoRelatorio.CSV: ExportadorCSV,
        FormatoRelatorio.HTML: ExportadorHTML,
        FormatoRelatorio.TEXTO: ExportadorTexto,
    }

    def criar(self, formato: FormatoRelatorio) -> ExportadorRelatorio:
        if formato not in self._EXPORTADORES:
            raise ValueError(f"Formato de relatório desconhecido: {formato}")
        return self._EXPORTADORES[formato]()
