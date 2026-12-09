"""Each node accepts shared state and returns just its changes."""
from tools import matching, checks, rank, advice
import storage


def preference_agent(state):
    events = matching.match(state["request"], state["events"])
    return {"events": events, "matched": len(events)}


def feasibility_agent(state):
    events = checks.feasible(state["request"], state["events"])
    return {"events": events}


def ranking_agent(state):
    options = rank.rank(state["events"])
    model = advice.explain(state["request"], options)
    return {"options": options, "model": model}


def save_search(state):
    req = state["request"]
    live = state["source"] == "live"
    result = dict(
        source="Jazz Live UK" if live else "Fictional demo",
        source_url="https://clubgre2jazz.com/uk/whats-on/" if live else None,
        discovery_route=state["route"], city=req.location.city,
        budget=req.budget.model_dump(),
        history_included=req.user_pref_info is not None,
        candidates_checked=state["found"], matched=state["matched"],
        feasible=len(state["events"]), model=state["model"],
        options=state["options"])
    return {"result": storage.save(result)}
