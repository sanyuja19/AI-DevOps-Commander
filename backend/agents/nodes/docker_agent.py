"""
backend/agents/nodes/docker_agent.py

Wraps the Docker Agent's generation (preview) function for the router.
Deliberately does NOT call open_docker_pr() — opening a real GitHub PR is
an explicit action via POST /docker/{repo}/pr, never something a chat
question should trigger implicitly.
"""

from agents.state import AgentState
from services.docker_agent_service import generate_docker_artifacts


def docker_agent_node(state: AgentState) -> dict:
    result = generate_docker_artifacts(state["repo_name"])

    answer = f"Detected stack: {result['stack']}\n\nGenerated Dockerfile:\n\n{result['dockerfile']}"
    if result["docker_compose"]:
        answer += f"\n\nGenerated docker-compose.yml:\n\n{result['docker_compose']}"
    answer += (
        f"\n\nThis is a preview only. To commit these files and open a pull "
        f"request automatically, call POST /docker/{state['repo_name']}/pr."
    )

    return {"answer": answer, "sources": [], "sub_intent": None, "implemented": True}
