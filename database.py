import sqlite3
import uuid
import json

from pathlib import Path
from datetime import datetime, timezone


DB_PATH = Path(__file__).resolve().parent / "chat_history.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 15000")
    return conn


def _timestamp():
    return datetime.now(timezone.utc).isoformat()


def _decode_metadata(value):
    if not value:
        return None

    try:
        return json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return None


def init_db():
    with get_connection() as conn:
        conn.execute("PRAGMA journal_mode = WAL")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                conversation_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                metadata TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (conversation_id)
                REFERENCES conversations(conversation_id)
                ON DELETE CASCADE
            )
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_messages_conversation
            ON messages(conversation_id, id)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_conversations_updated
            ON conversations(updated_at DESC)
        """)


def create_conversation(title: str) -> str:
    conversation_id = str(uuid.uuid4())
    timestamp = _timestamp()
    clean_title = (title or "New Research").strip()[:120]

    with get_connection() as conn:
        conn.execute("""
            INSERT INTO conversations
            (conversation_id, title, created_at, updated_at)
            VALUES (?, ?, ?, ?)
        """, (conversation_id, clean_title, timestamp, timestamp))

    return conversation_id


def update_conversation_title(conversation_id: str, title: str) -> bool:
    clean_title = (title or "").strip()[:120]

    if not clean_title:
        return False

    with get_connection() as conn:
        cursor = conn.execute("""
            UPDATE conversations
            SET title = ?, updated_at = ?
            WHERE conversation_id = ?
        """, (clean_title, _timestamp(), conversation_id))

        return cursor.rowcount > 0


def save_message(
    conversation_id: str,
    role: str,
    content: str,
    metadata: dict = None
):
    if not conversation_id:
        raise ValueError("A conversation ID is required.")

    if role not in {"user", "assistant", "system"}:
        raise ValueError("Role must be user, assistant or system.")

    if not isinstance(content, str):
        raise TypeError("Message content must be a string.")

    timestamp = _timestamp()

    try:
        metadata_json = (
            json.dumps(metadata, ensure_ascii=False)
            if metadata is not None
            else None
        )
    except (TypeError, ValueError) as error:
        raise ValueError(f"Message metadata is not JSON serializable: {error}")

    with get_connection() as conn:
        cursor = conn.execute("""
            INSERT INTO messages
            (conversation_id, role, content, metadata, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (
            conversation_id,
            role,
            content,
            metadata_json,
            timestamp
        ))

        if cursor.rowcount != 1:
            raise RuntimeError("Message could not be saved.")

        conn.execute("""
            UPDATE conversations
            SET updated_at = ?
            WHERE conversation_id = ?
        """, (timestamp, conversation_id))

        if role == "user":
            conn.execute("""
                UPDATE conversations
                SET title = ?
                WHERE conversation_id = ?
                AND (title = '' OR title = 'New Research')
            """, (content.strip()[:120] or "New Research", conversation_id))


def get_history(conversation_id: str) -> list:
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT id, role, content, metadata, created_at
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id ASC
        """, (conversation_id,)).fetchall()

    return [
        {
            "id": row["id"],
            "role": row["role"],
            "content": row["content"],
            "metadata": _decode_metadata(row["metadata"]),
            "created_at": row["created_at"]
        }
        for row in rows
    ]


def get_conversations() -> list:
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT
                c.conversation_id,
                c.title,
                c.created_at,
                c.updated_at,
                COUNT(m.id) AS message_count
            FROM conversations c
            LEFT JOIN messages m
                ON c.conversation_id = m.conversation_id
            GROUP BY c.conversation_id
            ORDER BY c.updated_at DESC
        """).fetchall()

    return [dict(row) for row in rows]


def search_conversations(query: str) -> list:
    search_term = (query or "").strip()

    if not search_term:
        return get_conversations()

    pattern = f"%{search_term}%"

    with get_connection() as conn:
        rows = conn.execute("""
            SELECT DISTINCT
                c.conversation_id,
                c.title,
                c.created_at,
                c.updated_at,
                (
                    SELECT COUNT(*)
                    FROM messages m
                    WHERE m.conversation_id = c.conversation_id
                ) AS message_count
            FROM conversations c
            LEFT JOIN messages m
                ON c.conversation_id = m.conversation_id
            WHERE c.title LIKE ?
                OR m.content LIKE ?
            ORDER BY c.updated_at DESC
        """, (pattern, pattern)).fetchall()

    return [dict(row) for row in rows]


def get_dashboard_stats() -> dict:
    with get_connection() as conn:
        conversation_count = conn.execute("""
            SELECT COUNT(*) FROM conversations
        """).fetchone()[0]

        message_count = conn.execute("""
            SELECT COUNT(*) FROM messages
        """).fetchone()[0]

        report_count = conn.execute("""
            SELECT COUNT(*)
            FROM messages
            WHERE role = 'assistant'
        """).fetchone()[0]

        user_query_count = conn.execute("""
            SELECT COUNT(*)
            FROM messages
            WHERE role = 'user'
        """).fetchone()[0]

    return {
        "conversations": conversation_count,
        "messages": message_count,
        "reports": report_count,
        "user_queries": user_query_count
    }


def delete_conversation(conversation_id: str) -> bool:
    with get_connection() as conn:
        cursor = conn.execute("""
            DELETE FROM conversations
            WHERE conversation_id = ?
        """, (conversation_id,))

        return cursor.rowcount > 0


init_db()
