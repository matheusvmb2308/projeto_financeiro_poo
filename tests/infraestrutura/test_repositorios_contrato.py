"""Suíte de contrato: nenhum teste menciona uma implementação. A fixture `infra`
(conftest) devolve memória e SQLite, e todos os testes rodam nas duas."""

from datetime import date
from decimal import Decimal

import pytest

from financeiro.dominio.categoria import Categoria, CategoriaComposta
from financeiro.dominio.conta import Conta
from financeiro.dominio.fechamento import Fechamento, StatusFechamento
from financeiro.dominio.meta import Meta
from financeiro.dominio.repositorio_categoria import CategoriaNaoEncontradaError
from financeiro.dominio.repositorio_conta import ContaNaoEncontradaError
from financeiro.dominio.repositorio_fechamento import FechamentoNaoEncontradoError
from financeiro.dominio.repositorio_lancamento import LancamentoNaoEncontradoError
from financeiro.dominio.repositorio_meta import MetaNaoEncontradaError
from tests.conftest import Infra, novo_lancamento


class TestRepositorioConta:

    def test_adicionar_atribui_identidade(self, infra: Infra) -> None:
        conta = Conta("Corrente", 50)
        infra.contas.adicionar(conta)
        assert conta.id is not None

    def test_identidades_sao_diferentes(self, infra: Infra) -> None:
        a, b = Conta("A"), Conta("B")
        infra.contas.adicionar(a)
        infra.contas.adicionar(b)
        assert a.id != b.id

    def test_adicionar_duas_vezes_falha(self, infra: Infra, conta: Conta) -> None:
        with pytest.raises(ValueError):
            infra.contas.adicionar(conta)

    def test_obter_devolve_os_dados(self, infra: Infra, conta: Conta) -> None:
        obtida = infra.contas.obter(conta.id)
        assert (obtida.nome, obtida.saldo_inicial) == ("Corrente", Decimal("100.00"))

    def test_obter_inexistente_falha(self, infra: Infra) -> None:
        with pytest.raises(ContaNaoEncontradaError):
            infra.contas.obter(99)

    def test_listar_por_ordem(self, infra: Infra, conta: Conta) -> None:
        outra = Conta("Outra")
        infra.contas.adicionar(outra)
        assert [c.id for c in infra.contas.listar()] == [conta.id, outra.id]

    def test_atualizar_registra_a_mudanca(self, infra: Infra, conta: Conta) -> None:
        conta.alterar_nome("Renomeada")
        infra.contas.atualizar(conta)
        assert infra.contas.obter(conta.id).nome == "Renomeada"

    def test_atualizar_conta_nunca_guardada_falha(self, infra: Infra) -> None:
        with pytest.raises(ContaNaoEncontradaError):
            infra.contas.atualizar(Conta("Solta"))


class TestRepositorioCategoria:

    def _arvore(self, infra: Infra) -> tuple[CategoriaComposta, Categoria, Categoria]:
        alimentacao = CategoriaComposta("Alimentação")
        restaurantes, mercado = Categoria("Restaurantes"), Categoria("Mercado")
        alimentacao.adicionar_filha(restaurantes)
        alimentacao.adicionar_filha(mercado)
        infra.categorias.adicionar(alimentacao)
        return alimentacao, restaurantes, mercado

    def test_adicionar_guarda_a_arvore_inteira_com_identidades(self, infra: Infra) -> None:
        arvore = self._arvore(infra)
        assert all(c.id is not None for c in arvore)
        assert len({c.id for c in arvore}) == 3

    def test_obter_devolve_a_arvore_com_o_tipo_certo(self, infra: Infra) -> None:
        alimentacao, restaurantes, _ = self._arvore(infra)
        obtida = infra.categorias.obter(alimentacao.id)
        assert isinstance(obtida, CategoriaComposta)
        assert [f.nome for f in obtida.filhas] == ["Restaurantes", "Mercado"]

    def test_obter_uma_filha_conhece_o_caminho(self, infra: Infra) -> None:
        _, restaurantes, _ = self._arvore(infra)
        obtida = infra.categorias.obter(restaurantes.id)
        assert not obtida.agrupadora
        assert obtida.caminho == "Alimentação / Restaurantes"

    def test_listar_devolve_so_as_raizes(self, infra: Infra) -> None:
        alimentacao, _, _ = self._arvore(infra)
        transporte = Categoria("Transporte")
        infra.categorias.adicionar(transporte)
        assert [c.nome for c in infra.categorias.listar()] == ["Alimentação", "Transporte"]

    def test_atualizar_guarda_filha_nova_e_o_nome(self, infra: Infra) -> None:
        alimentacao, _, _ = self._arvore(infra)
        pai = infra.categorias.obter(alimentacao.id)
        nova = Categoria("Padaria")
        pai.adicionar_filha(nova)
        pai.alterar_nome("Comida")
        infra.categorias.atualizar(pai)
        assert nova.id is not None
        relida = infra.categorias.obter(alimentacao.id)
        assert relida.nome == "Comida"
        assert [f.nome for f in relida.filhas] == ["Restaurantes", "Mercado", "Padaria"]

    def test_buscar_por_nome_sem_diferenciar_maiusculas(self, infra: Infra) -> None:
        self._arvore(infra)
        assert infra.categorias.buscar_por_nome("mercado").nome == "Mercado"
        assert infra.categorias.buscar_por_nome("Inexistente") is None

    def test_obter_inexistente_falha(self, infra: Infra) -> None:
        with pytest.raises(CategoriaNaoEncontradaError):
            infra.categorias.obter(99)

    def test_adicionar_filha_de_pai_nao_guardado_falha(self, infra: Infra) -> None:
        pai = CategoriaComposta("Pai")
        pai.adicionar_filha(Categoria("Filha"))
        with pytest.raises(ValueError):
            infra.categorias.adicionar(pai.filhas[0])

    def test_adicionar_duas_vezes_falha(self, infra: Infra, categoria: Categoria) -> None:
        with pytest.raises(ValueError):
            infra.categorias.adicionar(categoria)

    def test_atualizar_nunca_guardada_falha(self, infra: Infra) -> None:
        with pytest.raises(CategoriaNaoEncontradaError):
            infra.categorias.atualizar(Categoria("Solta"))


class TestRepositorioLancamento:

    def test_adicionar_atribui_identidade(self, infra, conta, categoria) -> None:
        lanc = novo_lancamento(conta, categoria)
        infra.lancamentos.adicionar(lanc)
        assert lanc.id is not None

    def test_obter_devolve_os_dados_com_conta_e_categoria(self, infra, conta, categoria) -> None:
        lanc = novo_lancamento(conta, categoria, valor="12.34", descricao="Padaria")
        infra.lancamentos.adicionar(lanc)
        obtido = infra.lancamentos.obter(lanc.id)
        assert (obtido.descricao, obtido.valor, obtido.data) == ("Padaria", Decimal("12.34"), date(2026, 11, 5))
        assert obtido.conta.id == conta.id and obtido.conta.nome == "Corrente"
        assert obtido.categoria.id == categoria.id

    def test_obter_inexistente_falha(self, infra) -> None:
        with pytest.raises(LancamentoNaoEncontradoError):
            infra.lancamentos.obter(99)

    def test_so_guarda_se_conta_e_categoria_ja_foram_guardadas(self, infra, conta, categoria) -> None:
        with pytest.raises(ValueError):
            infra.lancamentos.adicionar(novo_lancamento(Conta("Solta"), categoria))
        with pytest.raises(ValueError):
            infra.lancamentos.adicionar(novo_lancamento(conta, Categoria("Solta")))

    def test_adicionar_duas_vezes_falha(self, infra, conta, categoria) -> None:
        lanc = novo_lancamento(conta, categoria)
        infra.lancamentos.adicionar(lanc)
        with pytest.raises(ValueError):
            infra.lancamentos.adicionar(lanc)

    def test_atualizar_registra_a_mudanca(self, infra, conta, categoria) -> None:
        lanc = novo_lancamento(conta, categoria)
        infra.lancamentos.adicionar(lanc)
        obtido = infra.lancamentos.obter(lanc.id)
        obtido.alterar_valor("99.99")
        obtido.alterar_data("07/11/2026")
        infra.lancamentos.atualizar(obtido)
        relido = infra.lancamentos.obter(lanc.id)
        assert (relido.valor, relido.data) == (Decimal("99.99"), date(2026, 11, 7))

    def test_atualizar_nunca_guardado_falha(self, infra, conta, categoria) -> None:
        with pytest.raises(LancamentoNaoEncontradoError):
            infra.lancamentos.atualizar(novo_lancamento(conta, categoria))

    def test_listar_por_conta(self, infra, conta, categoria) -> None:
        outra = Conta("Outra")
        infra.contas.adicionar(outra)
        meu, alheio = novo_lancamento(conta, categoria), novo_lancamento(outra, categoria)
        infra.lancamentos.adicionar_varios([meu, alheio])
        assert [l.id for l in infra.lancamentos.listar_por_conta(conta.id)] == [meu.id]

    def test_listar_por_periodo_ordena_por_data_e_depois_id(self, infra, conta, categoria) -> None:
        tarde = novo_lancamento(conta, categoria, data="20/11/2026")
        cedo = novo_lancamento(conta, categoria, data="02/11/2026")
        outro_mes = novo_lancamento(conta, categoria, data="01/12/2026")
        virada = novo_lancamento(conta, categoria, data="30/11/2026")
        infra.lancamentos.adicionar_varios([tarde, cedo, outro_mes, virada])
        assert [l.id for l in infra.lancamentos.listar_por_periodo(11, 2026)] == [cedo.id, tarde.id, virada.id]
        assert [l.id for l in infra.lancamentos.listar_por_periodo(12, 2026)] == [outro_mes.id]

    def test_listar_por_periodo_de_dezembro_nao_vaza_para_janeiro(self, infra, conta, categoria) -> None:
        dez = novo_lancamento(conta, categoria, data="31/12/2026")
        jan = novo_lancamento(conta, categoria, data="01/01/2027")
        infra.lancamentos.adicionar_varios([dez, jan])
        assert [l.id for l in infra.lancamentos.listar_por_periodo(12, 2026)] == [dez.id]

    def test_adicionar_varios_guarda_todos_na_ordem(self, infra, conta, categoria) -> None:
        lancs = [novo_lancamento(conta, categoria, descricao=f"L{i}") for i in range(3)]
        infra.lancamentos.adicionar_varios(lancs)
        assert [l.id for l in infra.lancamentos.listar()] == [l.id for l in lancs]

    def test_adicionar_varios_e_tudo_ou_nada(self, infra, conta, categoria) -> None:
        guardado = novo_lancamento(conta, categoria)
        infra.lancamentos.adicionar(guardado)
        novo1, novo2 = novo_lancamento(conta, categoria), novo_lancamento(conta, categoria)
        with pytest.raises(ValueError):
            infra.lancamentos.adicionar_varios([novo1, guardado, novo2])
        assert novo1.id is None and novo2.id is None
        assert len(infra.lancamentos.listar()) == 1

    def test_adicionar_varios_rejeita_repeticao_na_lista(self, infra, conta, categoria) -> None:
        lanc = novo_lancamento(conta, categoria)
        with pytest.raises(ValueError):
            infra.lancamentos.adicionar_varios([lanc, lanc])
        assert lanc.id is None


class TestRepositorioMeta:

    def test_adicionar_obter_e_listar(self, infra, categoria) -> None:
        meta = Meta(categoria, 300, 11, 2026)
        infra.metas.adicionar(meta)
        obtida = infra.metas.obter(meta.id)
        assert (obtida.limite, obtida.mes, obtida.ano) == (Decimal("300.00"), 11, 2026)
        assert obtida.categoria.id == categoria.id
        assert [m.id for m in infra.metas.listar()] == [meta.id]

    def test_listar_por_periodo(self, infra, categoria) -> None:
        nov, dez = Meta(categoria, 100, 11, 2026), Meta(categoria, 100, 12, 2026)
        infra.metas.adicionar(nov)
        infra.metas.adicionar(dez)
        assert [m.id for m in infra.metas.listar_por_periodo(12, 2026)] == [dez.id]

    def test_categoria_precisa_estar_guardada(self, infra) -> None:
        with pytest.raises(ValueError):
            infra.metas.adicionar(Meta(Categoria("Solta"), 100, 11, 2026))

    def test_obter_inexistente_e_atualizar_nunca_guardada(self, infra, categoria) -> None:
        with pytest.raises(MetaNaoEncontradaError):
            infra.metas.obter(99)
        with pytest.raises(MetaNaoEncontradaError):
            infra.metas.atualizar(Meta(categoria, 100, 11, 2026))

    def test_atualizar_registra_a_mudanca(self, infra, categoria) -> None:
        meta = Meta(categoria, 100, 11, 2026)
        infra.metas.adicionar(meta)
        outra = Meta(categoria, 250, 11, 2026)
        outra.atribuir_id(meta.id)
        infra.metas.atualizar(outra)
        assert infra.metas.obter(meta.id).limite == Decimal("250.00")


class TestRepositorioFechamento:

    def _fechamento(self, infra, conta, categoria, quantidade=2) -> Fechamento:
        fechamento = Fechamento(11, 2026)
        lancs = [novo_lancamento(conta, categoria, valor=10 * (i + 1)) for i in range(quantidade)]
        infra.lancamentos.adicionar_varios(lancs)
        for lanc in lancs:
            fechamento.adicionar_lancamento(lanc)
        return fechamento

    def test_adicionar_e_obter_com_os_lancamentos(self, infra, conta, categoria) -> None:
        fechamento = self._fechamento(infra, conta, categoria)
        infra.fechamentos.adicionar(fechamento)
        obtido = infra.fechamentos.obter(fechamento.id)
        assert (obtido.mes, obtido.ano, obtido.status) == (11, 2026, StatusFechamento.ABERTO)
        assert {l.id for l in obtido.lancamentos} == {l.id for l in fechamento.lancamentos}
        assert obtido.calcular_total() == Decimal("-30.00")

    def test_estado_fechado_e_restaurado(self, infra, conta, categoria) -> None:
        fechamento = self._fechamento(infra, conta, categoria)
        fechamento.fechar()
        infra.fechamentos.adicionar(fechamento)
        assert infra.fechamentos.obter(fechamento.id).status is StatusFechamento.FECHADO

    def test_atualizar_registra_estado_e_lancamentos(self, infra, conta, categoria) -> None:
        fechamento = self._fechamento(infra, conta, categoria, quantidade=1)
        infra.fechamentos.adicionar(fechamento)
        obtido = infra.fechamentos.obter(fechamento.id)
        extra = novo_lancamento(conta, categoria, valor=5)
        infra.lancamentos.adicionar(extra)
        obtido.adicionar_lancamento(extra)
        obtido.fechar()
        infra.fechamentos.atualizar(obtido)
        relido = infra.fechamentos.obter(fechamento.id)
        assert relido.status is StatusFechamento.FECHADO
        assert relido.quantidade_lancamentos() == 2

    def test_listar_por_periodo(self, infra, conta, categoria) -> None:
        fechamento = self._fechamento(infra, conta, categoria)
        infra.fechamentos.adicionar(fechamento)
        assert [f.id for f in infra.fechamentos.listar_por_periodo(11, 2026)] == [fechamento.id]
        assert infra.fechamentos.listar_por_periodo(10, 2026) == []
        assert [f.id for f in infra.fechamentos.listar()] == [fechamento.id]

    def test_lancamentos_precisam_estar_guardados(self, infra, conta, categoria) -> None:
        fechamento = Fechamento(11, 2026)
        fechamento.adicionar_lancamento(novo_lancamento(conta, categoria))
        with pytest.raises(ValueError):
            infra.fechamentos.adicionar(fechamento)

    def test_obter_inexistente_e_atualizar_nunca_guardado(self, infra) -> None:
        with pytest.raises(FechamentoNaoEncontradoError):
            infra.fechamentos.obter(99)
        with pytest.raises(FechamentoNaoEncontradoError):
            infra.fechamentos.atualizar(Fechamento(11, 2026))
