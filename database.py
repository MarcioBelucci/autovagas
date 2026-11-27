from contextlib import closing, contextmanager
import json
import sqlite3

DB_NAME = "vagas.db"


@contextmanager
def _conexao():
    with closing(sqlite3.connect(DB_NAME)) as conn, conn:
        yield conn


def inicializar_banco():
    with _conexao() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS vagas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                titulo TEXT NOT NULL, empresa TEXT, local TEXT,
                link TEXT UNIQUE NOT NULL, plataforma TEXT, descricao TEXT,
                score INTEGER, data_coleta TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status TEXT DEFAULT 'pendente', erro_envio TEXT
            );
        """)
        conn.execute("CREATE TABLE IF NOT EXISTS preferencias (id INTEGER PRIMARY KEY, regras TEXT NOT NULL)")
        conn.execute("CREATE TABLE IF NOT EXISTS amostra (id INTEGER PRIMARY KEY, vagas TEXT NOT NULL)")
        colunas = {linha[1] for linha in conn.execute("PRAGMA table_info(vagas)")}
        conn.execute("""CREATE TABLE IF NOT EXISTS execucoes (
            id INTEGER PRIMARY KEY, inicio TEXT DEFAULT CURRENT_TIMESTAMP, fim TEXT,
            vagas_unicas INTEGER, enviadas INTEGER, falhas_envio INTEGER, erro_coleta TEXT
        )""")
        if "termos" not in colunas:
            conn.execute("ALTER TABLE vagas ADD COLUMN termos TEXT")
        if "erro_envio" not in colunas:
            conn.execute("ALTER TABLE vagas ADD COLUMN erro_envio TEXT")


def salvar_vaga(vaga):
    """Registra uma vaga pendente. Retorna False se o link já era conhecido."""
    with _conexao() as conn:
        cursor = conn.execute("""
            INSERT INTO vagas
                (titulo, empresa, local, link, plataforma, descricao, score, status, termos)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'pendente', ?)
            ON CONFLICT(link) DO NOTHING
        """, (
            vaga.get("titulo"), vaga.get("empresa"), vaga.get("local"), vaga.get("link"),
            vaga.get("plataforma"), vaga.get("descricao"), vaga.get("score", 0),
            json.dumps(vaga.get("technologies_matched", [])),
        ))
        return cursor.rowcount == 1


def vagas_pendentes():
    with _conexao() as conn:
        conn.row_factory = sqlite3.Row
        return [dict(row) for row in conn.execute(
            "SELECT * FROM vagas WHERE status IN ('pendente', 'falha') ORDER BY score DESC, id"
        )]


def iniciar_execucao():
    with _conexao() as conn:
        return conn.execute("INSERT INTO execucoes DEFAULT VALUES").lastrowid


def finalizar_execucao(execucao, vagas, enviadas, falhas, erro):
    with _conexao() as conn:
        conn.execute("""UPDATE execucoes SET fim=CURRENT_TIMESTAMP, vagas_unicas=?,
                     enviadas=?, falhas_envio=?, erro_coleta=? WHERE id=?""",
                     (vagas, enviadas, falhas, erro, execucao))


def status_vaga(link):
    with _conexao() as conn:
        linha = conn.execute("SELECT status FROM vagas WHERE link = ?", (link,)).fetchone()
    return linha[0] if linha else None


def atualizar_status(link, status, erro=None):
    with _conexao() as conn:
        conn.execute(
            "UPDATE vagas SET status = ?, erro_envio = ? WHERE link = ?",
            (status, erro, link),
        )

def ler_preferencias():
    from filter import PADRAO
    with _conexao() as conn:
        linha = conn.execute("SELECT regras FROM preferencias WHERE id=1").fetchone()
    return json.loads(linha[0]) if linha else PADRAO.copy()


def salvar_preferencias(regras):
    from filter import validar
    validar(regras)
    with _conexao() as conn:
        conn.execute("INSERT OR REPLACE INTO preferencias VALUES (1, ?)", (json.dumps(regras),))


def guardar_amostra(vagas):
    with _conexao() as conn:
        conn.execute("INSERT OR REPLACE INTO amostra VALUES (1, ?)", (json.dumps(vagas),))


def ultima_amostra():
    with _conexao() as conn:
        linha = conn.execute("SELECT vagas FROM amostra WHERE id=1").fetchone()
    return json.loads(linha[0]) if linha else []
