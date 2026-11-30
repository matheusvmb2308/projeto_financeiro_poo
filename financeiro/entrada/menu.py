"""Menu de terminal: adaptador de entrada. Só chama casos de uso e traduz os erros."""

from collections.abc import Callable
from datetime import date
from decimal import Decimal

from financeiro.aplicacao.exportador_relatorio import FormatoRelatorio
from financeiro.aplicacao.importador import OrigemExtrato
from financeiro.composicao import Aplicacao
from financeiro.dominio.erros import ErroDeDominio
from financeiro.dominio.estrategia_rendimento import (
    EstrategiaRendimento,
    RendimentoCDBPos,
    RendimentoCDBPre,
    RendimentoPoupanca,
)

Entrada = Callable[[str], str]
Saida = Callable[[str], None]


def _reais(valor: Decimal) -> str:
    return f"R$ {valor:.2f}"


def preparar_cadastros(app: Aplicacao) -> None:
    """Na primeira execução (banco vazio) cria uma conta e categorias para começar.
    Nas seguintes, não duplica nada: os dados guardados continuam lá."""
    if app.listar_contas.executar():
        return
    app.cadastrar_conta.executar("Conta Corrente", 0)
    alimentacao = app.cadastrar_categoria.executar("Alimentação", agrupadora=True)
    app.cadastrar_categoria.executar("Restaurantes", pai_id=alimentacao.id)
    app.cadastrar_categoria.executar("Mercado", pai_id=alimentacao.id)
    app.cadastrar_categoria.executar("Transporte")
    app.cadastrar_categoria.executar("Salário")


class Menu:

    def __init__(self, app: Aplicacao, entrada: Entrada = input, saida: Saida = print) -> None:
        self._app = app
        self._entrada = entrada
        self._saida = saida
        self._alertas_vistos = len(app.alertas.alertas())
        self._opcoes: dict[str, tuple[str, Callable[[], None]]] = {
            "1": ("Listar contas e saldos", self._listar_contas),
            "2": ("Cadastrar conta", self._cadastrar_conta),
            "3": ("Listar categorias", self._listar_categorias),
            "4": ("Cadastrar categoria", self._cadastrar_categoria),
            "5": ("Registrar lançamento", self._registrar_lancamento),
            "6": ("Listar lançamentos", self._listar_lancamentos),
            "7": ("Definir meta de gasto", self._definir_meta),
            "8": ("Importar extrato", self._importar_extrato),
            "9": ("Fechar período", self._fechar_periodo),
            "10": ("Reabrir período", self._reabrir_periodo),
            "11": ("Extrato do mês", self._extrato),
            "12": ("Exportar relatório do mês", self._exportar),
            "13": ("Simular investimento", self._simular),
            "14": ("Ver alertas e auditoria", self._alertas_e_auditoria),
        }

    def executar(self) -> None:
        while True:
            self._saida("\n=== Controle Financeiro ===")
            for numero, (rotulo, _) in self._opcoes.items():
                self._saida(f"{numero:>2}. {rotulo}")
            self._saida(" 0. Sair")
            try:
                escolha = self._entrada("Escolha uma opção: ").strip()
            except EOFError:
                return
            if escolha == "0":
                self._saida("Até logo!")
                return
            if escolha not in self._opcoes:
                self._saida("Opção inválida.")
                continue
            try:
                self._opcoes[escolha][1]()
            except (ErroDeDominio, ValueError, OSError) as erro:
                # Traduz a exceção para a linguagem do terminal: mensagem, sem traceback.
                self._saida(f"Erro: {erro}")

    # --- leitura de campos -------------------------------------------------

    def _texto(self, pergunta: str) -> str:
        return self._entrada(f"{pergunta}: ").strip()

    def _inteiro(self, pergunta: str) -> int:
        texto = self._texto(pergunta)
        try:
            return int(texto)
        except ValueError:
            raise ValueError(f"'{texto}' não é um número inteiro") from None

    def _inteiro_opcional(self, pergunta: str) -> int | None:
        texto = self._texto(f"{pergunta} (Enter para nenhum)")
        return int(texto) if texto else None

    def _valor(self, pergunta: str) -> str:
        return self._texto(pergunta).replace(",", ".")

    # --- opções ------------------------------------------------------------

    def _listar_contas(self) -> None:
        for conta in self._app.listar_contas.executar():
            saldo = self._app.consultar_saldo.executar(conta.id)
            self._saida(f"[{conta.id}] {conta.nome}: {_reais(saldo)}")

    def _cadastrar_conta(self) -> None:
        conta = self._app.cadastrar_conta.executar(self._texto("Nome"), self._valor("Saldo inicial"))
        self._saida(f"Conta {conta.id} criada.")

    def _listar_categorias(self) -> None:
        for categoria in self._app.listar_categorias.executar():
            tipo = " (agrupadora)" if categoria.agrupadora else ""
            self._saida(f"[{categoria.id}] {categoria.caminho}{tipo}")

    def _cadastrar_categoria(self) -> None:
        nome = self._texto("Nome")
        pai_id = self._inteiro_opcional("Id da categoria pai")
        agrupadora = self._texto("Agrupa outras categorias? (s/n)").lower() == "s"
        categoria = self._app.cadastrar_categoria.executar(nome, pai_id, agrupadora)
        self._saida(f"Categoria {categoria.id} criada.")

    def _registrar_lancamento(self) -> None:
        lancamento = self._app.registrar_lancamento.executar(
            descricao=self._texto("Descrição"),
            valor=self._valor("Valor"),
            data=self._texto("Data (dd/mm/aaaa)"),
            conta_id=self._inteiro("Id da conta"),
            categoria_id=self._inteiro("Id da categoria"),
            tipo={"d": "debito", "c": "credito"}.get(self._texto("Tipo (d/c)").lower(), ""),
        )
        self._saida(f"Lançamento {lancamento.id} registrado.")
        for alerta in self._app.alertas.alertas()[self._alertas_vistos:]:
            self._saida(f"ALERTA: {alerta}")
        self._alertas_vistos = len(self._app.alertas.alertas())

    def _listar_lancamentos(self) -> None:
        mes = self._inteiro_opcional("Mês")
        ano = self._inteiro("Ano") if mes is not None else None
        lancamentos = self._app.listar_lancamentos.executar(mes=mes, ano=ano)
        if not lancamentos:
            self._saida("Nenhum lançamento.")
        for l in lancamentos:
            self._saida(
                f"[{l.id}] {l.data:%d/%m/%Y} {l.descricao} — {l.categoria.caminho} — "
                f"{l.tipo.value} {_reais(l.valor)}"
            )

    def _definir_meta(self) -> None:
        meta = self._app.definir_meta.executar(
            self._inteiro("Id da categoria"),
            self._valor("Limite"),
            self._inteiro("Mês"),
            self._inteiro("Ano"),
        )
        self._saida(f"Meta {meta.id} definida.")

    def _importar_extrato(self) -> None:
        caminho = self._texto("Caminho do arquivo (.csv, .json ou .ofx)")
        opcoes = {str(i): origem for i, origem in enumerate(OrigemExtrato, start=1)}
        for numero, origem in opcoes.items():
            self._saida(f"  {numero}. {origem.value}")
        origem = opcoes.get(self._texto("Origem"))
        if origem is None:
            raise ValueError("Origem inválida")
        importados = self._app.importar_extrato.executar(caminho, origem, self._inteiro("Id da conta"))
        self._saida(f"{len(importados)} lançamentos importados.")

    def _fechar_periodo(self) -> None:
        fechamento = self._app.fechar_periodo.executar(self._inteiro("Mês"), self._inteiro("Ano"))
        self._saida(f"Período fechado com {fechamento.quantidade_lancamentos()} lançamentos.")

    def _reabrir_periodo(self) -> None:
        fechamento = self._app.reabrir_periodo.executar(self._inteiro("Mês"), self._inteiro("Ano"))
        self._saida(f"Período {fechamento.mes:02d}/{fechamento.ano} reaberto.")

    def _extrato(self) -> None:
        resumo = self._app.consultar_extrato.executar(self._inteiro("Mês"), self._inteiro("Ano")).resumo()
        self._saida(f"Período: {resumo['periodo']}")
        self._saida(f"Lançamentos: {resumo['total_lancamentos']}")
        self._saida(f"Débitos: {_reais(resumo['total_debitos'])}")
        self._saida(f"Créditos: {_reais(resumo['total_creditos'])}")
        self._saida(f"Saldo final: {_reais(resumo['saldo_final'])}")
        self._saida(f"Conciliação pendente: {'sim' if resumo['conciliacao_pendente'] else 'não'}")

    def _exportar(self) -> None:
        mes, ano = self._inteiro("Mês"), self._inteiro("Ano")
        formatos = {str(i): f for i, f in enumerate(FormatoRelatorio, start=1)}
        for numero, formato in formatos.items():
            self._saida(f"  {numero}. {formato.name}")
        formato = formatos.get(self._texto("Formato"))
        if formato is None:
            raise ValueError("Formato inválido")
        caminho = self._texto("Arquivo de saída")
        self._saida(f"Relatório gravado em {self._app.gerar_relatorio_mensal.executar(mes, ano, formato, caminho)}")

    def _simular(self) -> None:
        nome = self._texto("Nome do investimento")
        valor = self._valor("Valor aplicado")
        meses = self._inteiro("Prazo em meses")
        tipo = self._texto("Tipo (1 poupança, 2 CDB pré, 3 CDB pós)")
        estrategia: EstrategiaRendimento
        if tipo == "1":
            estrategia = RendimentoPoupanca(self._valor("Taxa mensal (%)"))
        elif tipo == "2":
            estrategia = RendimentoCDBPre(self._valor("Taxa anual (%)"))
        elif tipo == "3":
            percentual = self._valor("Percentual do índice (%)")
            indice = self._valor("Índice mensal esperado (%)")
            estrategia = RendimentoCDBPos(percentual, [indice] * max(meses, 0))
        else:
            raise ValueError("Tipo de investimento inválido")
        r = self._app.simular_investimento.executar(nome, valor, meses, estrategia)
        self._saida(f"{r.nome}: rendimento {_reais(r.rendimento)}; montante {_reais(r.montante)}")

    def _alertas_e_auditoria(self) -> None:
        self._saida("Alertas:")
        for alerta in self._app.alertas.alertas() or ["(nenhum)"]:
            self._saida(f"  {alerta}")
        self._saida("Auditoria:")
        for linha in self._app.auditoria.linhas() or ["(vazia)"]:
            self._saida(f"  {linha}")
