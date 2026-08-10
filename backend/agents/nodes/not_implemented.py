"""
backend/agents/nodes/not_implemented.py

Pure safety-net fallback (Milestone 11 completed the full agent roster —
every intent classify_intent can return now has a real agent). This node
should not normally be reached; it exists so an unrecognized intent fails
into an honest message instead of a crash if the classifier's possible
outputs and this routing map ever drift out of sync.
"""

from agents.state import AgentState


def not_implemented_node(state: AgentState) -> dict:
    intent = state["intent"]
    return {
        "answer": (
            f"Something went wrong routing this question — classified as "
            f"'{intent}', which doesn't have a matching agent. This shouldn't "
            f"normally happen; try rephrasing, or ask a general repository question."
        ),
        "sources": [],
        "sub_intent": None,
        "implemented": False,
    }
