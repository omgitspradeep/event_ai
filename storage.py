"""One local user's searches, decisions and calendar receipts."""
import json
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path
from uuid import uuid4

PRIVATE = Path(__file__).resolve().parent / "private"


@contextmanager
def db():
    PRIVATE.mkdir(exist_ok=True)
    with closing(sqlite3.connect(PRIVATE / "events.db", timeout=15)) as con:
        with con:
            con.execute("""CREATE TABLE IF NOT EXISTS searches
                (id TEXT PRIMARY KEY, result TEXT NOT NULL)""")
            con.execute("""CREATE TABLE IF NOT EXISTS decisions
                (search_id TEXT, event_id TEXT, status TEXT,
                 recorded_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
            con.execute("""CREATE TABLE IF NOT EXISTS receipts
                (event_key TEXT PRIMARY KEY, result TEXT NOT NULL)""")
            yield con


def save(result):
    key = uuid4().hex
    with db() as con:
        con.execute("INSERT INTO searches VALUES (?, ?)",
                    (key, json.dumps(result)))
    return {"search_id": key, **result}


def load(key):
    with db() as con:
        row = con.execute("SELECT result FROM searches WHERE id=?",
                          (key,)).fetchone()
    return json.loads(row[0]) if row else None


def record(decision, status):
    with db() as con:
        con.execute("INSERT INTO decisions(search_id,event_id,status) "
                    "VALUES (?,?,?)",
                    (decision.search_id, decision.event_id, status))


def remember(key, receipt):
    with db() as con:
        con.execute("INSERT OR REPLACE INTO receipts VALUES (?,?)",
                    (key, json.dumps(receipt)))
