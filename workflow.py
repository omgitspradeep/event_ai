"""Main agent. The graph coordinates the four search specialists."""
from typing import TypedDict #Defines the structure of the graph's state
from langgraph.graph import StateGraph, START, END  #Creates a LangGraph workflow, Represents the starting point & ending point of the workflow
from models import Search   # search request data model
from agents import discovery, search, approval # imports the agents that will be used in the workflow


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


# Creates a workflow graph where all agents share the datastructure defined in the State TypedDict. The graph defines the order of execution for the agents, starting with discovery and ending with save_search. Each agent can read from and write to the shared state, allowing them to build upon each other's work.

graph = StateGraph(State)
previous = START  # first agent to run is discovery and START represents the starting point of the workflow
for node in (discovery.discovery_agent,
             search.preference_agent,
             search.feasibility_agent, 
             search.ranking_agent, 
             search.save_search):
    graph.add_node(node.__name__, node)  # to register a function as a node
    graph.add_edge(previous, node.__name__) # adds connection between two nodes i.e defines the execution order
    previous = node.__name__

graph.add_edge(previous, END)
pipeline = graph.compile() # prepares the graph for execution, allowing it to be invoked with a state dictionary. The compiled graph can be run multiple times with different inputs, and it will execute the agents in the defined order, passing the state between them.

# Complete sequential graph: START -> discovery -> preference -> feasibility -> ranking -> save_search -> END



# Here,we check to include user pref. or not and then we use invoke() to send initial state to the graph, which will execute the agents in order and return the final state after all agents have run. The result of the workflow is extracted from the final state and returned to the caller.
def run_search(request):
    if not request.use_user_pref_info:
        request = request.model_copy(update={"user_pref_info": None})
    return pipeline.invoke({"request": request})["result"] # final graph state, which is a dictionary-like object.


"""
It handles the booking decision workflow. 
It first calls the booking_agent to evaluate the user's decision and determine if it is approved. 
If approved, it then calls the confirmation_agent to handle the confirmation process. 
The result of the booking decision workflow is returned to the caller.
"""
def run_decision(decision):
    selection = approval.booking_agent(decision)
    if selection["status"] == "approved":
        return approval.confirmation_agent(decision, selection)
    return selection





















""""
This code is a LangGraph-based multi-agent workflow. 
It coordinates multiple AI agents to process a search request, evaluate the results, 
rank available options, and potentially handle a booking decision.
LangGraph is responsible for coordinating the agents. The agents themselves contain the actual processing logic.

TypedDict -> Defines the structure of the graph's state

How data moves between agents and what happens when we call run_search() or run_decision()?


Our code creates two workflows:

1) Search workflow: Five agents execute one after another to find and rank suitable options.
        (request -> discovery -> preference -> feasibility -> ranking -> save_search)

2) Booking decision workflow: Two functions handle the user's booking decision and confirmation.

A state is a dictionary that holds the data being passed between agents. Each agent can read from and write to this state, allowing them to share information and build upon each other's work.

request -> Original search request
events -> Events or execution information
route -> Routing information
source -> Source of the search
found -> Number of options discovered
matched -> Number of matching options
options -> List of available options
model -> Model information
result -> Final search result



"""