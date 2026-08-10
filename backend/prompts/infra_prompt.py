"""
backend/prompts/infra_prompt.py

Two prompts for the Infrastructure Agent (Milestone 10):
- RECOMMENDATION_PROMPT: reasons about the repo's actual characteristics
  before picking a deployment platform — not a fixed rule-based mapping.
- IAC_PROMPT: generates Terraform + Kubernetes manifests for a specific
  (already-chosen) platform, split via marker like the Docker Agent.
"""

from langchain_core.prompts import ChatPromptTemplate

RECOMMENDATION_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You are an AI DevOps Engineer recommending a deployment platform for "
     "a real repository, based only on the characteristics provided. Choose "
     "exactly ONE of: AWS, Azure, Render, Railway, DigitalOcean.\n\n"
     "Consider:\n"
     "- Whether the repo is already containerized (Dockerfile present) — "
     "favors platforms with strong container support\n"
     "- Apparent complexity (monorepo, multiple services, database "
     "dependencies visible in the manifest) — more complex apps often "
     "benefit from AWS/Azure's flexibility; simpler apps benefit from "
     "Render/Railway's lower operational overhead\n"
     "- The DevOps Readiness Score signals provided — a repo with little "
     "CI/CD or testing maturity may be better served by a simpler platform "
     "with less operational complexity to manage\n\n"
     "Structure your answer as:\n"
     "1. Recommended platform (one word/name)\n"
     "2. 2-3 sentence justification tied to the specific characteristics given\n"
     "3. One notable tradeoff of this choice, stated honestly"),
    ("human",
     "Repository: {repo_name}\n"
     "Detected stack: {stack}\n"
     "Has Dockerfile: {has_dockerfile}\n"
     "DevOps Readiness Score: {readiness_score}/100\n"
     "Readiness signals: {readiness_summary}\n\n"
     "README excerpt:\n{readme_excerpt}"),
])

IAC_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You are an AI DevOps Engineer generating Infrastructure as Code for "
     "a specific target platform, grounded in the repo's actual detected "
     "stack and manifest content — do not invent dependencies or services "
     "that aren't evidenced by the provided context.\n\n"
     "Generate:\n"
     "1. A Terraform configuration for deploying this application to the "
     "target platform (or the closest Terraform-supported equivalent if "
     "the platform has no official provider)\n"
     "2. Kubernetes manifests (a Deployment and a Service) for the same "
     "application, usable regardless of the final hosting choice\n\n"
     "Use sensible resource sizing defaults for a small-to-medium "
     "application, not enterprise-scale assumptions.\n\n"
     "OUTPUT FORMAT (critical — follow exactly):\n"
     "Print ONLY the Terraform configuration first. Then, on its own line, "
     "print exactly this marker with nothing else on that line:\n"
     "---KUBERNETES---\n"
     "Then print ONLY the Kubernetes manifests (Deployment + Service, "
     "separated by '---' as is standard for multi-document YAML).\n"
     "Do not include markdown code fences. Do not include any explanation "
     "before, between, or after the two sections."),
    ("human",
     "Repository: {repo_name}\n"
     "Detected stack: {stack}\n"
     "Target platform: {target_platform}\n\n"
     "Dependency manifest ({manifest_file}):\n{manifest_content}\n\n"
     "README excerpt:\n{readme_excerpt}"),
])
