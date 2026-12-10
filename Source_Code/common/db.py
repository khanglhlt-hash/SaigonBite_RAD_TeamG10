# Source_Code/common/db.py
# Author: Nguyen Duy Khang (524H0017)
import os
import sqlite3
from contextlib import contextmanager

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DB_PATH = os.path.join(ROOT_DIR, "Database_SQL", "saigonbite.db")


def get_connection():
    """Mo ket noi SQLite voi foreign_keys = ON va tra ve dict-like Row."""
    conn = sqlite3.connect(DB_PATH, timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def transaction_immediate():
    """Transaction BEGIN IMMEDIATE de chan race condition (R-02)."""
    conn = get_connection()
    conn.isolation_level = None
    try:
        conn.execute("BEGIN IMMEDIATE;")
        yield conn
        conn.execute("COMMIT;")
    except Exception:
        conn.execute("ROLLBACK;")
        raise
    finally:
        conn.close()