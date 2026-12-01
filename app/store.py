import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "agent.db"
HISTORY_LIMIT = 30
RETENTION_DAYS = 90
UNPROCESSED = ("", "[áudio]")

SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    chat TEXT NOT NULL,
    from_me INTEGER NOT NULL,
    by_agent INTEGER NOT NULL DEFAULT 0,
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


def save(chat, messages):
    with db:
        db.executemany(
            """INSERT INTO messages (id, chat, from_me, kind, text, time, stored_at) VALUES (?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT (id) DO UPDATE SET text = excluded.text WHERE messages.text IN (?, ?)""",
            [(m["id"], chat, int(m["fromMe"]), m["kind"], m["text"], m["time"], now(), *UNPROCESSED) for m in messages],
        )


def mark_sent(chat, message_id, text):
    with db:
        db.execute(
            """INSERT INTO messages (id, chat, from_me, by_agent, kind, text, time, stored_at) VALUES (?, ?, 1, 1, 'text', ?, '', ?)
               ON CONFLICT (id) DO UPDATE SET by_agent = 1""",
            (message_id, chat, text, now()),
        )


def known_texts(ids):
    if not ids:
        return {}
    rows = db.execute(
        f"SELECT id, text FROM messages WHERE id IN ({','.join('?' * len(ids))}) AND text NOT IN (?, ?)",
        [*ids, *UNPROCESSED],
    )
    return dict(rows.fetchall())


def purge_inactive(days=RETENTION_DAYS):
    cutoff = (datetime.now() - timedelta(days=days)).isoformat(timespec="seconds")
    with db:
        chats = [row[0] for row in db.execute("SELECT chat FROM messages GROUP BY chat HAVING MAX(stored_at) < ?", (cutoff,))]
        db.executemany("DELETE FROM messages WHERE chat = ?", [(chat,) for chat in chats])
    return len(chats)


def history(chat, exclude_ids=(), limit=HISTORY_LIMIT):
    rows = db.execute("SELECT id, from_me, by_agent, text FROM messages WHERE chat = ? ORDER BY rowid DESC", (chat,))
    kept = []
    for message_id, from_me, by_agent, text in rows:
        if message_id in exclude_ids:
            continue
        kept.append({"id": message_id, "fromMe": bool(from_me), "byAgent": bool(by_agent), "text": text})
        if len(kept) == limit:
            break
    return kept[::-1]
