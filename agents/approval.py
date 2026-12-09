import os
import storage
from tools import booking, calendar_api


def booking_agent(decision):
    result = booking.select(decision)
    storage.record(decision, result["status"])
    return {"search_id": decision.search_id, **result}


def confirmation_agent(decision, selection):
    draft = calendar_api.build(selection)
    if not decision.write_calendar:
        result = dict(status="preview", calendar_preview=draft)
    elif os.getenv("CALENDAR") != "google":
        result = dict(status="calendar_disabled")
    elif selection["source"] == "Fictional demo":
        result = dict(status="demo_preview_only")
    else:
        try:
            result = calendar_api.add(draft)
        except Exception as exc:
            # Keep tokens and provider responses out of API error messages.
            result = dict(status="calendar_unconfirmed",
                          error_type=type(exc).__name__,
                          hint="Check Calendar and credentials before retrying.")
    storage.record(decision, result["status"])
    return {**selection, **result}
