from abc import ABC, abstractmethod


class CentralDeAlertas(ABC):
    """Porta: por onde o sistema avisa a pessoa de que algo precisa da atenção dela."""

    @abstractmethod
    def emitir(self, mensagem: str) -> None:
        ...

    @abstractmethod
    def alertas(self) -> list[str]:
        ...
