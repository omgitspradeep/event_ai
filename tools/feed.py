"""Offline teaching data and cached Jazz Live UK listings."""
import json
import os
from datetime import datetime, timedelta, timezone
from threading import Lock # to prevent multiple threads from writing to the same file simultaneously i.e. to avoid race conditions
from time import time
from urllib.parse import urlparse
import httpx
import storage

URL = "https://clubgre2jazz.com/uk/api/v1/events.json"
lock = Lock()


# to convert a date/time string into a UTC datetime object
def instant(value):
    try:
        dt = datetime.fromisoformat(value)
        # dt.tzinfo:checks timezone info, astimezone(timezone.utc)->convert to UTC timezone
        return dt.astimezone(timezone.utc) if dt.tzinfo else None
    except (ValueError, TypeError):
        return None


# This function generates fake jazz event data for development and testing. NO external API calls are made here.
def demo(now):
    # Our demo events start around seven days from the current date, at 7 PM.
    start = (now + timedelta(days=7)).replace(hour=19, minute=0, second=0, microsecond=0)

    # Each tuple contains: (id, title, style, price, venue, day_offset)
    examples = [
        ("swing", "Swing Night", "jazz", 15, "Room A", 0),
        ("bop", "Bebop Trio", "jazz", 18, "Room B", 1),
        ("jam", "Open Jazz Jam", "jazz", None, "Room C", 2),
        ("old", "Yesterday Jazz", "jazz", 0, "Room E", -10),
        ("vip", "Jazz Gala", "jazz", 80, "Room D", 4),
        ("tam", "Tambourine", "jazz", 40, "Blue Note London", 3)

        ]

    # list comprehension to create a list of dictionaries for each event, with the start date adjusted by the day_offset
    return [
        dict(
            id=key,
            title=title,
            style=style,
            price_from=price,
            venue=venue,
            city="London",
            start=(start + timedelta(days=offset)).isoformat()
        )
        for key, title, style, price, venue, offset in examples
    ]


# Here, our application hits the external Jazz events API and caches the results
def live():

    # define the cache file location
    path = storage.PRIVATE / "feed.json"  # application stores downloaded event data in this JSON file
    with lock:
        if path.exists() and time() - path.stat().st_mtime < 86400: # if "path exists" and "file is less than 24 hours old" 
            # When a valid cache exists, the external API is not called
            return json.loads(path.read_text(encoding="utf8"))

        # if the cache file doesn't exist or is older than 24 hours, fetch new data from the external API
        response = httpx.get(URL, timeout=30, follow_redirects=True)
        response.raise_for_status()
        events = response.json()["events"] # extract the json data
        if not isinstance(events, list): # makes sure the api returns a list ofevents
            raise ValueError("Expected an events list")
        path.parent.mkdir(exist_ok=True) # create parent directory is does not exists

        # write data in temporary  file first to avoid partial writes in case of an error i.e. feed.tmp is created first, then renamed to feed.json after writing is complete
        temp = path.with_suffix(".tmp") 
        temp.write_text(json.dumps(events), encoding="utf8")
        temp.replace(path)
        # new "api data" ->feed.tmp -> replace old "feed.json" -> updated "feed.json"
       
        return events


def discover(city):
    now = datetime.now(timezone.utc)
    mode = os.getenv("FEED", "demo") # determine from where data comes from: demo mode or live mode

    if mode not in {"demo", "live"}:
        raise ValueError("FEED must be demo or live")

    # get the event data
    rows = demo(now) if mode == "demo" else live()
    
    unique = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        if str(row.get("city")).strip().casefold() != city.casefold():
            continue
        start = instant(row.get("start"))
        if not start or start <= now or not row.get("id") or not row.get("title"):
            continue
        event = {k: row.get(k) for k in (
            "id", "title", "artist", "venue", "city", "style", "price_from",
            "event_url", "ticket_url", "end")}
        event["id"] = str(event["id"])
        event["start"] = start.isoformat()
        for key in ("event_url", "ticket_url"):
            link = event[key] or ""
            if urlparse(link).scheme != "https":
                event[key] = None
        unique[event["id"]] = event
    return mode, list(unique.values())
