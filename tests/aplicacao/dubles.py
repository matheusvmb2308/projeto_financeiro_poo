"""Dublês de teste: trocam colaboradores reais sem editar nenhum caso de uso."""

from financeiro.aplicacao.barramento_eventos import BarramentoEventos
from financeiro.aplicacao.importador import Importador
from financeiro.aplicacao.leitor import Leitor, Linha
from financeiro.dominio.categoria import Categoria
from financeiro.dominio.conta import Conta
from financeiro.dominio.lancamento import Lancamento


class BarramentoEspiao(BarramentoEventos):
    """Só guarda o que foi publicado. Não entrega a ninguém."""

    def __init__(self) -> None:
        self.publicados: list[object] = []

    def inscrever(self, tipo_evento, manipulador) -> None:
        pass

    def publicar(self, evento: object) -> None:
        self.publicados.append(evento)


class LeitorFalso(Leitor):
    def __init__(self, linhas: list[Linha]) -> None:
        self._linhas = linhas
        self.lido: str | None = None

    def ler(self, caminho: str) -> list[Linha]:
        self.lido = caminho
        return self._linhas


class FabricaLeitorFalsa:
    def __init__(self, leitor: Leitor) -> None:
        self._leitor = leitor

    def criar(self, caminho: str) -> Leitor:
        return self._leitor


class ImportadorFalso(Importador):
    """Cada linha é `{"d": descricao, "v": valor}`; qualquer valor 'ruim' é recusado."""

    def converter_linha(self, linha: Linha, conta: Conta, categoria: Categoria) -> Lancamento:
        return Lancamento(linha["d"], linha["v"], "05/11/2026", categoria, conta, "debito")


class FabricaImportadorFalsa:
    def criar(self, origem) -> Importador:
        return ImportadorFalso()
