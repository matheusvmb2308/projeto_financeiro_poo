from financeiro.aplicacao.central_alertas import CentralDeAlertas
from financeiro.dominio.eventos import MetaEstourada
from financeiro.dominio.repositorio_categoria import RepositorioCategoria


class AlertarMetaEstourada:
    """Reage a MetaEstourada avisando a pessoa."""

    def __init__(
        self, repositorio_categoria: RepositorioCategoria, central_alertas: CentralDeAlertas
    ) -> None:
        self._repositorio_categoria = repositorio_categoria
        self._central_alertas = central_alertas

    def __call__(self, evento: MetaEstourada) -> None:
        categoria = self._repositorio_categoria.obter(evento.categoria_id)
        self._central_alertas.emitir(
            f"Meta estourada em {categoria.caminho} ({evento.mes:02d}/{evento.ano}): "
            f"gasto de R$ {evento.gasto:.2f} para um limite de R$ {evento.limite:.2f}"
        )
