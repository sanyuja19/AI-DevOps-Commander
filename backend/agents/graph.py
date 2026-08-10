"""
backend/agents/graph.py

Builds the master router: a LangGraph StateGraph that classifies intent
and dispatches to the matching agent node.

Graph shape (complete as of Milestone 11 — all five intents have real agents):

    START -> classify -> [conditional edge on state["intent"]]
                              |-> repository_agent -> END   (repository_qa)
                              |-> docker_agent      -> END   (docker)
                              |-> cicd_agent        -> END   (cicd)
                              |-> infra_agent       -> END   (infrastructure)
                              |-> log_agent         -> END   (logs)
                              |-> not_implemented    -> END   (fallback for any
                                                                 genuinely unrecognized
                                                                 intent — shouldn't
                                                                 normally be reached,
                                                                 since classify_intent
                                                                 always returns one of
                                                                 the five known intents)

Each real agent node calls a *generation/preview* function only — never
an auto-PR function. Opening a real GitHub PR stays an explicit action
via each agent's dedicated /pr endpoint, never something triggered
implicitly by a chat question.
"""

from langgraph.graph import StateGraph, START, END

from agents.state import AgentState
from agents.nodes.classify import classify_node
from agents.nodes.repository_agent import repository_agent_node
from agents.nodes.docker_agent import docker_agent_node
from agents.nodes.cicd_agent import cicd_agent_node
from agents.nodes.infra_agent import infra_agent_node
from agents.nodes.log_agent import log_agent_node
from agents.nodes.not_implemented import not_implemented_node

_INTENT_TO_NODE = {
    "repository_qa": "repository_agent",
    "docker": "docker_agent",
    "cicd": "cicd_agent",
    "infrastructure": "infra_agent",
    "logs": "log_agent",
}


def _route_by_intent(state: AgentState) -> str:
    """Conditional edge function: reads state, returns the next node's name."""
    return _INTENT_TO_NODE.get(state["intent"], "not_implemented")


def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("classify", classify_node)
    graph.add_node("repository_agent", repository_agent_node)
    graph.add_node("docker_agent", docker_agent_node)
    graph.add_node("cicd_agent", cicd_agent_node)
    graph.add_node("infra_agent", infra_agent_node)
    graph.add_node("log_agent", log_agent_node)
    graph.add_node("not_implemented", not_implemented_node)

    graph.add_edge(START, "classify")
    graph.add_conditional_edges(
        "classify",
        _route_by_intent,
        {
            "repository_agent": "repository_agent",
            "docker_agent": "docker_agent",
            "cicd_agent": "cicd_agent",
            "infra_agent": "infra_agent",
            "log_agent": "log_agent",
            "not_implemented": "not_implemented",
        },
    )
    graph.add_edge("repository_agent", END)
    graph.add_edge("docker_agent", END)
    graph.add_edge("cicd_agent", END)
    graph.add_edge("infra_agent", END)
    graph.add_edge("log_agent", END)
    graph.add_edge("not_implemented", END)

    return graph.compile()


# Compiled once at import time — compiling is relatively cheap and the
# graph structure never changes at runtime, so no need to rebuild it
# per-request (unlike the Gemini client / embedding model, which we
# lazy-load because *those* carry real cost or need credentials).
compiled_graph = build_graph()


def run_router(repo_name: str, question: str, top_k: int = 5, session_id: str | None = None) -> AgentState:
    """Entry point the API layer calls. Runs the full graph once."""
    initial_state: AgentState = {
        "repo_name": repo_name,
        "question": question,
        "top_k": top_k,
        "session_id": session_id,
    }
    return compiled_graph.invoke(initial_state)
