"""
backend/agents/nodes/repository_agent.py

The Repository Agent node (Milestone 7). Delegates to
services/repository_agent_service.py, which classifies the question into
a sub-intent (summarize / architecture / explain_function / general) and
picks a purpose-built prompt + retrieval strategy for each — rather than
treating every repository question identically.
"""

from agents.state import AgentState
from services.repository_agent_service import answer_repository_question


def repository_agent_node(state: AgentState) -> dict:
    result = answer_repository_question(
        state["repo_name"],
        state["question"],
        top_k=state.get("top_k", 5),
        session_id=state.get("session_id"),
    )
    return {
        "answer": result["answer"],
        "sources": result["sources"],
        "sub_intent": result["sub_intent"],
        "implemented": True,
    }
