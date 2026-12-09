"""Single-user Google Calendar integration. Credentials stay in private/."""
import hashlib
from threading import Lock
import storage

SCOPE = "https://www.googleapis.com/auth/calendar.events.owned"
BASE = "https://www.googleapis.com/calendar/v3/calendars/primary/events"
lock = Lock()


def build(selection):
    event = selection["event"]
    key = selection["source"] + "|" + event["id"] + "|" + event["start"]
    event_id = hashlib.sha256(key.encode()).hexdigest()
    notes = ["Attendance planned. Check tickets separately.",
             selection["source"], event["event_url"] or ""]
    if event["end_estimated"]:
        notes.append("End time estimated from your requested duration.")
    return {
        "id": event_id,
        "summary": event["title"],
        "location": ", ".join(filter(None, [event["venue"], event["city"]])),
        "description": "\n".join(notes),
        "start": {"dateTime": event["start"]},
        "end": {"dateTime": event["end"]},
        "extendedProperties": {"private": {"assistantKey": event_id}}
    }


def session():
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import AuthorizedSession
    token = storage.PRIVATE / "token.json"
    creds = Credentials.from_authorized_user_file(str(token), [SCOPE])
    return AuthorizedSession(creds)


def insert(client, body):
    key = body["id"]
    response = client.post(BASE, json=body, timeout=25)
    existing = response.status_code == 409
    if existing:
        response = client.get(BASE + "/" + key, timeout=25)
    response.raise_for_status()
    obj = response.json()
    marker = obj.get("extendedProperties", {}).get("private", {})
    if (obj.get("id") != key or marker.get("assistantKey") != key
            or obj.get("status") == "cancelled"):
        raise ValueError("Check the existing calendar entry")
    receipt = dict(status="already_in_calendar" if existing else "calendar_added",
                   calendar_id=key, calendar_link=obj.get("htmlLink"))
    storage.remember(key, receipt)
    return receipt


def add(body):
    with lock, session() as client:
        return insert(client, body)
