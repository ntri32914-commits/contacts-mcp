import sqlite3


def _casefold(s):
    return s.casefold() if s is not None else None


def get_conn(path=":memory:"):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    # SQLite's LIKE only ignores case for ASCII letters
    conn.create_function("casefold", 1, _casefold, deterministic=True)
    return conn

def init_db(conn):
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS groups (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE
        ) STRICT;
        
        Create TABLE IF NOT EXISTS contacts (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            phone TEXT NOT NULL UNIQUE CHECK (length(phone) = 10),
            group_id INTEGER NOT NULL REFERENCES groups(id) 
        ) STRICT;
""")

    columns = [row["name"] for row in conn.execute("PRAGMA table_info(contacts)")]
    if "source" not in columns:
        conn.execute("""
            ALTER TABLE contacts ADD COLUMN source TEXT NOT NULL DEFAULT 'api'
            CHECK (source IN ('web', 'api', 'agent'))
        """)
