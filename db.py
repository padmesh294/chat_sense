import json
import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent / "chatsense.db"


def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS user_profile (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                name TEXT NOT NULL,
                role_focus TEXT NOT NULL,
                group_type TEXT NOT NULL,
                interests_json TEXT NOT NULL,
                keywords_json TEXT NOT NULL,
                theme_mode TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chat_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                raw_transcript TEXT NOT NULL,
                analyzed_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS checklist_state (
                item_key TEXT PRIMARY KEY,
                is_done INTEGER NOT NULL
            )
            """
        )


def save_profile(profile: dict, theme_mode: str = "Daylight Blue"):
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO user_profile (id, name, role_focus, group_type, interests_json, keywords_json, theme_mode)
            VALUES (1, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                name = excluded.name,
                role_focus = excluded.role_focus,
                group_type = excluded.group_type,
                interests_json = excluded.interests_json,
                keywords_json = excluded.keywords_json,
                theme_mode = excluded.theme_mode
            """,
            (
                profile["name"],
                profile["role_focus"],
                profile["group_type"],
                json.dumps(profile.get("interests", [])),
                json.dumps(profile.get("keywords", [])),
                theme_mode,
            ),
        )


def load_profile():
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM user_profile WHERE id = 1").fetchone()
        if not row:
            return None, "Daylight Blue"
        profile = {
            "name": row["name"],
            "role_focus": row["role_focus"],
            "group_type": row["group_type"],
            "interests": json.loads(row["interests_json"]),
            "keywords": json.loads(row["keywords_json"]),
        }
        return profile, row["theme_mode"]


def save_chat_session(title: str, raw_transcript: str, analyzed_feed: list) -> int:
    now_str = datetime.now().strftime("%d/%m/%Y %I:%M %p")
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO chat_sessions (title, raw_transcript, analyzed_json, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (title, raw_transcript, json.dumps(analyzed_feed), now_str),
        )
        return cur.lastrowid


def list_chat_sessions() -> list:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, title, created_at FROM chat_sessions ORDER BY id DESC LIMIT 20"
        ).fetchall()
        return [dict(r) for r in rows]


def load_chat_session(session_id: int):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT raw_transcript, analyzed_json FROM chat_sessions WHERE id = ?",
            (session_id,),
        ).fetchone()
        if not row:
            return "", []
        return row["raw_transcript"], json.loads(row["analyzed_json"])


def delete_chat_session(session_id: int):
    with get_conn() as conn:
        conn.execute("DELETE FROM chat_sessions WHERE id = ?", (session_id,))


def set_task_done(item_key: str, is_done: bool):
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO checklist_state (item_key, is_done)
            VALUES (?, ?)
            ON CONFLICT(item_key) DO UPDATE SET is_done = excluded.is_done
            """,
            (item_key, 1 if is_done else 0),
        )


def get_task_done(item_key: str) -> bool:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT is_done FROM checklist_state WHERE item_key = ?", (item_key,)
        ).fetchone()
        return bool(row["is_done"]) if row else False