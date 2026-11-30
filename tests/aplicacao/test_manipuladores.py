"""Cada manipulador é testado sozinho, recebendo um evento montado à mão."""

from datetime import date
from decimal import Decimal

from financeiro.aplicacao.manipuladores.alertar_meta_estourada import AlertarMetaEstourada
from financeiro.aplicacao.manipuladores.registrar_auditoria import RegistrarAuditoria
from financeiro.aplicacao.manipuladores.verificar_metas import VerificarMetas
from financeiro.dominio.categoria import Categoria, CategoriaComposta
from financeiro.dominio.eventos import LancamentoRegistrado, MetaEstourada
from financeiro.dominio.meta import Meta
from financeiro.dominio.tipo_lancamento import TipoLancamento
from financeiro.infraestrutura.central_alertas_memoria import CentralDeAlertasEmMemoria
from financeiro.infraestrutura.registro_auditoria_memoria import RegistroAuditoriaMemoria
from tests.aplicacao.dubles import BarramentoEspiao
from tests.conftest import novo_lancamento


class TestVerificarMetas:

    def _preparar(self, infra, conta, limite=100):
        alimentacao, mercado = CategoriaComposta("Alimentação"), Categoria("Mercado")
        alimentacao.adicionar_filha(mercado)
        infra.categorias.adicionar(alimentacao)
        infra.metas.adicionar(Meta(alimentacao, limite, 11, 2026))
        barramento = BarramentoEspiao()
        return VerificarMetas(infra.metas, infra.lancamentos, barramento), barramento, mercado

    def _registrar(self, infra, conta, categoria, valor, tipo=TipoLancamento.DEBITO, data="05/11/2026"):
        lanc = novo_lancamento(conta, categoria, valor=valor, tipo=tipo, data=data)
        infra.lancamentos.adicionar(lanc)
        return LancamentoRegistrado.de(lanc)

    def test_anuncia_quando_o_gasto_passa_do_limite_contando_subcategorias(self, infra, conta) -> None:
        manipulador, barramento, mercado = self._preparar(infra, conta)
        manipulador(self._registrar(infra, conta, mercado, 60))
        assert barramento.publicados == []
        manipulador(self._registrar(infra, conta, mercado, 60))
        [evento] = barramento.publicados
        assert isinstance(evento, MetaEstourada)
        assert (evento.gasto, evento.limite, evento.mes, evento.ano) == (Decimal("120.00"), Decimal("100.00"), 11, 2026)

    def test_nao_repete_o_aviso_a_cada_gasto_seguinte(self, infra, conta) -> None:
        manipulador, barramento, mercado = self._preparar(infra, conta)
        for valor in (60, 60, 30, 30):
            manipulador(self._registrar(infra, conta, mercado, valor))
        assert len(barramento.publicados) == 1

    def test_ignora_credito_outra_categoria_e_outro_mes(self, infra, conta) -> None:
        manipulador, barramento, mercado = self._preparar(infra, conta)
        outra = Categoria("Transporte")
        infra.categorias.adicionar(outra)
        manipulador(self._registrar(infra, conta, mercado, 500, tipo=TipoLancamento.CREDITO))
        manipulador(self._registrar(infra, conta, outra, 500))
        manipulador(self._registrar(infra, conta, mercado, 500, data="05/12/2026"))
        assert barramento.publicados == []

    def test_sem_metas_no_mes_nao_faz_nada(self, infra, conta, categoria) -> None:
        barramento = BarramentoEspiao()
        VerificarMetas(infra.metas, infra.lancamentos, barramento)(self._registrar(infra, conta, categoria, 999))
        assert barramento.publicados == []


class TestAlertarMetaEstourada:

    def test_emite_um_alerta_legivel(self, infra, categoria) -> None:
        central = CentralDeAlertasEmMemoria()
        evento = MetaEstourada(1, categoria.id, Decimal("100"), Decimal("120.5"), 11, 2026)
        AlertarMetaEstourada(infra.categorias, central)(evento)
        assert central.alertas() == [
            "Meta estourada em Mercado (11/2026): gasto de R$ 120.50 para um limite de R$ 100.00"
        ]


class TestRegistrarAuditoria:

    def test_grava_uma_linha_por_evento_de_qualquer_tipo(self) -> None:
        registro = RegistroAuditoriaMemoria()
        manipulador = RegistrarAuditoria(registro)
        manipulador(LancamentoRegistrado(1, 2, 3, TipoLancamento.DEBITO, Decimal("5.00"), date(2026, 11, 1)))
        manipulador(MetaEstourada(7, 3, Decimal("1.00"), Decimal("2.00"), 11, 2026))
        assert registro.linhas() == [
            "LancamentoRegistrado: lancamento_id=1, conta_id=2, categoria_id=3, tipo=debito, valor=5.00, data=2026-11-01",
            "MetaEstourada: meta_id=7, categoria_id=3, limite=1.00, gasto=2.00, mes=11, ano=2026",
        ]
