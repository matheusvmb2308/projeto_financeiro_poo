"""Ponto de partida do programa: `python main.py` roda tudo.

    python main.py                          todos os cenários, com dados fixos
    python main.py --cenario mes            só o cenário do mês
    python main.py menu                     menu de terminal
    python main.py menu --banco fin.db      menu com os dados guardados em arquivo
    python main.py --armazenamento memoria  repositórios em memória em vez de SQLite
"""

import argparse
from collections.abc import Callable

from financeiro.composicao import montar_aplicacao
from financeiro.entrada.cenario import CENARIOS
from financeiro.entrada.menu import Menu, preparar_cadastros


def main(
    argv: list[str] | None = None,
    entrada: Callable[[str], str] = input,
    saida: Callable[[str], None] = print,
) -> None:
    parser = argparse.ArgumentParser(description="Controle financeiro: cenários fixos ou menu.")
    parser.add_argument(
        "modo", nargs="?", choices=["cenario", "menu"], default="cenario",
        help="o que executar (padrão: cenario)",
    )
    parser.add_argument("--armazenamento", choices=["memoria", "sqlite"], default="sqlite")
    parser.add_argument("--banco", default=":memory:", help="arquivo SQLite (padrão: memória)")
    parser.add_argument("--cenario", choices=[*CENARIOS, "todos"], default="todos")
    args = parser.parse_args(argv)

    if args.modo == "menu":
        app = montar_aplicacao(args.armazenamento, args.banco)
        preparar_cadastros(app)
        Menu(app, entrada, saida).executar()
        return

    nomes = list(CENARIOS) if args.cenario == "todos" else [args.cenario]
    for nome in nomes:
        # Cada cenário recebe um sistema novo, montado do zero.
        app = montar_aplicacao(args.armazenamento, args.banco)
        CENARIOS[nome](app, saida)
        saida("")


if __name__ == "__main__":
    main()
