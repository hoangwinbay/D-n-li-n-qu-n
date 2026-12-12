import sqlite3
from contextlib import contextmanager
from typing import Iterator

from .config import settings


def init_db(db_path: str | None = None) -> None:
    path = db_path or settings.db_path
    with sqlite3.connect(path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS licenses (
                key_code TEXT PRIMARY KEY,
                tier TEXT NOT NULL DEFAULT 'free',
                bound_device_id TEXT,
                device_model TEXT,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                revoked INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS key_sessions (
                session_id TEXT PRIMARY KEY,
                step INTEGER NOT NULL DEFAULT 0,
                step1_token TEXT NOT NULL,
                step2_token TEXT NOT NULL,
                issued_key TEXT,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS device_bans (
                device_id TEXT PRIMARY KEY,
                reason TEXT NOT NULL,
                banned_at TEXT NOT NULL
            );
            """
        )
        conn.commit()


@contextmanager
def get_conn(db_path: str | None = None) -> Iterator[sqlite3.Connection]:
    path = db_path or settings.db_path
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()
