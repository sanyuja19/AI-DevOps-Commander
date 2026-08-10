"""
backend/agents/nodes/log_agent.py

Wraps the Log Analysis Agent for the router. When routed through chat,
state["question"] IS the pasted log text (the classifier already
recognized it as a log-analysis question via keywords like "crash",
"stack trace", etc.) — repo_name is passed as optional grounding context.
"""

from agents.state import AgentState
from services.log_agent_service import analyze_logs


def log_agent_node(state: AgentState) -> dict:
    result = analyze_logs(state["question"], repo_name=state.get("repo_name"))

    answer = result["analysis"]
    if result["truncated"]:
        answer = f"[Note: the provided log was truncated to the most recent portion]\n\n{answer}"

    return {"answer": answer, "sources": [], "sub_intent": None, "implemented": True}
