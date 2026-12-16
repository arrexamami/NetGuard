import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path


DEFAULT_SETTINGS = {
    "refresh_interval": 3,
    "latency_threshold": 150,
    "cpu_threshold": 85,
    "ram_threshold": 90,
    "history_duration": 60,
    "theme": "dark",
}


def connect(database_path):
    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=5)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


@contextmanager
def database(database_path):
    connection = connect(database_path)
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db(database_path):
    with database(database_path) as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                latency_ms REAL,
                download_bps REAL,
                upload_bps REAL,
                cpu_percent REAL NOT NULL,
                memory_percent REAL NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_history_timestamp ON history(timestamp);
            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                level TEXT NOT NULL,
                category TEXT NOT NULL,
                message TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_logs_timestamp ON logs(timestamp);
            """
        )
        for key, value in DEFAULT_SETTINGS.items():
            connection.execute(
                "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
                (key, json.dumps(value)),
            )


def get_settings(database_path):
    with database(database_path) as connection:
        rows = connection.execute("SELECT key, value FROM settings").fetchall()
    values = DEFAULT_SETTINGS.copy()
    for row in rows:
        try:
            values[row["key"]] = json.loads(row["value"])
        except (TypeError, json.JSONDecodeError):
            continue
    return values


def save_settings(database_path, settings):
    with database(database_path) as connection:
        connection.executemany(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            [(key, json.dumps(value)) for key, value in settings.items()],
        )


def insert_history(database_path, sample):
    with database(database_path) as connection:
        connection.execute(
            """INSERT INTO history
               (timestamp, latency_ms, download_bps, upload_bps, cpu_percent, memory_percent)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                sample["timestamp"],
                sample.get("latency_ms"),
                sample.get("download_bps"),
                sample.get("upload_bps"),
                sample["cpu_percent"],
                sample["memory_percent"],
            ),
        )


def query_history(database_path, limit=120):
    with database(database_path) as connection:
        rows = connection.execute(
            "SELECT timestamp, latency_ms, download_bps, upload_bps, cpu_percent, "
            "memory_percent FROM history ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(row) for row in reversed(rows)]


def clear_history(database_path):
    with database(database_path) as connection:
        connection.execute("DELETE FROM history")


def insert_log(database_path, level, category, message, timestamp):
    with database(database_path) as connection:
        connection.execute(
            "INSERT INTO logs (timestamp, level, category, message) VALUES (?, ?, ?, ?)",
            (timestamp, level, category, message),
        )


def query_logs(database_path, limit=200, category=None, search=None):
    clauses = []
    parameters = []
    if category:
        clauses.append("category = ?")
        parameters.append(category)
    if search:
        clauses.append("(message LIKE ? OR category LIKE ? OR level LIKE ?)")
        term = f"%{search}%"
        parameters.extend((term, term, term))
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    parameters.append(limit)
    with database(database_path) as connection:
        rows = connection.execute(
            f"SELECT id, timestamp, level, category, message FROM logs {where} "
            "ORDER BY timestamp DESC, id DESC LIMIT ?",
            parameters,
        ).fetchall()
    return [dict(row) for row in rows]
