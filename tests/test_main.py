import pytest

from main import main


def _roda(argv, respostas=()) -> list[str]:
    fila = iter(respostas)
    saidas: list[str] = []
    main(argv, entrada=lambda pergunta: next(fila), saida=saidas.append)
    return saidas


def test_sem_argumentos_roda_todos_os_cenarios() -> None:
    texto = "\n".join(_roda([]))
    for titulo in ("um mês de lançamentos", "importação de extrato", "investimentos", "uma reação falha"):
        assert titulo in texto


def test_um_cenario_so() -> None:
    texto = "\n".join(_roda(["--cenario", "investimentos", "--armazenamento", "memoria"]))
    assert "investimentos" in texto and "um mês" not in texto


def test_argumento_invalido_encerra() -> None:
    with pytest.raises(SystemExit):
        _roda(["--cenario", "inexistente"])


def test_rodar_duas_vezes_sobre_o_mesmo_arquivo_mantem_os_dados(tmp_path) -> None:
    """A demonstração pedida na entrega: o programa roda duas vezes e os dados continuam lá."""
    banco = str(tmp_path / "financeiro.db")
    primeira = _roda(
        ["menu", "--banco", banco],
        ["5", "Aluguel", "1200", "05/11/2026", "1", "4", "d", "0"],
    )
    assert "Lançamento 1 registrado." in "\n".join(primeira)

    segunda = "\n".join(_roda(["menu", "--banco", banco], ["6", "", "1", "0"]))
    assert "Aluguel" in segunda
    assert "[1] Conta Corrente: R$ -1200.00" in "\n".join(_roda(["menu", "--banco", banco], ["1", "0"]))


def test_a_segunda_execucao_nao_duplica_os_cadastros_iniciais(tmp_path) -> None:
    banco = str(tmp_path / "financeiro.db")
    for _ in range(2):
        _roda(["menu", "--banco", banco], ["0"])
    texto = "\n".join(_roda(["menu", "--banco", banco], ["1", "0"]))
    assert texto.count("Conta Corrente") == 1
