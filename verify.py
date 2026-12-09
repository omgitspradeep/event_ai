"""Offline regression checks. Uses a temporary database and simulated Google."""
import os
import tempfile
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from main import app
import storage
from tools import calendar_api, advice
from models import Search

client = TestClient(app)
query = dict(location={"city": "London"}, interests=["jazz"],
             budget={"max": 50, "currency": "GBP"}, use_user_pref_info=False,
             user_pref_info={"preferred_style": "bebop"})


def post(path, data):
    r = client.post(path, json=data)
    assert r.status_code == 200, r.text
    return r.json()


class FakeGoogle:
    def post(self, url, json, timeout):
        self.body = json
        self.status_code = getattr(self, "next_code", 200)
        self.next_code = 409
        return self

    def get(self, url, timeout):
        assert url.endswith(self.body["id"])
        self.status_code = 200
        return self

    def raise_for_status(self):
        assert self.status_code == 200

    def json(self):
        return self.body


def check():
    first = post("/search", query)
    assert first["candidates_checked"] == 4
    assert [e["score"] for e in first["options"]] == [74, 74, 24]
    assert first["options"][0]["id"] == "swing"
    assert not first["history_included"]
    assert "bebop" not in advice.system_prompt(Search(**query))
    yes = dict(query, use_user_pref_info=True)
    assert "bebop" in advice.system_prompt(Search(**yes))
    assert post("/search", yes)["options"][0]["id"] == "bop"
    strict = post("/search", dict(query, include_unknown_prices=False))
    assert len(strict["options"]) == 2
    window = dict(start=first["options"][0]["start"], end=first["options"][0]["end"])
    timed = dict(query, availability=[window])
    assert len(post("/search", timed)["options"]) == 1
    assert not post("/search", dict(timed, travel_minutes=10))["options"]
    d = dict(search_id=first["search_id"], event_id="swing", approved=True)
    assert post("/approve", dict(d, approved=False))["status"] == "declined"
    assert post("/approve", dict(d, event_id="vip"))["status"] == "event_not_in_search"
    assert post("/approve", dict(d, search_id="bad"))["status"] == "search_not_found"
    assert client.post("/approve", json=dict(d, approved="true")).status_code == 422
    draft = post("/approve", d)["calendar_preview"]
    assert draft["summary"] == "Swing Night"
    assert post("/approve", dict(d, write_calendar=True))["status"] == "demo_preview_only"
    fake = FakeGoogle()
    assert calendar_api.insert(fake, draft)["status"] == "calendar_added"
    assert calendar_api.insert(fake, draft)["status"] == "already_in_calendar"
    old = storage.load(d["search_id"])
    old["options"][0]["start"] = "2000-01-01T12:00:00Z"
    expired = storage.save(old)
    assert post("/approve", dict(d, search_id=expired["search_id"]))[
        "status"] == "expired_or_invalid_start"
    print("PASS: search, preferences, time, approval, preview and simulated retry")


if __name__ == "__main__":
    settings = dict(FEED="demo", CALENDAR="google", USE_OLLAMA="0", SEMANTIC="0")
    with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, settings):
        storage.PRIVATE = Path(folder)
        check()
