"""Database adapter: transparent SQLite ↔ Postgres translation layer.

Usage:
    from db_adapter import connect
    db = connect("path/to/file.db")        # SQLite
    db = connect("postgresql://...")        # Postgres
    db = connect()                          # reads DATABASE_URL env var
"""

import os
import re
import sqlite3

# ---------------------------------------------------------------------------
# Upsert map: tables that use INSERT OR REPLACE
# Maps table_name -> (pk_columns, non_pk_columns)
# ---------------------------------------------------------------------------
_UPSERT_MAP = {
    "milestones": {
        "pk": ["creator", "scope", "name"],
        "cols": ["status", "evidence"],
    },
    "runs": {
        "pk": ["slot"],
        "cols": ["status", "detail"],
    },
    "tracker_records": {
        "pk": ["kind", "id"],
        "cols": ["creator", "data", "as_of", "source"],
    },
}

# Regex patterns compiled once
_RE_INSERT_OR_REPLACE = re.compile(
    r"INSERT\s+OR\s+REPLACE\s+INTO\s+(\w+)", re.IGNORECASE
)
_RE_INSERT_OR_IGNORE = re.compile(
    r"INSERT\s+OR\s+IGNORE\s+INTO", re.IGNORECASE
)
_RE_PRAGMA_TABLE_INFO = re.compile(
    r"PRAGMA\s+table_info\((\w+)\)", re.IGNORECASE
)
_RE_INTEGER_PK = re.compile(
    r"(\w+)\s+INTEGER\s+PRIMARY\s+KEY\b(?!\s*,)", re.IGNORECASE
)


# ---------------------------------------------------------------------------
# Public factory
# ---------------------------------------------------------------------------
def connect(path_or_url=None):
    """Return a database connection (SQLite or Postgres) based on the input.

    Priority: explicit argument > DATABASE_URL env var > in-memory SQLite.
    """
    target = str(path_or_url) if path_or_url else os.environ.get("DATABASE_URL", ":memory:")
    if target.startswith("postgres"):
        return PostgresConnection(target)
    return SQLiteConnection(target)


# ---------------------------------------------------------------------------
# Row wrapper for Postgres: supports both row['col'] and row[0]
# ---------------------------------------------------------------------------
class _DictRow(dict):
    """Dict subclass that also supports integer-index access."""

    def __getitem__(self, key):
        if isinstance(key, int):
            return list(self.values())[key]
        return super().__getitem__(key)


# ---------------------------------------------------------------------------
# Cursor wrapper: uniform interface for both backends
# ---------------------------------------------------------------------------
class _CursorWrapper:
    def __init__(self, cursor, backend):
        self._cursor = cursor
        self._backend = backend

    @property
    def lastrowid(self):
        return getattr(self._cursor, "lastrowid", None)

    @property
    def rowcount(self):
        return self._cursor.rowcount

    def fetchone(self):
        row = self._cursor.fetchone()
        if row is None:
            return None
        return _DictRow(row) if self._backend == "postgres" else row

    def fetchall(self):
        return [self._adapt(r) for r in self._cursor.fetchall()]

    def __iter__(self):
        return (self._adapt(r) for r in self._cursor)

    def __bool__(self):
        return True

    def _adapt(self, row):
        return _DictRow(row) if self._backend == "postgres" else row


# ---------------------------------------------------------------------------
# SQLite backend: thin pass-through (preserves existing behavior exactly)
# ---------------------------------------------------------------------------
class SQLiteConnection:
    backend = "sqlite"

    def __init__(self, path):
        self._conn = sqlite3.connect(path, timeout=20, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row

    def execute(self, sql, params=()):
        return _CursorWrapper(self._conn.execute(sql, params), "sqlite")

    def executemany(self, sql, params_list):
        return self._conn.executemany(sql, params_list)

    def executescript(self, sql):
        return self._conn.executescript(sql)

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        self._conn.close()

    def list_tables(self):
        rows = self._conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
        return [r[0] for r in rows]


# ---------------------------------------------------------------------------
# Postgres backend: translates SQLite SQL on the fly
# ---------------------------------------------------------------------------
class PostgresConnection:
    backend = "postgres"

    def __init__(self, url):
        import psycopg2
        import psycopg2.extras

        self._conn = psycopg2.connect(url)
        self._conn.autocommit = False
        self._dict_cursor_factory = psycopg2.extras.RealDictCursor

    def execute(self, sql, params=()):
        sql = self._translate(sql)
        cur = self._conn.cursor(cursor_factory=self._dict_cursor_factory)
        cur.execute(sql, params)
        return _CursorWrapper(cur, "postgres")

    def executemany(self, sql, params_list):
        sql = self._translate(sql)
        cur = self._conn.cursor(cursor_factory=self._dict_cursor_factory)
        cur.executemany(sql, list(params_list))
        return cur

    def executescript(self, sql):
        """Split multi-statement SQL and execute individually."""
        cur = self._conn.cursor(cursor_factory=self._dict_cursor_factory)
        statements = [s.strip() for s in sql.split(";") if s.strip()]
        for stmt in statements:
            cur.execute(self._translate_ddl(stmt))

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        self._conn.close()

    def list_tables(self):
        cur = self._conn.cursor(cursor_factory=self._dict_cursor_factory)
        cur.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema='public' AND table_type='BASE TABLE'"
        )
        return [r["table_name"] for r in cur.fetchall()]

    # -- SQL translation helpers ------------------------------------------

    def _translate(self, sql):
        """Translate SQLite SQL to Postgres-compatible SQL."""
        stripped = sql.strip().upper()

        # PRAGMA -> no-ops or info_schema
        if stripped.startswith("PRAGMA FOREIGN_KEYS"):
            return "SELECT 1"
        if stripped.startswith("PRAGMA JOURNAL_MODE"):
            return "SELECT 1"
        m = _RE_PRAGMA_TABLE_INFO.search(sql)
        if m:
            table = m.group(1)
            return (
                "SELECT column_name AS name, data_type AS type "
                "FROM information_schema.columns "
                f"WHERE table_name = '{table}'"
            )

        # BEGIN IMMEDIATE -> no-op on Postgres (autocommit=False already wraps in txn)
        if stripped == "BEGIN IMMEDIATE" or stripped == "BEGIN":
            return "SELECT 1"

        # INSERT OR REPLACE -> ON CONFLICT ... DO UPDATE
        sql = self._translate_upsert(sql)

        # INSERT OR IGNORE -> ON CONFLICT DO NOTHING
        if _RE_INSERT_OR_IGNORE.search(sql):
            sql = _RE_INSERT_OR_IGNORE.sub("INSERT INTO", sql)
            # Append ON CONFLICT DO NOTHING before any trailing clause
            if "ON CONFLICT" not in sql:
                sql = sql.rstrip().rstrip(";") + " ON CONFLICT DO NOTHING"

        # ? -> %s parameter placeholders
        sql = sql.replace("?", "%s")

        return sql

    def _translate_ddl(self, sql):
        """Translate DDL statements (CREATE TABLE, ALTER TABLE)."""
        sql = self._translate(sql)
        # INTEGER PRIMARY KEY (auto-increment) -> SERIAL PRIMARY KEY
        sql = _RE_INTEGER_PK.sub(r"\1 SERIAL PRIMARY KEY", sql)
        return sql

    def _translate_upsert(self, sql):
        """Convert INSERT OR REPLACE INTO <table> to ON CONFLICT DO UPDATE."""
        m = _RE_INSERT_OR_REPLACE.search(sql)
        if not m:
            return sql

        table = m.group(1).lower()
        mapping = _UPSERT_MAP.get(table)
        if not mapping:
            # Unknown table: fall back to plain INSERT (will error on conflict)
            return _RE_INSERT_OR_REPLACE.sub(f"INSERT INTO {table}", sql)

        # Replace the INSERT OR REPLACE prefix
        sql = _RE_INSERT_OR_REPLACE.sub(f"INSERT INTO {table}", sql)

        # Build ON CONFLICT clause
        pk = ", ".join(mapping["pk"])
        updates = ", ".join(f"{c}=EXCLUDED.{c}" for c in mapping["cols"])
        conflict = f" ON CONFLICT ({pk}) DO UPDATE SET {updates}"

        # Append before trailing semicolons/whitespace
        sql = sql.rstrip().rstrip(";") + conflict
        return sql
