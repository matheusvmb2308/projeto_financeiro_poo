import sqlite3

# Dinheiro é guardado em centavos inteiros (INTEGER), nunca em REAL: ponto flutuante
# não representa 0,1 + 0,2 com exatidão. Datas são texto ISO (aaaa-mm-dd), que ordena
# e compara certo com ORDER BY e com intervalos.
ESQUEMA = """
CREATE TABLE IF NOT EXISTS conta (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    saldo_inicial_centavos INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS categoria (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    agrupadora INTEGER NOT NULL DEFAULT 0,
    pai_id INTEGER REFERENCES categoria(id)
);
CREATE TABLE IF NOT EXISTS lancamento (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    descricao TEXT NOT NULL,
    valor_centavos INTEGER NOT NULL CHECK (valor_centavos > 0),
    data TEXT NOT NULL,
    tipo TEXT NOT NULL CHECK (tipo IN ('debito', 'credito')),
    conta_id INTEGER NOT NULL REFERENCES conta(id),
    categoria_id INTEGER NOT NULL REFERENCES categoria(id)
);
CREATE INDEX IF NOT EXISTS idx_lancamento_conta ON lancamento(conta_id);
CREATE INDEX IF NOT EXISTS idx_lancamento_data ON lancamento(data);
CREATE TABLE IF NOT EXISTS meta (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    categoria_id INTEGER NOT NULL REFERENCES categoria(id),
    limite_centavos INTEGER NOT NULL,
    mes INTEGER NOT NULL,
    ano INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS fechamento (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    mes INTEGER NOT NULL,
    ano INTEGER NOT NULL,
    status TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS fechamento_lancamento (
    fechamento_id INTEGER NOT NULL REFERENCES fechamento(id),
    lancamento_id INTEGER NOT NULL REFERENCES lancamento(id),
    PRIMARY KEY (fechamento_id, lancamento_id)
);
"""


def criar_esquema(conexao: sqlite3.Connection) -> None:
    conexao.execute("PRAGMA foreign_keys = ON")
    conexao.executescript(ESQUEMA)


def intervalo_do_mes(mes: int, ano: int) -> tuple[str, str]:
    """[início, fim) do mês, em texto ISO: `data >= início AND data < fim`."""
    inicio = f"{ano:04d}-{mes:02d}-01"
    fim = f"{ano + 1:04d}-01-01" if mes == 12 else f"{ano:04d}-{mes + 1:02d}-01"
    return inicio, fim
