"""Offline teaching data and cached Jazz Live UK listings."""
import json
import os
from datetime import datetime, timedelta, timezone
from threading import Lock
from time import time
from urllib.parse import urlparse
import httpx
import storage

URL = "https://clubgre2jazz.com/uk/api/v1/events.json"
lock = Lock()


def instant(value):
    try:
        dt = datetime.fromisoformat(value)
        return dt.astimezone(timezone.utc) if dt.tzinfo else None
    except (ValueError, TypeError):
        return None


def demo(now):
    start = (now + timedelta(days=7)).replace(
        hour=19, minute=0, second=0, microsecond=0)
    examples = [
        ("swing", "Swing Night", "jazz", 15, "Room A", 0),
        ("bop", "Bebop Trio", "jazz", 18, "Room B", 1),
        ("jam", "Open Jazz Jam", "jazz", None, "Room C", 2),
        ("vip", "Jazz Gala", "jazz", 80, "Room D", 3),
        ("old", "Yesterday Jazz", "jazz", 0, "Room E", -10)]
    return [dict(id=key, title=title, style=style, price_from=price,
                 venue=venue, city="London",
                 start=(start + timedelta(days=offset)).isoformat())
            for key, title, style, price, venue, offset in examples]


def live():
    path = storage.PRIVATE / "feed.json"
    with lock:
        if path.exists() and time() - path.stat().st_mtime < 86400:
            return json.loads(path.read_text(encoding="utf8"))
        response = httpx.get(URL, timeout=30, follow_redirects=True)
        response.raise_for_status()
        events = response.json()["events"]
        if not isinstance(events, list):
            raise ValueError("Expected an events list")
        path.parent.mkdir(exist_ok=True)
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(events), encoding="utf8")
        temp.replace(path)
        return events


def discover(city):
    now = datetime.now(timezone.utc)
    mode = os.getenv("FEED", "demo")
    if mode not in {"demo", "live"}:
        raise ValueError("FEED must be demo or live")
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
