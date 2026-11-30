class Identificavel:
    """Dá identidade a uma entidade.

    O `id` começa como `None`: um objeto recém-criado ainda não foi guardado em lugar
    nenhum. Quem atribui o `id` é quem guarda o objeto (o repositório), uma única vez.
    """

    _rotulo = "Objeto"

    def __init__(self) -> None:
        self._id: int | None = None

    @property
    def id(self) -> int | None:
        return self._id

    def atribuir_id(self, id: int) -> None:
        if self._id is not None:
            raise ValueError(f"{self._rotulo} já possui identidade")
        self._id = id
