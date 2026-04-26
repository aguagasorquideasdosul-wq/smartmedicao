import os
import re
import sqlite3
from urllib.parse import urlparse

import psycopg2
from psycopg2.extras import RealDictCursor

from .config import DB_PATH, DB_TYPE

QUESTION_MARKER = re.compile(r"\?")
INSERT_IGNORE_PATTERN = re.compile(r"INSERT\s+OR\s+IGNORE\s+INTO", re.IGNORECASE)
INSERT_PATTERN = re.compile(r"^\s*INSERT", re.IGNORECASE)
RETURNING_PATTERN = re.compile(r"\bRETURNING\b", re.IGNORECASE)


def _translate_sql(sql: str) -> str:
    """Translate SQLite-compatible SQL into PostgreSQL-compatible SQL."""
    normalized = sql

    # Translate INSERT OR IGNORE to Postgres ON CONFLICT DO NOTHING.
    if INSERT_IGNORE_PATTERN.search(normalized):
        normalized = INSERT_IGNORE_PATTERN.sub("INSERT INTO", normalized)
        if "ON CONFLICT" not in normalized.upper():
            normalized = normalized.rstrip().rstrip(";") + " ON CONFLICT DO NOTHING"

    return normalized


class CursorWrapper:
    def __init__(self, cursor, db_type: str):
        self._cursor = cursor
        self.db_type = db_type
        self._lastrowid = None

    def execute(self, sql, params=None):
        if self.db_type == 'postgresql':
            sql = _translate_sql(sql)
            sql = QUESTION_MARKER.sub('%s', sql)
            if INSERT_PATTERN.match(sql) and not RETURNING_PATTERN.search(sql):
                sql = sql.rstrip().rstrip(';') + ' RETURNING id'
                self._cursor.execute(sql, params or ())
                row = self._cursor.fetchone()
                self._lastrowid = row[0] if row else None
                return

        result = self._cursor.execute(sql, params or ())
        if self.db_type == 'sqlite':
            self._lastrowid = getattr(self._cursor, 'lastrowid', None)
        return result

    def executemany(self, sql, seq_of_params):
        if self.db_type == 'postgresql':
            sql = _translate_sql(sql)
            sql = QUESTION_MARKER.sub('%s', sql)
        return self._cursor.executemany(sql, seq_of_params)

    def fetchone(self):
        return self._cursor.fetchone()

    def fetchall(self):
        return self._cursor.fetchall()

    def close(self):
        return self._cursor.close()

    def __iter__(self):
        return iter(self._cursor)

    @property
    def lastrowid(self):
        if self.db_type == 'postgresql':
            return self._lastrowid
        return getattr(self._cursor, 'lastrowid', None)

    def __getattr__(self, name):
        return getattr(self._cursor, name)


class ConnectionWrapper:
    def __init__(self, conn, db_type: str):
        self._conn = conn
        self.db_type = db_type

    def cursor(self, cursor_factory=None):
        if self.db_type == 'postgresql' and cursor_factory is not None:
            cursor = self._conn.cursor(cursor_factory=cursor_factory)
            return CursorWrapper(cursor, self.db_type)
        return CursorWrapper(self._conn.cursor(), self.db_type)

    def commit(self):
        return self._conn.commit()

    def rollback(self):
        return self._conn.rollback()

    def close(self):
        return self._conn.close()

    def __getattr__(self, name):
        return getattr(self._conn, name)


def get_connection():
    """Return a DB connection for the configured backend."""
    if DB_TYPE == 'postgresql':
        parsed = urlparse(DB_PATH)
        connect_args = {
            'host': parsed.hostname,
            'port': parsed.port or 5432,
            'database': parsed.path.lstrip('/'),
            'user': parsed.username,
            'password': parsed.password,
        }
        if parsed.query:
            # Keep query params such as sslmode or gssencmode if provided.
            for part in parsed.query.split('&'):
                if '=' in part:
                    key, value = part.split('=', 1)
                    connect_args[key] = value
        conn = psycopg2.connect(**connect_args)
        return ConnectionWrapper(conn, DB_TYPE)

    # SQLite fallback
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    return sqlite3.connect(DB_PATH)


def get_dict_cursor(conn):
    """Get a cursor that returns dict-like rows for Postgres."""
    if DB_TYPE == 'postgresql':
        return conn.cursor(cursor_factory=RealDictCursor)
    return conn.cursor()
