"""Raiz de composição: o único lugar que conhece as três camadas e escolhe as peças."""

import logging
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass

from financeiro.aplicacao.barramento_eventos import BarramentoEventos, Manipulador
from financeiro.aplicacao.cadastrar_categoria import CadastrarCategoria
from financeiro.aplicacao.cadastrar_conta import CadastrarConta
from financeiro.aplicacao.central_alertas import CentralDeAlertas
from financeiro.aplicacao.consultar_extrato import ConsultarExtrato
from financeiro.aplicacao.consultar_saldo import ConsultarSaldo
from financeiro.aplicacao.definir_meta import DefinirMeta
from financeiro.aplicacao.fechar_periodo import FecharPeriodo
from financeiro.aplicacao.gerar_relatorio_mensal import GerarRelatorioMensal
from financeiro.aplicacao.importar_extrato import ImportarExtrato
from financeiro.aplicacao.listar_categorias import ListarCategorias
from financeiro.aplicacao.listar_contas import ListarContas
from financeiro.aplicacao.listar_lancamentos import ListarLancamentos
from financeiro.aplicacao.manipuladores.alertar_meta_estourada import AlertarMetaEstourada
from financeiro.aplicacao.manipuladores.registrar_auditoria import RegistrarAuditoria
from financeiro.aplicacao.manipuladores.verificar_metas import VerificarMetas
from financeiro.aplicacao.reabrir_periodo import ReabrirPeriodo
from financeiro.aplicacao.registrar_lancamento import RegistrarLancamento
from financeiro.aplicacao.registro_auditoria import RegistroAuditoria
from financeiro.aplicacao.simular_investimento import SimularInvestimento
from financeiro.dominio.eventos import (
    ExtratoImportado,
    LancamentoRegistrado,
    MetaEstourada,
    PeriodoFechado,
)
from financeiro.infraestrutura.barramento_em_memoria import BarramentoEmMemoria
from financeiro.infraestrutura.central_alertas_memoria import CentralDeAlertasEmMemoria
from financeiro.infraestrutura.criador_exportador import CriadorExportador
from financeiro.infraestrutura.criador_importador import CriadorImportador
from financeiro.infraestrutura.criador_leitor import CriadorLeitor
from financeiro.infraestrutura.esquema_sqlite import criar_esquema
from financeiro.infraestrutura.registro_auditoria_memoria import RegistroAuditoriaMemoria
from financeiro.infraestrutura.repositorio_categoria_memoria import RepositorioCategoriaMemoria
from financeiro.infraestrutura.repositorio_categoria_sqlite import RepositorioCategoriaSQLite
from financeiro.infraestrutura.repositorio_conta_memoria import RepositorioContaMemoria
from financeiro.infraestrutura.repositorio_conta_sqlite import RepositorioContaSQLite
from financeiro.infraestrutura.repositorio_fechamento_memoria import RepositorioFechamentoMemoria
from financeiro.infraestrutura.repositorio_fechamento_sqlite import RepositorioFechamentoSQLite
from financeiro.infraestrutura.repositorio_lancamento_memoria import RepositorioLancamentoMemoria
from financeiro.infraestrutura.repositorio_lancamento_sqlite import RepositorioLancamentoSQLite
from financeiro.infraestrutura.repositorio_meta_memoria import RepositorioMetaMemoria
from financeiro.infraestrutura.repositorio_meta_sqlite import RepositorioMetaSQLite

registro_log = logging.getLogger("financeiro")


@dataclass
class Aplicacao:
    """O sistema montado: a bandeja com o que a entrada (menu, cenário) precisa."""

    cadastrar_conta: CadastrarConta
    cadastrar_categoria: CadastrarCategoria
    registrar_lancamento: RegistrarLancamento
    importar_extrato: ImportarExtrato
    definir_meta: DefinirMeta
    fechar_periodo: FecharPeriodo
    reabrir_periodo: ReabrirPeriodo
    consultar_extrato: ConsultarExtrato
    consultar_saldo: ConsultarSaldo
    gerar_relatorio_mensal: GerarRelatorioMensal
    listar_lancamentos: ListarLancamentos
    listar_contas: ListarContas
    listar_categorias: ListarCategorias
    simular_investimento: SimularInvestimento
    barramento: BarramentoEventos
    auditoria: RegistroAuditoria
    alertas: CentralDeAlertas


def _nome_de(manipulador: Manipulador) -> str:
    return getattr(manipulador, "__name__", type(manipulador).__name__)


def montar_aplicacao(
    armazenamento: str = "sqlite",
    caminho_banco: str = ":memory:",
    registrar: Callable[[str], None] | None = None,
) -> Aplicacao:
    """Escolher onde os dados ficam e como falhas de reação são tratadas é decisão de
    montagem, não de domínio.

    `registrar` recebe o texto de uma reação que falhou (padrão: *warning* no log).
    """
    registrar = registrar or registro_log.warning

    if armazenamento == "memoria":
        contas = RepositorioContaMemoria()
        categorias = RepositorioCategoriaMemoria()
        lancamentos = RepositorioLancamentoMemoria()
        metas = RepositorioMetaMemoria()
        fechamentos = RepositorioFechamentoMemoria()
    elif armazenamento == "sqlite":
        conexao = sqlite3.connect(caminho_banco)
        criar_esquema(conexao)
        contas = RepositorioContaSQLite(conexao)
        categorias = RepositorioCategoriaSQLite(conexao)
        lancamentos = RepositorioLancamentoSQLite(conexao, contas, categorias)
        metas = RepositorioMetaSQLite(conexao, categorias)
        fechamentos = RepositorioFechamentoSQLite(conexao, lancamentos)
    else:
        raise ValueError(f"Armazenamento desconhecido: {armazenamento}")

    auditoria = RegistroAuditoriaMemoria()
    alertas = CentralDeAlertasEmMemoria()

    # Postura diante de reação que falha: ISOLAR e REGISTRAR. Um fato já é verdade
    # (o lançamento foi guardado); a reação que falhou fica anotada e as outras seguem.
    def registrar_falha(evento: object, manipulador: Manipulador, erro: Exception) -> None:
        mensagem = (
            f"Falha em {_nome_de(manipulador)} ao tratar {type(evento).__name__}: "
            f"{type(erro).__name__}: {erro}"
        )
        registrar(mensagem)
        auditoria.registrar(f"FALHA: {mensagem}")

    barramento = BarramentoEmMemoria(ao_falhar=registrar_falha)
    registrar_auditoria = RegistrarAuditoria(auditoria)
    # A auditoria se inscreve primeiro: a trilha segue a ordem em que os fatos ocorrem.
    barramento.inscrever(LancamentoRegistrado, registrar_auditoria)
    barramento.inscrever(LancamentoRegistrado, VerificarMetas(metas, lancamentos, barramento))
    barramento.inscrever(MetaEstourada, registrar_auditoria)
    barramento.inscrever(MetaEstourada, AlertarMetaEstourada(categorias, alertas))
    barramento.inscrever(PeriodoFechado, registrar_auditoria)
    barramento.inscrever(ExtratoImportado, registrar_auditoria)

    consultar_extrato = ConsultarExtrato(fechamentos, lancamentos)
    return Aplicacao(
        cadastrar_conta=CadastrarConta(contas),
        cadastrar_categoria=CadastrarCategoria(categorias),
        registrar_lancamento=RegistrarLancamento(lancamentos, contas, categorias, barramento),
        importar_extrato=ImportarExtrato(
            lancamentos, contas, categorias, CriadorLeitor(), CriadorImportador(), barramento
        ),
        definir_meta=DefinirMeta(metas, categorias),
        fechar_periodo=FecharPeriodo(fechamentos, lancamentos, barramento),
        reabrir_periodo=ReabrirPeriodo(fechamentos),
        consultar_extrato=consultar_extrato,
        consultar_saldo=ConsultarSaldo(contas, lancamentos),
        gerar_relatorio_mensal=GerarRelatorioMensal(consultar_extrato, CriadorExportador()),
        listar_lancamentos=ListarLancamentos(lancamentos),
        listar_contas=ListarContas(contas),
        listar_categorias=ListarCategorias(categorias),
        simular_investimento=SimularInvestimento(),
        barramento=barramento,
        auditoria=auditoria,
        alertas=alertas,
    )
