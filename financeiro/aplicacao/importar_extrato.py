from financeiro.aplicacao.barramento_eventos import BarramentoEventos
from financeiro.aplicacao.importador import FabricaImportador, OrigemExtrato
from financeiro.aplicacao.leitor import FabricaLeitor
from financeiro.dominio.categoria import Categoria
from financeiro.dominio.eventos import ExtratoImportado, LancamentoRegistrado
from financeiro.dominio.lancamento import Lancamento
from financeiro.dominio.repositorio_categoria import RepositorioCategoria
from financeiro.dominio.repositorio_conta import RepositorioConta
from financeiro.dominio.repositorio_lancamento import RepositorioLancamento

CATEGORIA_PADRAO = "Importados"


class ImportarExtrato:
    """Caso de uso: ler o arquivo de extrato de um banco e guardar os lançamentos.

    Coordena "ler o arquivo → converter as linhas → guardar → anunciar". É tudo ou
    nada: se uma linha for inválida, nenhum lançamento do arquivo é guardado.
    """

    def __init__(
        self,
        repositorio_lancamento: RepositorioLancamento,
        repositorio_conta: RepositorioConta,
        repositorio_categoria: RepositorioCategoria,
        fabrica_leitor: FabricaLeitor,
        fabrica_importador: FabricaImportador,
        barramento: BarramentoEventos,
    ) -> None:
        self._repositorio_lancamento = repositorio_lancamento
        self._repositorio_conta = repositorio_conta
        self._repositorio_categoria = repositorio_categoria
        self._fabrica_leitor = fabrica_leitor
        self._fabrica_importador = fabrica_importador
        self._barramento = barramento

    def executar(
        self, caminho: str, origem: OrigemExtrato, conta_id: int, categoria_id: int | None = None
    ) -> list[Lancamento]:
        conta = self._repositorio_conta.obter(conta_id)
        categoria = self._escolher_categoria(categoria_id)
        leitor = self._fabrica_leitor.criar(caminho)
        importador = self._fabrica_importador.criar(origem)

        linhas = leitor.ler(caminho)
        lancamentos = importador.importar(linhas, conta, categoria)
        self._repositorio_lancamento.adicionar_varios(lancamentos)

        for lancamento in lancamentos:
            self._barramento.publicar(LancamentoRegistrado.de(lancamento))
        self._barramento.publicar(ExtratoImportado(conta.id, origem.value, len(lancamentos)))
        return lancamentos

    def _escolher_categoria(self, categoria_id: int | None) -> Categoria:
        if categoria_id is not None:
            return self._repositorio_categoria.obter(categoria_id)
        categoria = self._repositorio_categoria.buscar_por_nome(CATEGORIA_PADRAO)
        if categoria is None:
            categoria = Categoria(CATEGORIA_PADRAO)
            self._repositorio_categoria.adicionar(categoria)
        return categoria
