import os
import sqlite3
from datetime import datetime, timezone

DB_PATH = os.getenv("CHAT_DB_PATH", "chat_history.db")


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS conversations (
            thread_id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            thread_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_messages_thread ON messages(thread_id, id)"
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            thread_id TEXT NOT NULL,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            rating INTEGER NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    return conn


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def save_message(thread_id: str, role: str, content: str) -> None:
    now = _now()
    with _connect() as conn:
        row = conn.execute(
            "SELECT title FROM conversations WHERE thread_id = ?", (thread_id,)
        ).fetchone()
        if row is None:
            title = content.strip().replace("\n", " ")[:60] or "New conversation"
            conn.execute(
                "INSERT INTO conversations (thread_id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
                (thread_id, title, now, now),
            )
        else:
            conn.execute(
                "UPDATE conversations SET updated_at = ? WHERE thread_id = ?",
                (now, thread_id),
            )
        conn.execute(
            "INSERT INTO messages (thread_id, role, content, created_at) VALUES (?, ?, ?, ?)",
            (thread_id, role, content, now),
        )


def list_conversations(limit: int = 30) -> list[dict]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT thread_id, title, created_at, updated_at FROM conversations "
            "ORDER BY updated_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


def get_messages(thread_id: str) -> list[dict]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT role, content, created_at FROM messages WHERE thread_id = ? ORDER BY id",
            (thread_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def delete_conversation(thread_id: str) -> None:
    with _connect() as conn:
        conn.execute("DELETE FROM messages WHERE thread_id = ?", (thread_id,))
        conn.execute("DELETE FROM feedback WHERE thread_id = ?", (thread_id,))
        conn.execute("DELETE FROM conversations WHERE thread_id = ?", (thread_id,))


def save_feedback(thread_id: str, question: str, answer: str, rating: int) -> None:
    with _connect() as conn:
        conn.execute(
            "INSERT INTO feedback (thread_id, question, answer, rating, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (thread_id, question, answer, int(rating), _now()),
        )


def get_feedback_stats() -> dict:
    with _connect() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS total, "
            "SUM(CASE WHEN rating = 1 THEN 1 ELSE 0 END) AS positive, "
            "SUM(CASE WHEN rating = 0 THEN 1 ELSE 0 END) AS negative "
            "FROM feedback"
        ).fetchone()
    return {
        "total": row["total"] or 0,
        "positive": row["positive"] or 0,
        "negative": row["negative"] or 0,
    }
