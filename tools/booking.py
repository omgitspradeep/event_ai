from datetime import datetime, timezone
from tools.feed import instant
import storage


def select(decision):
    saved = storage.load(decision.search_id)
    if saved is None:
        return {"status": "search_not_found"}
    if not decision.approved:
        return {"status": "declined", "next": "Revise and POST /search"}
    event = next((e for e in saved["options"]
                  if e["id"] == decision.event_id), None)
    if event is None:
        return {"status": "event_not_in_search"}
    start = instant(event["start"])
    if not start or start <= datetime.now(timezone.utc):
        return {"status": "expired_or_invalid_start"}
    return dict(status="approved", event=event, source=saved["source"],
                ticket_status="manual_check_required",
                booking_url=event["ticket_url"] or event["event_url"])
