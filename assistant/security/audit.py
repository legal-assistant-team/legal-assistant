import sqlite3
from datetime import datetime


def init_db(db_path: str) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS actions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT, tool TEXT, args TEXT,
                decision TEXT, result TEXT)""")


def log_action(db_path, tool, args, decision, result) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "INSERT INTO actions (ts, tool, args, decision, result) "
            "VALUES (?, ?, ?, ?, ?)",
            (datetime.now().isoformat(timespec="seconds"),
             tool, str(args), decision, str(result)[:500]))


def denied_actions(db_path, limit: int = 20):
    with sqlite3.connect(db_path) as conn:
        return conn.execute(
            "SELECT ts, tool, args, result FROM actions "
            "WHERE decision = 'denied' ORDER BY id DESC LIMIT ?",
            (limit,)).fetchall()