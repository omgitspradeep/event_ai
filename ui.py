"""Local browser interface. Run python -m uvicorn gig_ui:app from event_ai."""
import json
import os
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from langgraph.graph import StateGraph, START, END

import storage
import workflow
from agents import discovery, search
from models import Search, Decision
from tools import calendar_api

app = FastAPI(title="Setlist")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])
web = Path(__file__).resolve().parent / "ui"
app.mount("/assets", StaticFiles(directory=web))


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(web / "index.html")


@app.get("/health")
def health():
    return dict(status="running", feed=os.getenv("FEED", "demo"),
                calendar=os.getenv("CALENDAR", "preview"),
                token_present=(storage.PRIVATE / "token.json").is_file(),
                ollama_requested=os.getenv("USE_OLLAMA") == "1",
                semantic_requested=os.getenv("SEMANTIC") == "1")


@app.get("/approved")
def approvals():
    """Read existing decisions and Google receipts. Preview requests stay private drafts."""
    saved = {}
    if hasattr(storage, "approved_events"):
        for row in storage.approved_events():
            saved[row["source"], row["event"]["id"]] = row
    with storage.db() as con:
        receipts = dict(con.execute("SELECT event_key,result FROM receipts"))
        rows = con.execute("""
            SELECT d.search_id,d.event_id,d.status,s.result
            FROM decisions d JOIN searches s ON s.id=d.search_id
            ORDER BY d.rowid
        """).fetchall()
    for sid, eid, status, raw in rows:
        if status not in {"calendar_added", "already_in_calendar", "calendar_disabled",
                          "calendar_unconfirmed", "demo_preview_only", "approved", "approve"}:
            continue
        result = json.loads(raw)
        event = next((e for e in result["options"] if e["id"] == eid), None)
        if event is None:
            continue
        source = result["source"]
        key = (source, eid)
        receipt = json.loads(receipts.get(calendar_api.build(dict(source=source,event=event))["id"], "{}"))
        if receipt:
            status = receipt["status"]
        elif status in {"approved", "approve"}:
            continue
        if key in saved and saved[key]["status"] in {"calendar_added", "already_in_calendar"}:
            continue
        saved[key] = dict(search_id=sid, event=event, source=source, status=status,
                          calendar_link=receipt.get("calendar_link"))
    return sorted(saved.values(), key=lambda row: row["event"]["start"])


def skip_approved(state):
    source = "Jazz Live UK" if state["source"] == "live" else "Fictional demo"
    taken = {r["event"]["id"] for r in approvals() if r["source"] == source}
    return {"events": [e for e in state["events"] if e["id"] not in taken]}


# Reuse the existing agents. Remove approved events before choosing the top three.
graph = StateGraph(workflow.State)
previous = START
for step in (discovery.discovery_agent, search.preference_agent, search.feasibility_agent,
             skip_approved, search.ranking_agent, search.save_search):
    graph.add_node(step.__name__, step)
    graph.add_edge(previous, step.__name__)
    previous = step.__name__
graph.add_edge(previous, END)
pipeline = graph.compile()


@app.post("/search")
def find(request: Search):
    if not request.use_user_pref_info:
        request = request.model_copy(update={"user_pref_info": None})
    try:
        return pipeline.invoke({"request": request})["result"]
    except httpx.HTTPError as exc:
        raise HTTPException(502, "Could not load listings. Check your connection and try again.") from exc
    except ImportError as exc:
        raise HTTPException(503, "Check the optional Python packages in your virtual environment.") from exc


@app.post("/approve")
def approve(decision: Decision):
    return workflow.run_decision(decision)
