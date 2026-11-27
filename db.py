import os
import sqlite3
from pathlib import Path
from flask import g

# On Render (or similar), set DATABASE_PATH to a file on the persistent disk,
# e.g. /var/data/incendo.db — otherwise defaults to local instance/incendo.db,
# which is fine for local development but NOT persistent on most free hosting.
DB_PATH = Path(os.environ.get("DATABASE_PATH", Path(__file__).parent / "instance" / "incendo.db"))
SCHEMA_PATH = Path(__file__).parent / "schema.sql"


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    with open(SCHEMA_PATH) as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()


def init_app(app):
    app.teardown_appcontext(close_db)
