"""
backend/agents/nodes/infra_agent.py

Wraps the Infrastructure Agent's recommendation function for the router.
Uses recommend_deployment_platform() rather than generate_infra_artifacts()
deliberately: a chat question ("should I deploy this to AWS or Render?")
doesn't specify a target platform, so recommendation is the natural
conversational response. Generating actual Terraform/K8s files for a
specific platform stays an explicit action via POST /infra/{repo}/generate.
"""

from agents.state import AgentState
from services.infra_agent_service import recommend_deployment_platform


def infra_agent_node(state: AgentState) -> dict:
    result = recommend_deployment_platform(state["repo_name"])

    answer = (
        f"Detected stack: {result['stack']} | DevOps Readiness Score: {result['readiness_score']}/100\n\n"
        f"{result['recommendation']}\n\n"
        f"To generate Terraform + Kubernetes manifests for a specific platform, "
        f"call POST /infra/{state['repo_name']}/generate?target_platform=<aws|azure|render|railway|digitalocean>."
    )

    return {"answer": answer, "sources": [], "sub_intent": None, "implemented": True}
