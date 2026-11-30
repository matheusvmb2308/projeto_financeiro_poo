from financeiro.aplicacao.central_alertas import CentralDeAlertas


class CentralDeAlertasEmMemoria(CentralDeAlertas):

    def __init__(self) -> None:
        self._alertas: list[str] = []

    def emitir(self, mensagem: str) -> None:
        self._alertas.append(mensagem)

    def alertas(self) -> list[str]:
        return list(self._alertas)
