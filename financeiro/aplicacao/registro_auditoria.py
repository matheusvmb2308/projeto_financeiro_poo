from abc import ABC, abstractmethod


class RegistroAuditoria(ABC):
    """Porta: onde ficam as linhas da trilha de auditoria."""

    @abstractmethod
    def registrar(self, linha: str) -> None:
        ...

    @abstractmethod
    def linhas(self) -> list[str]:
        ...
