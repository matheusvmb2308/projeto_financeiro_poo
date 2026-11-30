from financeiro.aplicacao.consultar_extrato import ConsultarExtrato
from financeiro.aplicacao.exportador_relatorio import FabricaExportador, FormatoRelatorio
from financeiro.aplicacao.relatorio import Relatorio
from financeiro.dominio.extrato import Extrato


class GerarRelatorioMensal:
    """Caso de uso: gravar o relatório de um mês em um arquivo, no formato escolhido."""

    def __init__(
        self, consultar_extrato: ConsultarExtrato, fabrica_exportador: FabricaExportador
    ) -> None:
        self._consultar_extrato = consultar_extrato
        self._fabrica_exportador = fabrica_exportador

    def executar(self, mes: int, ano: int, formato: FormatoRelatorio, caminho: str) -> str:
        extrato = self._consultar_extrato.executar(mes, ano)
        exportador = self._fabrica_exportador.criar(formato)
        return exportador.exportar(self._montar(extrato), caminho)

    @staticmethod
    def _montar(extrato: Extrato) -> Relatorio:
        resumo = extrato.resumo()
        linhas = tuple(
            (
                f"{l.data:%d/%m/%Y}",
                l.descricao,
                l.categoria.caminho,
                l.tipo.value,
                f"{l.valor:.2f}",
            )
            for l in extrato.lancamentos()
        )
        return Relatorio(
            titulo="Relatório mensal",
            periodo=resumo["periodo"],
            colunas=("Data", "Descrição", "Categoria", "Tipo", "Valor"),
            linhas=linhas,
            resumo=(
                ("Total de lançamentos", str(resumo["total_lancamentos"])),
                ("Total de débitos", f"{resumo['total_debitos']:.2f}"),
                ("Total de créditos", f"{resumo['total_creditos']:.2f}"),
                ("Saldo final", f"{resumo['saldo_final']:.2f}"),
                ("Conciliação pendente", "sim" if resumo["conciliacao_pendente"] else "não"),
            ),
        )
