import csv
from html import escape

from financeiro.aplicacao.exportador_relatorio import Documento, ExportadorRelatorio


class DocumentoCSV(Documento):
    def __init__(self) -> None:
        self._linhas: list[list[str]] = []

    def cabecalho(self, titulo: str, periodo: str) -> None:
        self._linhas += [[titulo, periodo], []]

    def tabela(self, colunas: tuple[str, ...], linhas: tuple[tuple[str, ...], ...]) -> None:
        self._linhas.append(list(colunas))
        self._linhas += [list(linha) for linha in linhas]

    def rodape(self, resumo: tuple[tuple[str, str], ...]) -> None:
        self._linhas.append([])
        self._linhas += [[rotulo, valor] for rotulo, valor in resumo]

    def salvar(self, caminho: str) -> None:
        with open(caminho, "w", newline="", encoding="utf-8-sig") as arquivo:
            csv.writer(arquivo, delimiter=";").writerows(self._linhas)


class DocumentoHTML(Documento):
    def __init__(self) -> None:
        self._partes: list[str] = []

    def cabecalho(self, titulo: str, periodo: str) -> None:
        self._partes.append(f"<h1>{escape(titulo)} — {escape(periodo)}</h1>")

    def tabela(self, colunas: tuple[str, ...], linhas: tuple[tuple[str, ...], ...]) -> None:
        cabecalho = "".join(f"<th>{escape(c)}</th>" for c in colunas)
        corpo = "".join(
            "<tr>" + "".join(f"<td>{escape(c)}</td>" for c in linha) + "</tr>" for linha in linhas
        )
        self._partes.append(f"<table border='1'><tr>{cabecalho}</tr>{corpo}</table>")

    def rodape(self, resumo: tuple[tuple[str, str], ...]) -> None:
        itens = "".join(f"<li>{escape(r)}: {escape(v)}</li>" for r, v in resumo)
        self._partes.append(f"<ul>{itens}</ul>")

    def salvar(self, caminho: str) -> None:
        pagina = (
            "<!DOCTYPE html><html lang='pt-BR'><head><meta charset='utf-8'><title>Relatório</title>"
            "</head><body>" + "".join(self._partes) + "</body></html>"
        )
        with open(caminho, "w", encoding="utf-8") as arquivo:
            arquivo.write(pagina)


class DocumentoTexto(Documento):
    def __init__(self) -> None:
        self._linhas: list[str] = []

    def cabecalho(self, titulo: str, periodo: str) -> None:
        self._linhas += [f"{titulo} - {periodo}", "=" * 40]

    def tabela(self, colunas: tuple[str, ...], linhas: tuple[tuple[str, ...], ...]) -> None:
        self._linhas += [" | ".join(colunas)]
        self._linhas += [" | ".join(linha) for linha in linhas]

    def rodape(self, resumo: tuple[tuple[str, str], ...]) -> None:
        self._linhas += ["-" * 40] + [f"{rotulo}: {valor}" for rotulo, valor in resumo]

    def salvar(self, caminho: str) -> None:
        with open(caminho, "w", encoding="utf-8") as arquivo:
            arquivo.write("\n".join(self._linhas) + "\n")


class ExportadorCSV(ExportadorRelatorio):
    def criar_documento(self) -> Documento:
        return DocumentoCSV()


class ExportadorHTML(ExportadorRelatorio):
    def criar_documento(self) -> Documento:
        return DocumentoHTML()


class ExportadorTexto(ExportadorRelatorio):
    def criar_documento(self) -> Documento:
        return DocumentoTexto()
