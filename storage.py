"""One local user's searches, decisions and calendar receipts."""

import hashlib
import json
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path
from uuid import uuid4

PRIVATE = Path(__file__).resolve().parent / "private"


#opens a db connection & prepares the tables if they don't exist. It yields a connection object to the caller, which can be used to execute SQL queries.
# context manager allows us to use "with"
@contextmanager
def db():
    PRIVATE.mkdir(exist_ok=True)
    with closing(sqlite3.connect(PRIVATE / "events.db", timeout=15)) as con:
        with con:
            con.execute("""CREATE TABLE IF NOT EXISTS searches(id TEXT PRIMARY KEY, result TEXT NOT NULL)""")
            con.execute("""CREATE TABLE IF NOT EXISTS decisions(search_id TEXT, event_id TEXT, status TEXT, recorded_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
            con.execute("""CREATE TABLE IF NOT EXISTS receipts(event_key TEXT PRIMARY KEY, result TEXT NOT NULL)""") # "Unique receipt ID", "Receipt info stored as JSON"
            yield con   #"db()" calling code receives the connection temporarily. 


def save(result):
    key = uuid4().hex # every saved search needs a unique ID i.e a83f92c51b1e4a8d9c7f123456789abc 
    with db() as con:
        #json.dumps() converts a Python dictionary into a JSON string.
        con.execute("INSERT INTO searches VALUES (?, ?)", (key, json.dumps(result)))
    return {"search_id": key, **result}

"""
**result -> unpacks the dictionary into key-value pairs and adds them to the new dictionary

eg:
{
    "search_id": "a83f92c51b1e4a8d9c7f123456789abc",
    "status": "success",
    "found": 10
}

"""

# Return the first matching row for the search whose ID matches the provided key
def load(key):
    with db() as con:
        row = con.execute("SELECT result FROM searches WHERE id=?", (key,)).fetchone()

    # result is still a JSON string so, convert to a dictionary using json.loads and return. If no row exists, return None
    return json.loads(row[0]) if row else None


# This function simply stores a user's decision "approve". it doesn't return anything. 
# SQLite automatically fills "recorded_at" column using CURRENT_TIMESTAMP.
def record(decision, status):
    with db() as con:

        booking_statuses = (
            "approved",
            "declined",
            "search_not_found",
            "event_not_in_search",
            "expired_or_invalid_start"
        )

        # Identify whether this is a booking or calendar record.
        condition = "IN" if status in booking_statuses else "NOT IN"

        # Check whether a record already exists for this stage.
        existing = con.execute(f"""
            SELECT rowid, status FROM decisions
            WHERE search_id = ?
            AND event_id = ?
            AND status {condition} (?, ?, ?, ?, ?)
            ORDER BY rowid DESC
            LIMIT 1
        """, (
            decision.search_id,
            decision.event_id,
            *booking_statuses
        )).fetchone()

        if existing:
            # Preserve successful calendar confirmations.
            if existing[1] in ("calendar_added", "already_in_calendar"):
                return

            # Update the existing record.
            con.execute("""
                UPDATE decisions
                SET status = ?, recorded_at = CURRENT_TIMESTAMP
                WHERE rowid = ?
            """, (status, existing[0]))

        else:
            # Insert a new row into the 'decisions' table with the provided values.

            con.execute("""
                INSERT INTO decisions(search_id, event_id, status)
                VALUES (?, ?, ?)
            """, (decision.search_id, decision.event_id, status))



# This function stores a booking receipt. The receipt is stored in the receipts table.
def remember(key, receipt):
    with db() as con:
        con.execute("INSERT OR REPLACE INTO receipts VALUES (?,?)", (key, json.dumps(receipt)))

"""
Eg:
-----------------------------------------
key = "event001"
receipt = {
    "booking_status": "confirmed",
    "restaurant": "Restaurant A",
    "confirmation_number": "XYZ123"
}
-----------------------------------------
"""