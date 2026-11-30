from decimal import Decimal

import pytest

from financeiro.aplicacao.cadastrar_categoria import CadastrarCategoria
from financeiro.aplicacao.cadastrar_conta import CadastrarConta
from financeiro.aplicacao.consultar_extrato import ConsultarExtrato
from financeiro.aplicacao.consultar_saldo import ConsultarSaldo
from financeiro.aplicacao.definir_meta import DefinirMeta
from financeiro.aplicacao.exportador_relatorio import FormatoRelatorio
from financeiro.aplicacao.fechar_periodo import FecharPeriodo
from financeiro.aplicacao.gerar_relatorio_mensal import GerarRelatorioMensal
from financeiro.aplicacao.listar_categorias import ListarCategorias
from financeiro.aplicacao.listar_lancamentos import ListarLancamentos
from financeiro.aplicacao.reabrir_periodo import ReabrirPeriodo
from financeiro.aplicacao.simular_investimento import SimularInvestimento
from financeiro.dominio.categoria import Categoria, CategoriaComposta
from financeiro.dominio.conta import Conta
from financeiro.dominio.estrategia_rendimento import RendimentoPoupanca
from financeiro.dominio.eventos import PeriodoFechado
from financeiro.dominio.fechamento import FechamentoFechadoError, StatusFechamento, TransicaoInvalidaError
from financeiro.dominio.repositorio_fechamento import FechamentoNaoEncontradoError
from financeiro.infraestrutura.criador_exportador import CriadorExportador
from tests.aplicacao.dubles import BarramentoEspiao
from tests.conftest import novo_lancamento


class TestCadastros:

    def test_cadastrar_conta(self, infra) -> None:
        conta = CadastrarConta(infra.contas).executar("Poupança", "10.5")
        assert infra.contas.obter(conta.id).saldo_inicial == Decimal("10.50")

    def test_cadastrar_conta_invalida_nao_guarda(self, infra) -> None:
        with pytest.raises(ValueError):
            CadastrarConta(infra.contas).executar("")
        assert infra.contas.listar() == []

    def test_cadastrar_categoria_raiz_e_subcategoria(self, infra) -> None:
        caso = CadastrarCategoria(infra.categorias)
        pai = caso.executar("Alimentação", agrupadora=True)
        filha = caso.executar("Mercado", pai_id=pai.id)
        assert filha.id is not None
        assert infra.categorias.obter(filha.id).caminho == "Alimentação / Mercado"

    def test_nao_aceita_subcategoria_dentro_de_folha(self, infra, categoria) -> None:
        with pytest.raises(ValueError, match="agrupadora"):
            CadastrarCategoria(infra.categorias).executar("Filha", pai_id=categoria.id)

    def test_listar_categorias_percorre_a_arvore(self, infra) -> None:
        cadastrar = CadastrarCategoria(infra.categorias)
        pai = cadastrar.executar("Alimentação", agrupadora=True)
        cadastrar.executar("Mercado", pai_id=pai.id)
        cadastrar.executar("Transporte")
        nomes = [c.caminho for c in ListarCategorias(infra.categorias).executar()]
        assert nomes == ["Alimentação", "Alimentação / Mercado", "Transporte"]


class TestMetaESaldo:

    def test_definir_meta(self, infra, categoria) -> None:
        meta = DefinirMeta(infra.metas, infra.categorias).executar(categoria.id, 200, 11, 2026)
        assert infra.metas.obter(meta.id).limite == Decimal("200.00")

    def test_nao_define_duas_metas_para_a_mesma_categoria_no_mes(self, infra, categoria) -> None:
        caso = DefinirMeta(infra.metas, infra.categorias)
        caso.executar(categoria.id, 200, 11, 2026)
        with pytest.raises(ValueError, match="Já existe"):
            caso.executar(categoria.id, 300, 11, 2026)
        caso.executar(categoria.id, 300, 12, 2026)

    def test_consultar_saldo(self, infra, conta, categoria) -> None:
        infra.lancamentos.adicionar_varios([
            novo_lancamento(conta, categoria, valor=30),
            novo_lancamento(conta, categoria, valor=500, tipo="credito"),
        ])
        assert ConsultarSaldo(infra.contas, infra.lancamentos).executar(conta.id) == Decimal("570.00")


class TestListarLancamentos:

    def test_filtros(self, infra, conta, categoria) -> None:
        outra = Conta("Outra")
        infra.contas.adicionar(outra)
        a = novo_lancamento(conta, categoria, data="05/11/2026")
        b = novo_lancamento(outra, categoria, data="05/11/2026")
        c = novo_lancamento(conta, categoria, data="05/12/2026")
        infra.lancamentos.adicionar_varios([a, b, c])
        listar = ListarLancamentos(infra.lancamentos).executar
        assert len(listar()) == 3
        assert [l.id for l in listar(conta_id=conta.id)] == [a.id, c.id]
        assert [l.id for l in listar(mes=11, ano=2026)] == [a.id, b.id]
        assert [l.id for l in listar(conta_id=conta.id, mes=11, ano=2026)] == [a.id]

    def test_mes_e_ano_juntos(self, infra) -> None:
        with pytest.raises(ValueError):
            ListarLancamentos(infra.lancamentos).executar(mes=11)


class TestFecharPeriodo:

    def _caso(self, infra):
        barramento = BarramentoEspiao()
        return FecharPeriodo(infra.fechamentos, infra.lancamentos, barramento), barramento

    def _lancar(self, infra, conta, categoria):
        infra.lancamentos.adicionar_varios([
            novo_lancamento(conta, categoria, valor=30, data="05/11/2026"),
            novo_lancamento(conta, categoria, valor=100, data="06/11/2026", tipo="credito"),
            novo_lancamento(conta, categoria, valor=999, data="01/12/2026"),
        ])

    def test_consolida_so_o_periodo_fecha_e_anuncia(self, infra, conta, categoria) -> None:
        self._lancar(infra, conta, categoria)
        caso, barramento = self._caso(infra)
        fechamento = caso.executar(11, 2026)
        assert fechamento.status is StatusFechamento.FECHADO
        assert fechamento.quantidade_lancamentos() == 2
        assert infra.fechamentos.obter(fechamento.id).status is StatusFechamento.FECHADO
        assert barramento.publicados == [PeriodoFechado(fechamento.id, 11, 2026, Decimal("70.00"), 2)]

    def test_periodo_vazio_pode_ser_fechado(self, infra) -> None:
        caso, _ = self._caso(infra)
        assert caso.executar(11, 2026).quantidade_lancamentos() == 0

    def test_fechar_de_novo_falha(self, infra, conta, categoria) -> None:
        self._lancar(infra, conta, categoria)
        caso, _ = self._caso(infra)
        caso.executar(11, 2026)
        with pytest.raises(FechamentoFechadoError):
            caso.executar(11, 2026)

    def test_reabrir_incluir_lancamento_novo_e_fechar(self, infra, conta, categoria) -> None:
        self._lancar(infra, conta, categoria)
        caso, _ = self._caso(infra)
        caso.executar(11, 2026)
        reaberto = ReabrirPeriodo(infra.fechamentos).executar(11, 2026)
        assert reaberto.status is StatusFechamento.ABERTO
        infra.lancamentos.adicionar(novo_lancamento(conta, categoria, valor=1, data="07/11/2026"))
        refechado = caso.executar(11, 2026)
        assert refechado.quantidade_lancamentos() == 3
        assert len(infra.fechamentos.listar()) == 1

    def test_reabrir_sem_fechamento_falha(self, infra) -> None:
        with pytest.raises(FechamentoNaoEncontradoError):
            ReabrirPeriodo(infra.fechamentos).executar(11, 2026)

    def test_reabrir_periodo_ja_aberto_e_transicao_invalida(self, infra, conta, categoria) -> None:
        caso, _ = self._caso(infra)
        caso.executar(11, 2026)
        ReabrirPeriodo(infra.fechamentos).executar(11, 2026)
        with pytest.raises(TransicaoInvalidaError):
            ReabrirPeriodo(infra.fechamentos).executar(11, 2026)


class TestExtratoERelatorio:

    def test_extrato_provisorio_quando_o_mes_nao_foi_fechado(self, infra, conta, categoria) -> None:
        infra.lancamentos.adicionar(novo_lancamento(conta, categoria, valor=30))
        extrato = ConsultarExtrato(infra.fechamentos, infra.lancamentos).executar(11, 2026)
        assert extrato.total_debitos() == Decimal("30.00")
        assert infra.fechamentos.listar() == []

    def test_extrato_usa_o_fechamento_quando_existe(self, infra, conta, categoria) -> None:
        infra.lancamentos.adicionar(novo_lancamento(conta, categoria, valor=30))
        FecharPeriodo(infra.fechamentos, infra.lancamentos, BarramentoEspiao()).executar(11, 2026)
        extrato = ConsultarExtrato(infra.fechamentos, infra.lancamentos).executar(11, 2026)
        assert extrato.total_lancamentos() == 1

    @pytest.mark.parametrize("formato", list(FormatoRelatorio))
    def test_gera_o_relatorio_em_cada_formato(self, infra, conta, categoria, tmp_path, formato) -> None:
        infra.lancamentos.adicionar(novo_lancamento(conta, categoria, valor="12.50", descricao="Pão"))
        caso = GerarRelatorioMensal(
            ConsultarExtrato(infra.fechamentos, infra.lancamentos), CriadorExportador()
        )
        caminho = str(tmp_path / f"r.{formato.value}")
        assert caso.executar(11, 2026, formato, caminho) == caminho
        conteudo = (tmp_path / f"r.{formato.value}").read_text(encoding="utf-8-sig")
        assert "Pão" in conteudo and "12.50" in conteudo and "11/2026" in conteudo


class TestSimularInvestimento:

    def test_resultado(self) -> None:
        r = SimularInvestimento().executar("Poupança", 10000, 12, RendimentoPoupanca("0.5"))
        assert (r.rendimento, r.montante, r.meses) == (Decimal("616.78"), Decimal("10616.78"), 12)
