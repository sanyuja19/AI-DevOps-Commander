"""
backend/prompts/cicd_prompt.py

Prompt for the CI/CD Agent (Milestone 9). Generates a single GitHub
Actions workflow file grounded in the repo's actual dependency manifest.
"""

from langchain_core.prompts import ChatPromptTemplate

CICD_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You are an AI DevOps Engineer generating a GitHub Actions CI workflow "
     "for a real repository. Base it on the actual dependency manifest "
     "content provided — infer the correct install and test commands for "
     "this stack (e.g. pip install + pytest for Python, npm ci + npm test "
     "for Node.js) rather than guessing generically.\n\n"
     "Requirements:\n"
     "- Trigger on push and pull_request to the main branch\n"
     "- Use an appropriate, pinned action version for checkout and "
     "language/runtime setup (e.g. actions/checkout@v4)\n"
     "- Cache dependencies where the ecosystem supports it, to keep runs fast\n"
     "- Install dependencies, then run the test suite\n"
     "- If a lint/format command is evident from the manifest, include it "
     "as a separate step before tests\n\n"
     "OUTPUT FORMAT (critical — follow exactly):\n"
     "Output ONLY the raw YAML content for .github/workflows/ci.yml. Do "
     "NOT wrap it in markdown code fences (no ```). Do not include any "
     "explanation or commentary before or after the YAML."),
    ("human",
     "Repository: {repo_name}\n"
     "Detected stack: {stack}\n\n"
     "Dependency manifest ({manifest_file}):\n{manifest_content}\n\n"
     "README excerpt:\n{readme_excerpt}"),
])
