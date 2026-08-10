"""
backend/agents/nodes/classify.py

The graph's entry node. Reads state["question"], writes state["intent"].
Every node function has the same shape: takes the current state, returns
a dict of the fields it's updating — LangGraph merges that back in.
"""

from agents.state import AgentState
from agents.intent_classifier import classify_intent


def classify_node(state: AgentState) -> dict:
    intent = classify_intent(state["question"])
    return {"intent": intent}
