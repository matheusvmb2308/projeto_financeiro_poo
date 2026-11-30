from collections.abc import Callable

from financeiro.aplicacao.barramento_eventos import BarramentoEventos, Manipulador

AoFalhar = Callable[[object, Manipulador, Exception], None]


class BarramentoEmMemoria(BarramentoEventos):
    """Entrega cada evento, na hora e no mesmo processo, a quem se inscreveu no seu tipo.

    Sem `ao_falhar`, o erro de um manipulador sobe para quem publicou e os manipuladores
    seguintes não rodam (**propagar**). Com `ao_falhar`, o erro é entregue a essa função
    e os seguintes continuam (**isolar**): uma reação que falha não derruba as outras.
    """

    def __init__(self, ao_falhar: AoFalhar | None = None) -> None:
        self._manipuladores: dict[type, list[Manipulador]] = {}
        self._ao_falhar = ao_falhar

    def inscrever(self, tipo_evento: type, manipulador: Manipulador) -> None:
        self._manipuladores.setdefault(tipo_evento, []).append(manipulador)

    def publicar(self, evento: object) -> None:
        # Tipo exato: quem se inscreveu em um evento não recebe os outros.
        for manipulador in list(self._manipuladores.get(type(evento), [])):
            try:
                manipulador(evento)
            except Exception as erro:
                if self._ao_falhar is None:
                    raise
                self._ao_falhar(evento, manipulador, erro)
