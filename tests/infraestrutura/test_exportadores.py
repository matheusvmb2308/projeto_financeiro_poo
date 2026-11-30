import csv
from pathlib import Path

import pytest

from financeiro.aplicacao.exportador_relatorio import Documento, ExportadorRelatorio, FormatoRelatorio
from financeiro.aplicacao.relatorio import Relatorio
from financeiro.infraestrutura.criador_exportador import CriadorExportador
from financeiro.infraestrutura.exportadores import (
    DocumentoCSV, DocumentoHTML, DocumentoTexto, ExportadorCSV, ExportadorHTML, ExportadorTexto,
)

RELATORIO = Relatorio(
    titulo="Relatório mensal", periodo="11/2026",
    colunas=("Data", "Descrição", "Valor"),
    linhas=(("05/11/2026", "Café <b>", "5.00"), ("06/11/2026", "Salário", "100.00")),
    resumo=(("Saldo final", "95.00"),),
)


class TestFactoryMethod:

    @pytest.mark.parametrize("exportador,documento", [
        (ExportadorCSV, DocumentoCSV), (ExportadorHTML, DocumentoHTML), (ExportadorTexto, DocumentoTexto),
    ])
    def test_cada_exportador_cria_o_seu_documento(self, exportador, documento) -> None:
        assert isinstance(exportador().criar_documento(), documento)

    def test_o_fluxo_comum_fica_na_classe_base(self, tmp_path) -> None:
        chamadas: list[str] = []

        class DocumentoEspiao(Documento):
            def cabecalho(self, titulo, periodo): chamadas.append("cabecalho")
            def tabela(self, colunas, linhas): chamadas.append("tabela")
            def rodape(self, resumo): chamadas.append("rodape")
            def salvar(self, caminho): chamadas.append("salvar")

        class ExportadorEspiao(ExportadorRelatorio):
            def criar_documento(self) -> Documento:
                return DocumentoEspiao()

        caminho = str(tmp_path / "x")
        assert ExportadorEspiao().exportar(RELATORIO, caminho) == caminho
        assert chamadas == ["cabecalho", "tabela", "rodape", "salvar"]

    def test_exportador_e_abstrato(self) -> None:
        with pytest.raises(TypeError):
            ExportadorRelatorio()


class TestFormatos:

    def test_csv_tem_titulo_tabela_e_resumo(self, tmp_path) -> None:
        caminho = str(tmp_path / "r.csv")
        ExportadorCSV().exportar(RELATORIO, caminho)
        with open(caminho, newline="", encoding="utf-8-sig") as arquivo:
            linhas = list(csv.reader(arquivo, delimiter=";"))
        assert linhas[0] == ["Relatório mensal", "11/2026"]
        assert ["Data", "Descrição", "Valor"] in linhas
        assert ["Saldo final", "95.00"] in linhas

    def test_html_escapa_o_conteudo(self, tmp_path) -> None:
        caminho = str(tmp_path / "r.html")
        ExportadorHTML().exportar(RELATORIO, caminho)
        pagina = Path(caminho).read_text(encoding="utf-8")
        assert "Café &lt;b&gt;" in pagina and "<b>" not in pagina
        assert "<table" in pagina and "Saldo final: 95.00" in pagina

    def test_texto(self, tmp_path) -> None:
        caminho = str(tmp_path / "r.txt")
        ExportadorTexto().exportar(RELATORIO, caminho)
        texto = Path(caminho).read_text(encoding="utf-8")
        assert "Relatório mensal - 11/2026" in texto
        assert "05/11/2026 | Café <b> | 5.00" in texto


class TestCriadorExportador:

    def test_cobre_todos_os_formatos(self) -> None:
        for formato in FormatoRelatorio:
            assert isinstance(CriadorExportador().criar(formato), ExportadorRelatorio)

    def test_escolhe_pelo_formato(self) -> None:
        assert isinstance(CriadorExportador().criar(FormatoRelatorio.HTML), ExportadorHTML)

    def test_formato_desconhecido(self) -> None:
        with pytest.raises(ValueError):
            CriadorExportador().criar("pdf")
