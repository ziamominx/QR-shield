"""SQLite storage for optional accounts, preferences and cloud scan history.

The SQL is plain and portable so the same tables can move to PostgreSQL later.
Anonymous users do not need an account: their history stays in the browser.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    display_name TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS user_preferences (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    language TEXT NOT NULL DEFAULT 'en',
    text_size TEXT NOT NULL DEFAULT 'normal',
    high_contrast INTEGER NOT NULL DEFAULT 0,
    buddy_animations INTEGER NOT NULL DEFAULT 1,
    voice INTEGER NOT NULL DEFAULT 0,
    notifications INTEGER NOT NULL DEFAULT 1,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS scan_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    scan_type TEXT NOT NULL,
    payload_type TEXT NOT NULL DEFAULT '',
    payload TEXT NOT NULL,
    category TEXT NOT NULL,
    label TEXT NOT NULL,
    score REAL,
    summary TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_history_user_time ON scan_history(user_id, id DESC);
CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


@contextmanager
def connect():
    path: Path = config.db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def init_db() -> None:
    with connect() as con:
        con.executescript(SCHEMA)


# ------------------------------------------------------------------ users
def create_user(email: str, password_hash: str, display_name: str = "") -> int:
    with connect() as con:
        cur = con.execute(
            "INSERT INTO users (email, password_hash, display_name, created_at) VALUES (?, ?, ?, ?)",
            (email, password_hash, display_name, now_iso()),
        )
        return int(cur.lastrowid)


def get_user_by_email(email: str) -> sqlite3.Row | None:
    with connect() as con:
        return con.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()


def get_user_by_id(user_id: int) -> sqlite3.Row | None:
    with connect() as con:
        return con.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


# ---------------------------------------------------------------- sessions
def create_session(token_hash: str, user_id: int) -> None:
    created = datetime.now(timezone.utc)
    expires = created + timedelta(days=config.SESSION_DAYS)
    with connect() as con:
        con.execute(
            "INSERT INTO sessions (token_hash, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (token_hash, user_id, created.isoformat(timespec="seconds"), expires.isoformat(timespec="seconds")),
        )


def get_session_user(token_hash: str) -> sqlite3.Row | None:
    with connect() as con:
        row = con.execute(
            "SELECT u.*, s.expires_at FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token_hash = ?",
            (token_hash,),
        ).fetchone()
    if row is None:
        return None
    if row["expires_at"] <= datetime.now(timezone.utc).isoformat(timespec="seconds"):
        delete_session(token_hash)
        return None
    return row


def delete_session(token_hash: str) -> None:
    with connect() as con:
        con.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))


# ------------------------------------------------------------- preferences
DEFAULT_PREFERENCES = {
    "language": "en",
    "text_size": "normal",
    "high_contrast": False,
    "buddy_animations": True,
    "voice": False,
    "notifications": True,
}


def get_preferences(user_id: int) -> dict:
    with connect() as con:
        row = con.execute("SELECT * FROM user_preferences WHERE user_id = ?", (user_id,)).fetchone()
    if row is None:
        return dict(DEFAULT_PREFERENCES)
    return {
        "language": row["language"],
        "text_size": row["text_size"],
        "high_contrast": bool(row["high_contrast"]),
        "buddy_animations": bool(row["buddy_animations"]),
        "voice": bool(row["voice"]),
        "notifications": bool(row["notifications"]),
    }


def save_preferences(user_id: int, prefs: dict) -> None:
    with connect() as con:
        con.execute(
            """INSERT INTO user_preferences
                   (user_id, language, text_size, high_contrast, buddy_animations, voice, notifications, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(user_id) DO UPDATE SET
                   language=excluded.language, text_size=excluded.text_size,
                   high_contrast=excluded.high_contrast, buddy_animations=excluded.buddy_animations,
                   voice=excluded.voice, notifications=excluded.notifications, updated_at=excluded.updated_at""",
            (
                user_id,
                prefs["language"],
                prefs["text_size"],
                int(prefs["high_contrast"]),
                int(prefs["buddy_animations"]),
                int(prefs["voice"]),
                int(prefs["notifications"]),
                now_iso(),
            ),
        )


# ----------------------------------------------------------------- history
def add_history(user_id: int, report: dict, summary: str) -> int:
    with connect() as con:
        cur = con.execute(
            """INSERT INTO scan_history (user_id, scan_type, payload_type, payload, category, label, score, summary, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                user_id,
                report.get("scan_type", "url"),
                report.get("payload_type", ""),
                str(report.get("payload", ""))[:500],
                report.get("category", "gray"),
                report.get("label", ""),
                report.get("score"),
                summary[:500],
                now_iso(),
            ),
        )
        return int(cur.lastrowid)


def list_history(user_id: int, limit: int = 50, category: str | None = None) -> tuple[list[dict], int]:
    with connect() as con:
        total = con.execute(
            "SELECT COUNT(*) FROM scan_history WHERE user_id = ?" + (" AND category = ?" if category else ""),
            (user_id, category) if category else (user_id,),
        ).fetchone()[0]
        sql = "SELECT id, scan_type, payload_type, payload, category, label, score, summary, created_at FROM scan_history WHERE user_id = ?"
        args: list = [user_id]
        if category:
            sql += " AND category = ?"
            args.append(category)
        sql += " ORDER BY id DESC LIMIT ?"
        args.append(limit)
        rows = con.execute(sql, args).fetchall()
    return [dict(r) for r in rows], int(total)


def delete_history(user_id: int, item_id: int | None = None) -> int:
    with connect() as con:
        if item_id is None:
            cur = con.execute("DELETE FROM scan_history WHERE user_id = ?", (user_id,))
        else:
            cur = con.execute("DELETE FROM scan_history WHERE user_id = ? AND id = ?", (user_id, item_id))
        return int(cur.rowcount)
