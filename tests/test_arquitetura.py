"""Testes de arquitetura: a regra de dependência verificada pelo código, não por convenção."""

import ast
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent / "financeiro"
CAMADAS = {"dominio", "aplicacao", "infraestrutura", "entrada"}


def _importados(camada: str) -> set[str]:
    """Todos os módulos importados (nome completo) pelos arquivos de `camada`."""
    importados: set[str] = set()
    for arquivo in (RAIZ / camada).rglob("*.py"):
        for no in ast.walk(ast.parse(arquivo.read_text(encoding="utf-8"))):
            if isinstance(no, ast.ImportFrom) and no.module:
                importados.add(no.module)
            elif isinstance(no, ast.Import):
                importados.update(alias.name for alias in no.names)
    return importados


def _camadas_importadas(camada: str) -> set[str]:
    camadas = set()
    for modulo in _importados(camada):
        partes = modulo.split(".")
        if partes[0] == "financeiro" and len(partes) > 1:
            camadas.add(partes[1])
    return camadas


def _bibliotecas(camada: str) -> set[str]:
    return {modulo.split(".")[0] for modulo in _importados(camada)}


def test_dominio_nao_conhece_nenhuma_outra_camada() -> None:
    assert not _camadas_importadas("dominio") - {"dominio"}


def test_aplicacao_so_conhece_o_dominio() -> None:
    assert _camadas_importadas("aplicacao") - {"aplicacao"} <= {"dominio"}


def test_infraestrutura_so_depende_de_dominio_e_aplicacao() -> None:
    assert _camadas_importadas("infraestrutura") - {"infraestrutura"} <= {"dominio", "aplicacao"}


def test_entrada_nao_conhece_a_infraestrutura() -> None:
    # A entrada usa a raiz de composição, que é quem conhece as implementações.
    assert "infraestrutura" not in _camadas_importadas("entrada")


def test_nenhuma_camada_interna_importa_a_entrada_nem_a_composicao() -> None:
    for camada in ("dominio", "aplicacao", "infraestrutura"):
        assert not {"entrada", "composicao"} & _camadas_importadas(camada), camada


def test_dominio_e_aplicacao_nao_importam_detalhes_de_armazenamento_ou_formato() -> None:
    detalhes = {"sqlite3", "csv", "json", "xml", "pathlib", "os", "tempfile"}
    assert not detalhes & _bibliotecas("dominio")
    assert not detalhes & _bibliotecas("aplicacao")


def test_nao_ha_modulos_soltos_alem_da_raiz_de_composicao() -> None:
    soltos = {p.name for p in RAIZ.glob("*.py")} - {"__init__.py", "composicao.py"}
    assert not soltos, soltos


def test_so_existem_as_pastas_das_camadas() -> None:
    pastas = {p.name for p in RAIZ.iterdir() if p.is_dir() and p.name != "__pycache__"}
    assert pastas == CAMADAS
