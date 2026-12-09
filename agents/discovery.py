"""A bounded tool call. Only the requested city and one tool are allowed."""
import os
import httpx
from tools import feed


def choose(city):
    if os.getenv("USE_OLLAMA") != "1":
        # if env. variable is not set as 1, we use the city directly without calling an LLM
        return "direct", city
    tool = {
        "type": "function",
        "function": {
            "name": "find_events",
            "description": "Retrieve events in a UK city",
            "parameters": {
                "type": "object",
                "required": ["city"],
                "properties": {
                    "city": {
                        "type": "string"
                        }
                    }
            }
        }
    }
    payload = {
        "model": os.getenv("MODEL", "qwen3.5:4b"),
        "stream": False, "think": False, "tools": [tool],
        "options": {"temperature": 0, "num_predict": 128},
        "messages": [
            {"role": "system", "content": "Call find_events for the exact city."},
            {"role": "user", "content": city}
            ]
        }
    try:
        response = httpx.post("http://127.0.0.1:11434/api/chat", json=payload, timeout=90) # To communicate with the Ollama server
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
# "direct_fallback": If Ollama fails, uses the original city directly. i.e. choose("London")


def discovery_agent(state):
    route, city = choose(state["request"].location.city) # extract city
    source, events = feed.discover(city)    # retrieve events in that city 
    return {"source": source, "events": events, "found": len(events), "route": route}


"""
Its responsibility is to take a city from the user's search request,
decide how to obtain that city for the search tool,
retrieve events in that city, and pass the results to the next agent.

The code supports two modes:
1. Direct mode: Uses the city directly without calling an LLM. (USE_OLLAMA != 1)

2. Ollama mode: Asks a locally running LLM to make a tool call, but only allows one specific tool and one specific city. (USE_OLLAMA == 1)

"""