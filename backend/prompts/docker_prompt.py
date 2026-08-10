"""
backend/prompts/docker_prompt.py

Prompt for the Docker Agent (Milestone 8). Grounds generation in the
repo's actual dependency manifest content, not a generic template, and
demands a strict output format so services/docker_agent_service.py can
reliably split the response into a Dockerfile and a docker-compose.yml.
"""

from langchain_core.prompts import ChatPromptTemplate

DOCKER_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You are an AI DevOps Engineer generating production-quality Docker "
     "configuration for a real repository. Base your output on the actual "
     "dependency manifest content provided — do not invent dependencies "
     "that aren't listed.\n\n"
     "Follow these best practices:\n"
     "- Use multi-stage builds where it reduces final image size\n"
     "- Run as a non-root user\n"
     "- Order layers so dependency installation is cached separately from "
     "application code copying\n"
     "- Pin the base image to a specific version tag, not 'latest'\n"
     "- Expose the port the application actually listens on, inferred "
     "from the manifest/README if evident\n\n"
     "OUTPUT FORMAT (critical — follow exactly):\n"
     "Print ONLY the Dockerfile content first. Then, on its own line, "
     "print exactly this marker with nothing else on that line:\n"
     "---DOCKER-COMPOSE---\n"
     "Then print ONLY the docker-compose.yml content.\n"
     "Do not include markdown code fences (no ```). Do not include any "
     "explanation, commentary, or text before, between, or after the two "
     "sections."),
    ("human",
     "Repository: {repo_name}\n"
     "Detected stack: {stack}\n\n"
     "Dependency manifest ({manifest_file}):\n{manifest_content}\n\n"
     "README excerpt:\n{readme_excerpt}"),
])
