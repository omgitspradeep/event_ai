"""A bounded tool call. Only the requested city and one tool are allowed."""
import os
import httpx
from tools import feed


def choose(city):
    if os.getenv("USE_OLLAMA") != "1":
        return "direct", city
    tool = {"type": "function", "function": {
        "name": "find_events", "description": "Retrieve events in a UK city",
        "parameters": {"type": "object", "required": ["city"],
                       "properties": {"city": {"type": "string"}}}}}
    payload = {
        "model": os.getenv("MODEL", "qwen3.5:4b"),
        "stream": False, "think": False, "tools": [tool],
        "options": {"temperature": 0, "num_predict": 128},
        "messages": [
            {"role": "system", "content": "Call find_events for the exact city."},
            {"role": "user", "content": city}]}
    try:
        response = httpx.post("http://127.0.0.1:11434/api/chat",
                              json=payload, timeout=90)
        response.raise_for_status()
        calls = response.json()["message"]["tool_calls"]
        if len(calls) == 1:
            call = calls[0]["function"]
            args = call["arguments"]
            if call["name"] == "find_events" and args == {"city": city}:
                return "ollama_tool_call", args["city"]
    except (httpx.HTTPError, ValueError, KeyError, TypeError, IndexError):
        pass
    return "direct_fallback", city


def discovery_agent(state):
    route, city = choose(state["request"].location.city)
    source, events = feed.discover(city)
    return {"source": source, "events": events, "found": len(events),
            "route": route}
