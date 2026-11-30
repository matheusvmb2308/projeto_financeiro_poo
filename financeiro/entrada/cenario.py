"""Cenários com dados fixos: usam o sistema montado, sem saber onde os dados ficam."""

import os
import tempfile
from collections.abc import Callable
from datetime import date
from decimal import Decimal

from financeiro.aplicacao.exportador_relatorio import FormatoRelatorio
from financeiro.aplicacao.importador import OrigemExtrato
from financeiro.composicao import Aplicacao
from financeiro.dominio.estrategia_correcao import CorrecaoIPCA
from financeiro.dominio.estrategia_juros import JurosCompostos, JurosSimples
from financeiro.dominio.estrategia_rendimento import (
    RendimentoCDBPos,
    RendimentoCDBPre,
    RendimentoPoupanca,
)
from financeiro.dominio.eventos import LancamentoRegistrado

Saida = Callable[[str], None]


def _reais(valor: Decimal) -> str:
    return f"R$ {valor:.2f}"


def cenario_mes(app: Aplicacao, saida: Saida) -> None:
    """Um mês de lançamentos com uma meta que estoura, e o fechamento do período."""
    saida("== Cenário: um mês de lançamentos ==")
    conta = app.cadastrar_conta.executar("Conta Corrente", 1000)
    alimentacao = app.cadastrar_categoria.executar("Alimentação", agrupadora=True)
    restaurantes = app.cadastrar_categoria.executar("Restaurantes", pai_id=alimentacao.id)
    mercado = app.cadastrar_categoria.executar("Mercado", pai_id=alimentacao.id)
    transporte = app.cadastrar_categoria.executar("Transporte")
    salario = app.cadastrar_categoria.executar("Salário")
    app.definir_meta.executar(alimentacao.id, 500, 11, 2026)
    saida(f"Meta: Alimentação (inclui Restaurantes e Mercado) até {_reais(Decimal(500))} em 11/2026")

    lancamentos = [
        ("Salário de novembro", "3000", "01/11/2026", salario, "credito"),
        ("Compras do mês", "300", "05/11/2026", mercado, "debito"),
        ("Jantar de aniversário", "150", "10/11/2026", restaurantes, "debito"),
        ("Ônibus e aplicativo", "80", "12/11/2026", transporte, "debito"),
        ("Almoço de domingo", "120", "15/11/2026", restaurantes, "debito"),
    ]
    for descricao, valor, data, categoria, tipo in lancamentos:
        app.registrar_lancamento.executar(descricao, valor, data, categoria.id, conta.id, tipo)
        saida(f"  registrado: {descricao} ({tipo}, {_reais(Decimal(valor))})")

    saida(f"Saldo da conta: {_reais(app.consultar_saldo.executar(conta.id))}")
    for alerta in app.alertas.alertas():
        saida(f"ALERTA: {alerta}")

    fechamento = app.fechar_periodo.executar(11, 2026)
    resumo = app.consultar_extrato.executar(11, 2026).resumo()
    saida(f"Período {resumo['periodo']} {fechamento.status.value}: "
          f"{resumo['total_lancamentos']} lançamentos, débitos {_reais(resumo['total_debitos'])}, "
          f"créditos {_reais(resumo['total_creditos'])}, saldo {_reais(resumo['saldo_final'])}, "
          f"conciliação pendente: {'sim' if resumo['conciliacao_pendente'] else 'não'}")
    saida("Trilha de auditoria:")
    for linha in app.auditoria.linhas():
        saida(f"  {linha}")


def cenario_importacao(app: Aplicacao, saida: Saida) -> None:
    """Importa um extrato do Banco A, gera relatórios e mostra o 'tudo ou nada'."""
    saida("== Cenário: importação de extrato e relatórios ==")
    conta = app.cadastrar_conta.executar("Conta Banco A", 0)
    with tempfile.TemporaryDirectory() as pasta:
        bom = os.path.join(pasta, "extrato.csv")
        with open(bom, "w", encoding="utf-8") as arquivo:
            arquivo.write(
                "data;historico;valor\n"
                "03/11/2026;Salário;4.500,00\n"
                "05/11/2026;Supermercado;-632,40\n"
                "07/11/2026;Aplicativo de transporte;-28,90\n"
            )
        importados = app.importar_extrato.executar(bom, OrigemExtrato.BANCO_A, conta.id)
        saida(f"Importados {len(importados)} lançamentos de {os.path.basename(bom)}")
        saida(f"Saldo da conta: {_reais(app.consultar_saldo.executar(conta.id))}")

        ruim = os.path.join(pasta, "extrato_com_erro.csv")
        with open(ruim, "w", encoding="utf-8") as arquivo:
            arquivo.write("data;historico;valor\n08/11/2026;Padaria;-12,00\n09/11/2026;Linha quebrada;abc\n")
        try:
            app.importar_extrato.executar(ruim, OrigemExtrato.BANCO_A, conta.id)
        except ValueError as erro:
            saida(f"Importação recusada: {erro}")
        total = len(app.listar_lancamentos.executar(conta_id=conta.id))
        saida(f"Lançamentos na conta depois da falha: {total} (a linha boa não entrou: tudo ou nada)")

        for formato in FormatoRelatorio:
            caminho = os.path.join(pasta, f"relatorio.{formato.value}")
            app.gerar_relatorio_mensal.executar(11, 2026, formato, caminho)
            saida(f"Relatório {formato.name} gerado ({os.path.getsize(caminho)} bytes)")


def cenario_investimentos(app: Aplicacao, saida: Saida) -> None:
    """As três estratégias de rendimento, e juros e correção como regras intercambiáveis."""
    saida("== Cenário: investimentos, juros e correção ==")
    cdi = ["0.9"] * 12
    opcoes = [
        ("Poupança (0,5% ao mês)", RendimentoPoupanca("0.5")),
        ("CDB pré-fixado (12% ao ano)", RendimentoCDBPre("12")),
        ("CDB pós-fixado (110% do CDI)", RendimentoCDBPos("110", cdi)),
    ]
    for nome, estrategia in opcoes:
        r = app.simular_investimento.executar(nome, 10000, 12, estrategia)
        saida(f"{nome}: rendimento {_reais(r.rendimento)}, montante {_reais(r.montante)}")
    saida(f"Juros simples de 1% sobre R$ 1000,00 em 6 meses: {_reais(JurosSimples('1').calcular(Decimal(1000), 6))}")
    saida(f"Juros compostos de 1% sobre R$ 1000,00 em 6 meses: {_reais(JurosCompostos('1').calcular(Decimal(1000), 6))}")
    ipca = CorrecaoIPCA(["0.4", "0.5", "0.3", "0.6", "0.4", "0.5"])
    saida(f"R$ 1000,00 corrigidos pelo IPCA em 6 meses: {_reais(ipca.corrigir(Decimal(1000), 6))}")


def cenario_falha(app: Aplicacao, saida: Saida) -> None:
    """Uma reação que falha: o lançamento continua registrado e a falha fica anotada."""
    saida("== Cenário: uma reação falha ==")

    def reacao_quebrada(evento: LancamentoRegistrado) -> None:
        raise RuntimeError("serviço de aviso fora do ar")

    app.barramento.inscrever(LancamentoRegistrado, reacao_quebrada)
    conta = app.cadastrar_conta.executar("Conta Corrente", 100)
    categoria = app.cadastrar_categoria.executar("Lazer")
    app.registrar_lancamento.executar("Cinema", "40", date(2026, 11, 20), categoria.id, conta.id, "debito")
    saida(f"Lançamento registrado mesmo assim; saldo: {_reais(app.consultar_saldo.executar(conta.id))}")
    for linha in app.auditoria.linhas():
        saida(f"  {linha}")


CENARIOS: dict[str, Callable[[Aplicacao, Saida], None]] = {
    "mes": cenario_mes,
    "importacao": cenario_importacao,
    "investimentos": cenario_investimentos,
    "falha": cenario_falha,
}
