import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "agent.db"
HISTORY_LIMIT = 30
RETENTION_DAYS = 90

SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    chat TEXT NOT NULL,
    from_me INTEGER NOT NULL,
    kind TEXT NOT NULL,
    text TEXT NOT NULL,
    time TEXT NOT NULL,
    stored_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS messages_chat ON messages (chat);
"""


def connect(path=DB_PATH):
    if path != ":memory:":
        Path(path).parent.mkdir(exist_ok=True)
    connection = sqlite3.connect(path)
    connection.executescript(SCHEMA)
    return connection


db = connect()


def now():
    return datetime.now().isoformat(timespec="seconds")


def insert(rows):
    with db:
        db.executemany(
            "INSERT OR IGNORE INTO messages (id, chat, from_me, kind, text, time, stored_at) VALUES (?, ?, ?, ?, ?, ?, ?)", rows,
        )


def save_received(chat, messages):
    insert([(m["id"], chat, 0, m["kind"], m["text"], m["time"], now()) for m in messages])


def save_sent(chat, message_id, text):
    insert([(message_id, chat, 1, "text", text, "", now())])


def known_texts(ids):
    if not ids:
        return {}
    rows = db.execute(f"SELECT id, text FROM messages WHERE id IN ({','.join('?' * len(ids))})", list(ids))
    return dict(rows.fetchall())


def purge_inactive(days=RETENTION_DAYS):
    cutoff = (datetime.now() - timedelta(days=days)).isoformat(timespec="seconds")
    with db:
        chats = [row[0] for row in db.execute("SELECT chat FROM messages GROUP BY chat HAVING MAX(stored_at) < ?", (cutoff,))]
        db.executemany("DELETE FROM messages WHERE chat = ?", [(chat,) for chat in chats])
    return len(chats)


def history(chat, exclude_ids=(), limit=HISTORY_LIMIT):
    rows = db.execute("SELECT id, from_me, text FROM messages WHERE chat = ? ORDER BY rowid DESC", (chat,))
    kept = [{"fromMe": bool(from_me), "text": text} for message_id, from_me, text in rows if message_id not in exclude_ids]
    return kept[:limit][::-1]
