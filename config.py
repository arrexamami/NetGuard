import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent


class Config:
    SECRET_KEY = os.environ.get("NETGUARD_SECRET_KEY") or os.urandom(32).hex()
    DATABASE_PATH = os.environ.get(
        "NETGUARD_DATABASE", str(BASE_DIR / "instance" / "netguard.sqlite3")
    )
    CONNECTIVITY_URL = os.environ.get(
        "NETGUARD_CONNECTIVITY_URL", "https://www.google.com/generate_204"
    )
    CONNECTIVITY_TIMEOUT = 2.5
    JSON_SORT_KEYS = False
