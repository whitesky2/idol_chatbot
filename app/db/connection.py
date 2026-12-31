"""SQLite 연결을 생성합니다."""

import sqlite3

from app.core.config import APP_DATA_DIR, DB_PATH


def open_connection() -> sqlite3.Connection:
    """행을 이름으로 읽을 수 있는 SQLite 연결을 엽니다."""
    APP_DATA_DIR.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection
