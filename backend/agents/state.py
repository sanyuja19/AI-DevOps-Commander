"""
backend/agents/state.py

The shared state object every node in the graph reads from and writes to.
This is what "shared memory" means at this milestone: a structured object
passed through one graph execution — NOT persistent memory across separate
HTTP requests (that's Milestone 13, Conversation History).

Using TypedDict (not a Pydantic BaseModel) because that's what LangGraph's
StateGraph expects natively for node input/output typing.
"""

from typing import TypedDict, Literal, Optional

# The set of intents the router currently knows about. As Milestones 8-11
# add real agents, their intent names get added here and a real node
# replaces the "not implemented" fallback for them.
Intent = Literal["repository_qa", "docker", "cicd", "infrastructure", "logs", "unknown"]


class AgentState(TypedDict, total=False):
    # ---- input ----
    repo_name: str
    question: str
    top_k: int
    session_id: Optional[str]  # Milestone 13: if set, enables conversation memory

    # ---- set by classify_intent node ----
    intent: Intent

    # ---- set by whichever handler node runs ----
    answer: Optional[str]
    sources: Optional[list[str]]
    sub_intent: Optional[str]  # only set by repository_agent_node (Milestone 7)
    implemented: bool
