"""Main agent. The graph coordinates the four search specialists."""
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from models import Search
from agents import discovery, search, approval


class State(TypedDict, total=False):
    request: Search
    events: list
    route: str
    source: str
    found: int
    matched: int
    options: list
    model: str
    result: dict


graph = StateGraph(State)
previous = START
for node in (discovery.discovery_agent, search.preference_agent,
             search.feasibility_agent, search.ranking_agent, search.save_search):
    graph.add_node(node.__name__, node)
    graph.add_edge(previous, node.__name__)
    previous = node.__name__
graph.add_edge(previous, END)
pipeline = graph.compile()


def run_search(request):
    if not request.use_user_pref_info:
        request = request.model_copy(update={"user_pref_info": None})
    return pipeline.invoke({"request": request})["result"]


def run_decision(decision):
    selection = approval.booking_agent(decision)
    if selection["status"] == "approved":
        return approval.confirmation_agent(decision, selection)
    return selection
