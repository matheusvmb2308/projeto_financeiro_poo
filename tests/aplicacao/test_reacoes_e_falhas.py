"""Integração do fluxo de eventos pela raiz de composição, nas duas configurações."""

import pytest

from financeiro.composicao import montar_aplicacao
from financeiro.dominio.eventos import LancamentoRegistrado


def _preparar(app):
    conta = app.cadastrar_conta.executar("Corrente", 1000)
    categoria = app.cadastrar_categoria.executar("Lazer")
    return conta, categoria


@pytest.mark.parametrize("armazenamento", ["memoria", "sqlite"])
class TestReacoes:

    def test_meta_estourada_avisa_e_audita_sem_o_caso_de_uso_conhecer_a_meta(self, armazenamento) -> None:
        app = montar_aplicacao(armazenamento)
        conta, categoria = _preparar(app)
        app.definir_meta.executar(categoria.id, 100, 11, 2026)
        app.registrar_lancamento.executar("Cinema", 70, "10/11/2026", categoria.id, conta.id, "debito")
        assert app.alertas.alertas() == []
        app.registrar_lancamento.executar("Show", 50, "11/11/2026", categoria.id, conta.id, "debito")
        assert len(app.alertas.alertas()) == 1 and "Lazer" in app.alertas.alertas()[0]
        tipos = [linha.split(":")[0] for linha in app.auditoria.linhas()]
        assert tipos == ["LancamentoRegistrado", "LancamentoRegistrado", "MetaEstourada"]

    def test_fechar_periodo_entra_na_auditoria(self, armazenamento) -> None:
        app = montar_aplicacao(armazenamento)
        app.fechar_periodo.executar(11, 2026)
        assert app.auditoria.linhas()[-1].startswith("PeriodoFechado")

    def test_reacao_que_falha_nao_desfaz_o_lancamento_e_as_outras_seguem(self, armazenamento) -> None:
        falhas: list[str] = []
        app = montar_aplicacao(armazenamento, registrar=falhas.append)
        conta, categoria = _preparar(app)

        def reacao_quebrada(evento) -> None:
            raise RuntimeError("serviço fora do ar")

        executadas: list[object] = []
        app.barramento.inscrever(LancamentoRegistrado, reacao_quebrada)
        app.barramento.inscrever(LancamentoRegistrado, executadas.append)

        app.registrar_lancamento.executar("Cinema", 40, "10/11/2026", categoria.id, conta.id, "debito")

        assert len(app.listar_lancamentos.executar()) == 1  # o fato continua verdadeiro
        assert len(executadas) == 1  # a reação seguinte rodou
        assert len(falhas) == 1 and "reacao_quebrada" in falhas[0] and "serviço fora do ar" in falhas[0]
        assert any(l.startswith("FALHA:") for l in app.auditoria.linhas())  # quem vai olhar

    def test_falha_na_meta_nao_impede_o_registro(self, armazenamento) -> None:
        app = montar_aplicacao(armazenamento, registrar=lambda mensagem: None)
        conta, categoria = _preparar(app)
        app.definir_meta.executar(categoria.id, 10, 11, 2026)

        def alerta_quebrado(evento) -> None:
            raise RuntimeError("falha ao alertar")

        # troca o canal de alertas por um que falha: a meta estoura, o alerta falha, o lançamento fica
        from financeiro.dominio.eventos import MetaEstourada

        app.barramento.inscrever(MetaEstourada, alerta_quebrado)
        app.registrar_lancamento.executar("Show", 50, "10/11/2026", categoria.id, conta.id, "debito")
        assert len(app.listar_lancamentos.executar()) == 1
        assert any("falha ao alertar" in l for l in app.auditoria.linhas())
