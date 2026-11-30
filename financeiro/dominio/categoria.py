"""Categorias de lançamento, como um **Composite** (padrão escolhido para o bônus).

`Categoria` é a folha; `CategoriaComposta` é o nó que agrupa outras categorias. As duas
respondem à mesma interface (`total`, `todas`, `abrange`), então quem pergunta "quanto
foi gasto em Alimentação?" não precisa saber se Alimentação é uma folha ou uma árvore.
"""

from __future__ import annotations

from collections.abc import Iterable
from decimal import Decimal
from typing import TYPE_CHECKING

from financeiro.dominio.dinheiro import ZERO
from financeiro.dominio.identidade import Identificavel
from financeiro.dominio.tipo_lancamento import TipoLancamento

if TYPE_CHECKING:
    from financeiro.dominio.lancamento import Lancamento


class Categoria(Identificavel):
    """Folha: categoria que recebe lançamentos diretamente (ex.: Mercado)."""

    _rotulo = "Categoria"
    agrupadora = False

    def __init__(self, nome: str) -> None:
        super().__init__()
        self._nome = self._validar_nome(nome)
        self._pai: CategoriaComposta | None = None

    @staticmethod
    def _validar_nome(nome: str) -> str:
        if not isinstance(nome, str) or not nome.strip():
            raise ValueError("Nome da categoria não pode ser vazio")
        return nome.strip()

    @property
    def nome(self) -> str:
        return self._nome

    def alterar_nome(self, novo_nome: str) -> None:
        self._nome = self._validar_nome(novo_nome)

    @property
    def pai(self) -> CategoriaComposta | None:
        return self._pai

    @property
    def filhas(self) -> tuple[Categoria, ...]:
        return ()

    @property
    def caminho(self) -> str:
        """Ex.: 'Alimentação / Restaurantes'."""
        if self._pai is None:
            return self._nome
        return f"{self._pai.caminho} / {self._nome}"

    def e_a_mesma(self, outra: object) -> bool:
        """Identidade de categoria: o mesmo objeto, ou o mesmo `id` guardado."""
        if self is outra:
            return True
        return isinstance(outra, Categoria) and self.id is not None and self.id == outra.id

    def todas(self) -> list[Categoria]:
        """Esta categoria e todas as que estão abaixo dela (na folha, só ela mesma)."""
        return [self]

    def abrange(self, categoria: Categoria) -> bool:
        return any(c.e_a_mesma(categoria) for c in self.todas())

    def total(
        self,
        lancamentos: Iterable[Lancamento],
        tipo: TipoLancamento = TipoLancamento.DEBITO,
    ) -> Decimal:
        """Soma dos lançamentos do `tipo` que pertencem a esta categoria."""
        return sum(
            (l.valor for l in lancamentos if l.tipo is tipo and self.e_a_mesma(l.categoria)),
            ZERO,
        )

    def _definir_pai(self, pai: CategoriaComposta) -> None:
        self._pai = pai

    def __repr__(self) -> str:
        return f"Categoria: {self.caminho}"


class CategoriaComposta(Categoria):
    """Nó: categoria que agrupa outras (ex.: Alimentação, com Restaurantes e Mercado).
    O total de um nó é o que foi lançado nele mais o total de cada filha."""

    agrupadora = True

    def __init__(self, nome: str) -> None:
        super().__init__(nome)
        self._filhas: list[Categoria] = []

    @property
    def filhas(self) -> tuple[Categoria, ...]:
        return tuple(self._filhas)

    def adicionar_filha(self, filha: Categoria) -> None:
        if not isinstance(filha, Categoria):
            raise TypeError("Subcategoria inválida")
        if filha.pai is not None:
            raise ValueError(f"'{filha.nome}' já pertence a outra categoria")
        if filha.abrange(self):
            raise ValueError("Uma categoria não pode conter a si mesma nem uma de suas ancestrais")
        if any(f.nome.casefold() == filha.nome.casefold() for f in self._filhas):
            raise ValueError(f"'{self.nome}' já tem uma subcategoria chamada '{filha.nome}'")
        self._filhas.append(filha)
        filha._definir_pai(self)

    def todas(self) -> list[Categoria]:
        return [self] + [c for filha in self._filhas for c in filha.todas()]

    def total(
        self,
        lancamentos: Iterable[Lancamento],
        tipo: TipoLancamento = TipoLancamento.DEBITO,
    ) -> Decimal:
        lancamentos = list(lancamentos)  # percorrida uma vez por filha
        total_proprio = super().total(lancamentos, tipo)
        return total_proprio + sum((f.total(lancamentos, tipo) for f in self._filhas), ZERO)
