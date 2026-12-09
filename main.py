"""Run from the project folder with python -m uvicorn main:app."""
import os
import httpx
from fastapi import FastAPI, HTTPException
from models import Search, Decision
import workflow

app = FastAPI(title="Pradeep's Event Assistant", version="1.0")


@app.get("/health")
def health():
    return dict(status="running", feed=os.getenv("FEED", "demo"),
                ollama_requested=os.getenv("USE_OLLAMA") == "1",
                semantic_requested=os.getenv("SEMANTIC") == "1",
                calendar=os.getenv("CALENDAR", "preview"))


@app.post("/search")
def search(request: Search):
    try:
        return workflow.run_search(request)
    except httpx.HTTPError as exc:
        raise HTTPException(502, "Event feed unavailable. Try demo mode.") from exc
    except ImportError as exc:
        raise HTTPException(503, "Check optional packages in your venv.") from exc


@app.post("/approve")
def approve(decision: Decision):
    return workflow.run_decision(decision)
