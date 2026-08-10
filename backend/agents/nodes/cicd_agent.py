"""
backend/agents/nodes/cicd_agent.py

Wraps the CI/CD Agent's generation (preview) function for the router.
Same non-destructive principle as docker_agent.py: no auto-PR from chat.
"""

from agents.state import AgentState
from services.cicd_agent_service import generate_cicd_workflow


def cicd_agent_node(state: AgentState) -> dict:
    result = generate_cicd_workflow(state["repo_name"])

    answer = (
        f"Detected stack: {result['stack']}\n\n"
        f"Generated GitHub Actions workflow (.github/workflows/ci.yml):\n\n"
        f"{result['workflow_yaml']}\n\n"
        f"This is a preview only. To commit this file and open a pull "
        f"request automatically, call POST /cicd/{state['repo_name']}/pr."
    )

    return {"answer": answer, "sources": [], "sub_intent": None, "implemented": True}
