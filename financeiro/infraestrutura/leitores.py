import csv
import json
import re
from pathlib import Path

from financeiro.aplicacao.leitor import Leitor, Linha


def _normalizar(linha: dict) -> Linha:
    return {str(chave).strip().lower(): str(valor).strip() for chave, valor in linha.items()}


class LeitorCSV(Leitor):
    """Lê CSV. O delimitador (`;`, `,` ou tabulação) é descoberto pelo cabeçalho."""

    def ler(self, caminho: str) -> list[Linha]:
        with open(caminho, newline="", encoding="utf-8-sig") as arquivo:
            cabecalho = arquivo.readline()
            arquivo.seek(0)
            delimitador = max(";,\t", key=cabecalho.count) if cabecalho.strip() else ";"
            if cabecalho.count(delimitador) == 0:
                delimitador = ";"
            leitor = csv.DictReader(arquivo, delimiter=delimitador)
            return [
                _normalizar({k: v for k, v in linha.items() if k is not None and v is not None})
                for linha in leitor
            ]


class LeitorJSON(Leitor):
    """Lê JSON: uma lista de objetos, ou um objeto com a lista em `transacoes`."""

    def ler(self, caminho: str) -> list[Linha]:
        with open(caminho, encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
        if isinstance(dados, dict):
            dados = dados.get("transacoes")
        if not isinstance(dados, list) or not all(isinstance(item, dict) for item in dados):
            raise ValueError("O JSON deve conter uma lista de transações (objetos)")
        return [_normalizar(item) for item in dados]


class LeitorOFX(Leitor):
    """Lê OFX simplificado: cada `<STMTTRN>` vira uma linha com as tags em minúsculas."""

    def ler(self, caminho: str) -> list[Linha]:
        texto = Path(caminho).read_text(encoding="utf-8", errors="replace")
        blocos = re.findall(r"<STMTTRN>(.*?)</STMTTRN>", texto, flags=re.S | re.I)
        return [_normalizar(dict(re.findall(r"<(\w+)>([^<\r\n]*)", bloco))) for bloco in blocos]
