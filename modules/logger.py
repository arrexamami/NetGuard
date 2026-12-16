from datetime import datetime, timezone

from database.db import insert_log


def log_event(database_path, level, category, message):
    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    insert_log(database_path, level, category, str(message)[:500], timestamp)
    return timestamp
