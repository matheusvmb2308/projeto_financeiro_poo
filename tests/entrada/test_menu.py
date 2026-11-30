from collections.abc import Iterator

import pytest

from financeiro.composicao import montar_aplicacao
from financeiro.entrada.menu import Menu, preparar_cadastros


def _rodar(app, respostas: list[str]) -> str:
    fila: Iterator[str] = iter(respostas)
    saidas: list[str] = []

    def entrada(pergunta: str) -> str:
        try:
            return next(fila)
        except StopIteration:
            raise EOFError from None  # como o teclado quando a entrada acaba

    Menu(app, entrada=entrada, saida=saidas.append).executar()
    return "\n".join(saidas)


@pytest.fixture
def app():
    app = montar_aplicacao("memoria")
    preparar_cadastros(app)
    return app


class TestMenu:

    def test_sair(self, app) -> None:
        assert "Até logo!" in _rodar(app, ["0"])

    def test_fim_da_entrada_encerra(self, app) -> None:
        _rodar(app, [])

    def test_opcao_invalida(self, app) -> None:
        assert "Opção inválida." in _rodar(app, ["99", "0"])

    def test_preparar_cadastros_nao_duplica(self, app) -> None:
        preparar_cadastros(app)
        assert len(app.listar_contas.executar()) == 1

    def test_registrar_lancamento_e_ver_saldo(self, app) -> None:
        saida = _rodar(app, ["5", "Mercado", "45,90", "05/11/2026", "1", "4", "d", "1", "0"])
        assert "Lançamento 1 registrado." in saida
        assert "[1] Conta Corrente: R$ -45.90" in saida

    def test_erro_de_dominio_vira_mensagem_e_o_menu_continua(self, app) -> None:
        saida = _rodar(app, ["5", "Mercado", "-1", "05/11/2026", "1", "4", "d", "0"])
        assert "Erro: O valor do lançamento deve ser maior que zero" in saida
        assert "Traceback" not in saida and "Até logo!" in saida

    def test_numero_invalido_vira_mensagem(self, app) -> None:
        assert "Erro: 'abc' não é um número inteiro" in _rodar(app, ["5", "x", "1", "05/11/2026", "abc", "0"])

    def test_conta_inexistente_vira_mensagem(self, app) -> None:
        saida = _rodar(app, ["5", "x", "1", "05/11/2026", "99", "4", "d", "0"])
        assert "Erro: Conta 99 não encontrada" in saida

    def test_meta_estourada_mostra_alerta(self, app) -> None:
        saida = _rodar(app, [
            "7", "1", "100", "11", "2026",
            "5", "Jantar", "150", "05/11/2026", "1", "2", "d",
            "0",
        ])
        assert "ALERTA: Meta estourada em Alimentação" in saida

    def test_cadastrar_categoria_e_listar(self, app) -> None:
        saida = _rodar(app, ["4", "Padaria", "1", "n", "3", "0"])
        assert "[6] Alimentação / Padaria" in saida

    def test_subcategoria_em_folha_vira_mensagem(self, app) -> None:
        saida = _rodar(app, ["4", "Filha", "4", "n", "0"])
        assert "Erro: 'Transporte' não é uma categoria agrupadora" in saida

    def test_fechar_extrato_e_reabrir(self, app) -> None:
        saida = _rodar(app, [
            "5", "Salário", "1000", "01/11/2026", "1", "5", "c",
            "9", "11", "2026", "11", "11", "2026", "10", "11", "2026", "9", "11", "2026", "0",
        ])
        assert "Período fechado com 1 lançamentos." in saida
        assert "Saldo final: R$ 1000.00" in saida
        assert "Período 11/2026 reaberto." in saida

    def test_fechar_duas_vezes_vira_mensagem(self, app) -> None:
        saida = _rodar(app, ["9", "11", "2026", "9", "11", "2026", "0"])
        assert "Erro: O período 11/2026 já está fechado" in saida

    def test_importar_e_exportar(self, app, tmp_path) -> None:
        extrato = tmp_path / "extrato.csv"
        extrato.write_text("data;historico;valor\n03/11/2026;Salário;4.500,00\n", encoding="utf-8")
        relatorio = tmp_path / "saida.html"
        saida = _rodar(app, ["8", str(extrato), "1", "1", "12", "11", "2026", "2", str(relatorio), "0"])
        assert "1 lançamentos importados." in saida
        assert "Salário" in relatorio.read_text(encoding="utf-8")

    def test_importar_arquivo_inexistente_vira_mensagem(self, app) -> None:
        saida = _rodar(app, ["8", "/nao/existe.csv", "1", "1", "0"])
        assert "Erro:" in saida and "Até logo!" in saida

    def test_importar_formato_nao_suportado(self, app) -> None:
        assert "Formato de arquivo não suportado" in _rodar(app, ["8", "x.pdf", "1", "1", "0"])

    def test_simular_investimento(self, app) -> None:
        saida = _rodar(app, ["13", "Reserva", "10000", "12", "1", "0,5", "0"])
        assert "Reserva: rendimento R$ 616.78; montante R$ 10616.78" in saida

    def test_simular_tipo_invalido(self, app) -> None:
        assert "Erro: Tipo de investimento inválido" in _rodar(app, ["13", "x", "100", "12", "9", "0"])

    def test_alertas_e_auditoria(self, app) -> None:
        saida = _rodar(app, ["14", "0"])
        assert "(nenhum)" in saida and "(vazia)" in saida
