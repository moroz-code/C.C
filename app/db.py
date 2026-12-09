import sqlite3
from typing import Any
from .config import DATA_DIR, DB_PATH


def connect() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );
            CREATE INDEX IF NOT EXISTS idx_messages_id ON messages(id);
            CREATE INDEX IF NOT EXISTS idx_memories_id ON memories(id);
            """
        )


def save_message(role: str, content: str) -> None:
    with connect() as conn:
        conn.execute("INSERT INTO messages(role, content) VALUES (?, ?)", (role, content))


def get_history(limit: int = 30) -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT id, role, content, created_at FROM "
            "(SELECT id, role, content, created_at FROM messages ORDER BY id DESC LIMIT ?) "
            "ORDER BY id ASC", (limit,)
        ).fetchall()
    return [dict(row) for row in rows]


def add_memory(content: str) -> bool:
    value = content.strip()
    if not value:
        return False
    with connect() as conn:
        cursor = conn.execute("INSERT OR IGNORE INTO memories(content) VALUES (?)", (value,))
        return cursor.rowcount > 0


def get_memories(limit: int = 20) -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT id, content, created_at FROM memories ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(row) for row in rows]


def delete_memory(memory_id: int) -> bool:
    with connect() as conn:
        cursor = conn.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
        return cursor.rowcount > 0
