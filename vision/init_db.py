"""Initialize the local SQLite database from db/schema.sql."""

import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "db" / "lumi_adaptive.db"
SCHEMA_PATH = ROOT / "db" / "schema.sql"


def initialize() -> Path:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    return DB_PATH


if __name__ == "__main__":
    print(initialize())
