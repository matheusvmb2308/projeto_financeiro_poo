from decimal import Decimal
from pathlib import Path

import pytest

from financeiro.aplicacao.importador import Importador, OrigemExtrato
from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conta import Conta
from financeiro.dominio.tipo_lancamento import TipoLancamento
from financeiro.infraestrutura.criador_importador import CriadorImportador
from financeiro.infraestrutura.criador_leitor import CriadorLeitor
from financeiro.infraestrutura.importadores import ImportadorBancoA, ImportadorBancoB, ImportadorOFX
from financeiro.infraestrutura.leitores import LeitorCSV, LeitorJSON, LeitorOFX


def _arquivo(pasta: Path, nome: str, texto: str) -> str:
    caminho = pasta / nome
    caminho.write_text(texto, encoding="utf-8")
    return str(caminho)


OFX = """OFXHEADER:100
<OFX><BANKMSGSRSV1><STMTTRNRS><STMTRS><BANKTRANLIST>
<STMTTRN>
<TRNTYPE>DEBIT
<DTPOSTED>20261105120000
<TRNAMT>-45.90
<MEMO>Farmácia
</STMTTRN>
<STMTTRN>
<TRNTYPE>CREDIT
<DTPOSTED>20261106
<TRNAMT>1000.00
<MEMO>Freela
</STMTTRN>
</BANKTRANLIST></STMTRS></STMTTRNRS></BANKMSGSRSV1></OFX>
"""


class TestLeitores:

    def test_csv_com_ponto_e_virgula(self, tmp_path) -> None:
        caminho = _arquivo(tmp_path, "a.csv", "Data;Historico;Valor\n05/11/2026;Mercado;-45,90\n")
        assert LeitorCSV().ler(caminho) == [{"data": "05/11/2026", "historico": "Mercado", "valor": "-45,90"}]

    def test_csv_com_virgula_e_bom(self, tmp_path) -> None:
        caminho = _arquivo(tmp_path, "b.csv", "\ufeffdate,description\n2026-11-05,Mercado\n")
        assert LeitorCSV().ler(caminho) == [{"date": "2026-11-05", "description": "Mercado"}]

    def test_csv_vazio_devolve_lista_vazia(self, tmp_path) -> None:
        assert LeitorCSV().ler(_arquivo(tmp_path, "v.csv", "")) == []

    def test_json_lista_ou_objeto_com_transacoes(self, tmp_path) -> None:
        lista = _arquivo(tmp_path, "l.json", '[{"amount": 10.5, "type": "D"}]')
        objeto = _arquivo(tmp_path, "o.json", '{"transacoes": [{"amount": "10.5"}]}')
        assert LeitorJSON().ler(lista) == [{"amount": "10.5", "type": "D"}]
        assert LeitorJSON().ler(objeto) == [{"amount": "10.5"}]

    @pytest.mark.parametrize("conteudo", ['"texto"', '{"x": 1}', "[1, 2]", "{quebrado"])
    def test_json_invalido(self, tmp_path, conteudo) -> None:
        with pytest.raises(ValueError):
            LeitorJSON().ler(_arquivo(tmp_path, "i.json", conteudo))

    def test_ofx(self, tmp_path) -> None:
        linhas = LeitorOFX().ler(_arquivo(tmp_path, "e.ofx", OFX))
        assert linhas == [
            {"trntype": "DEBIT", "dtposted": "20261105120000", "trnamt": "-45.90", "memo": "Farmácia"},
            {"trntype": "CREDIT", "dtposted": "20261106", "trnamt": "1000.00", "memo": "Freela"},
        ]

    def test_arquivo_inexistente(self) -> None:
        with pytest.raises(OSError):
            LeitorCSV().ler("/nao/existe.csv")


class TestImportadores:

    def setup_method(self) -> None:
        self.conta, self.categoria = Conta("C"), Categoria("Importados")

    def test_banco_a_sinal_negativo_e_debito_e_valor_em_portugues(self) -> None:
        linhas = [
            {"data": "05/11/2026", "historico": "Mercado", "valor": "-1.234,56"},
            {"data": "06/11/2026", "historico": "Salário", "valor": "4.500,00"},
        ]
        debito, credito = ImportadorBancoA().importar(linhas, self.conta, self.categoria)
        assert (debito.tipo, debito.valor) == (TipoLancamento.DEBITO, Decimal("1234.56"))
        assert (credito.tipo, credito.valor) == (TipoLancamento.CREDITO, Decimal("4500.00"))
        assert debito.conta is self.conta and debito.categoria is self.categoria

    def test_banco_b_usa_tipo_d_ou_c(self) -> None:
        linhas = [
            {"date": "2026-11-05", "description": "Mercado", "amount": "45.90", "type": "D"},
            {"date": "2026-11-06", "description": "Freela", "amount": "100", "type": "c"},
        ]
        debito, credito = ImportadorBancoB().importar(linhas, self.conta, self.categoria)
        assert (debito.tipo, credito.tipo) == (TipoLancamento.DEBITO, TipoLancamento.CREDITO)
        assert debito.valor == Decimal("45.90")

    def test_ofx(self) -> None:
        linhas = [{"dtposted": "20261105120000", "trnamt": "-45.90", "memo": "Farmácia"}]
        [lanc] = ImportadorOFX().importar(linhas, self.conta, self.categoria)
        assert (str(lanc.data), lanc.tipo, lanc.valor) == ("2026-11-05", TipoLancamento.DEBITO, Decimal("45.90"))

    def test_erro_identifica_a_linha(self) -> None:
        linhas = [
            {"data": "05/11/2026", "historico": "Ok", "valor": "-1,00"},
            {"data": "05/11/2026", "historico": "Ruim", "valor": "abc"},
        ]
        with pytest.raises(ValueError, match="Linha 2"):
            ImportadorBancoA().importar(linhas, self.conta, self.categoria)

    def test_campo_ausente_e_nomeado(self) -> None:
        with pytest.raises(ValueError, match="Linha 1: campo 'valor' ausente"):
            ImportadorBancoA().importar([{"data": "05/11/2026", "historico": "x"}], self.conta, self.categoria)

    def test_tipo_desconhecido_no_banco_b(self) -> None:
        linha = {"date": "2026-11-05", "description": "x", "amount": "1", "type": "?"}
        with pytest.raises(ValueError, match="Linha 1"):
            ImportadorBancoB().importar([linha], self.conta, self.categoria)


class TestCriadores:

    @pytest.mark.parametrize("nome,classe", [("a.csv", LeitorCSV), ("A.JSON", LeitorJSON), ("x.ofx", LeitorOFX)])
    def test_criador_leitor_escolhe_pela_extensao(self, nome, classe) -> None:
        assert isinstance(CriadorLeitor().criar(nome), classe)

    def test_criador_leitor_formato_desconhecido(self) -> None:
        with pytest.raises(ValueError):
            CriadorLeitor().criar("extrato.pdf")

    def test_criador_importador_cobre_todas_as_origens(self) -> None:
        for origem in OrigemExtrato:
            assert isinstance(CriadorImportador().criar(origem), Importador)

    def test_criador_importador_escolhe_a_classe_certa(self) -> None:
        assert isinstance(CriadorImportador().criar(OrigemExtrato.BANCO_B), ImportadorBancoB)

    def test_criador_importador_origem_desconhecida(self) -> None:
        with pytest.raises(ValueError):
            CriadorImportador().criar("banco_c")
