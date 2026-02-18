"""Database layer - supports both SQLite (dev) and MySQL (production)."""
import os
import re
import sqlite3

DATABASE = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'sms.db')
DATABASE_URL = os.environ.get('DATABASE_URL')

def get_db():
    if DATABASE_URL:
        import pymysql
        import pymysql.cursors
        m = re.match(r'mysql://([^:]+):([^@]+)@([^:]+):(\d+)/(.+)', DATABASE_URL)
        user, password, host, port, db = m.groups()
        conn = pymysql.connect(
            host=host, port=int(port), user=user,
            password=password, database=db,
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=False, charset='utf8mb4'
        )
        return MySQLWrapper(conn)
    else:
        conn = sqlite3.connect(DATABASE)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn


class MySQLWrapper:
    """Wraps a PyMySQL connection to behave like SQLite for our code."""
    def __init__(self, conn):
        self._conn = conn

    def execute(self, sql, params=()):
        sql = sql.replace('?', '%s')
        # Fix SQLite-specific functions
        sql = sql.replace("datetime('now')", "NOW()")
        sql = sql.replace("date('now')", "CURDATE()")
        sql = sql.replace('INSERT OR REPLACE', 'REPLACE')
        sql = sql.replace('INSERT OR IGNORE', 'INSERT IGNORE')
        cursor = self._conn.cursor()
        cursor.execute(sql, params)
        return CursorWrapper(cursor)

    def executemany(self, sql, params_list):
        sql = sql.replace('?', '%s')
        sql = sql.replace("datetime('now')", "NOW()")
        sql = sql.replace('INSERT OR REPLACE', 'REPLACE')
        sql = sql.replace('INSERT OR IGNORE', 'INSERT IGNORE')
        cursor = self._conn.cursor()
        cursor.executemany(sql, params_list)
        return CursorWrapper(cursor)

    def commit(self):
        self._conn.commit()

    def close(self):
        self._conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


class CursorWrapper:
    """Wraps a PyMySQL cursor to behave like SQLite cursor."""
    def __init__(self, cursor):
        self._cursor = cursor

    def fetchone(self):
        return self._cursor.fetchone()

    def fetchall(self):
        return self._cursor.fetchall()

    @property
    def lastrowid(self):
        return self._cursor.lastrowid

    def __iter__(self):
        return iter(self._cursor.fetchall())


def init_db():
    """Initialize database tables - only runs on SQLite (local dev)."""
    if DATABASE_URL:
        return  # MySQL tables managed separately
    import sqlite3
    conn = sqlite3.connect(DATABASE)
    # Tables already exist from original database.py
    conn.close()

def seed_db():
    """Seed demo data - only runs on SQLite (local dev)."""
    if DATABASE_URL:
        return  # Don't seed production MySQL