"""SQLite history of classifications."""
import json
import sqlite3
from contextlib import closing
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "history.db"


def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def query(sql, args=()):
    with closing(connect()) as conn, conn:
        return conn.execute(sql, args).fetchall()


def execute(sql, args=()):
    """Run a write; return (lastrowid, rowcount)."""
    with closing(connect()) as conn, conn:
        cursor = conn.execute(sql, args)
        return cursor.lastrowid, cursor.rowcount


def init():
    execute(
        """CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
            filename TEXT NOT NULL,
            category TEXT NOT NULL,
            confidence REAL NOT NULL,
            scores TEXT NOT NULL,
            correction TEXT,
            thumb BLOB NOT NULL
        )"""
    )


def add(filename, category, confidence, scores, thumb):
    row_id, _ = execute(
        "INSERT INTO history (filename, category, confidence, scores, thumb) VALUES (?, ?, ?, ?, ?)",
        (filename, category, confidence, json.dumps(scores), thumb),
    )
    return row_id
