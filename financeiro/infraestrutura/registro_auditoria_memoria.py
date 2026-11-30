from financeiro.aplicacao.registro_auditoria import RegistroAuditoria


class RegistroAuditoriaMemoria(RegistroAuditoria):

    def __init__(self) -> None:
        self._linhas: list[str] = []

    def registrar(self, linha: str) -> None:
        self._linhas.append(linha)

    def linhas(self) -> list[str]:
        return list(self._linhas)
