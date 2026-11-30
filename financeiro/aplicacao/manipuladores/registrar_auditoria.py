from dataclasses import fields
from enum import Enum

from financeiro.aplicacao.registro_auditoria import RegistroAuditoria


class RegistrarAuditoria:
    """Reage a **qualquer** evento deixando uma linha na trilha de auditoria. Um
    manipulador só serve a todos os fatos: é isso que o barramento permite."""

    def __init__(self, registro: RegistroAuditoria) -> None:
        self._registro = registro

    def __call__(self, evento: object) -> None:
        campos = ", ".join(
            f"{campo.name}={self._texto(getattr(evento, campo.name))}" for campo in fields(evento)
        )
        self._registro.registrar(f"{type(evento).__name__}: {campos}")

    @staticmethod
    def _texto(valor: object) -> str:
        return valor.value if isinstance(valor, Enum) else str(valor)
