# API Reference

Base URL: `http://localhost:8000` (default). Interactive docs with live
try-it-out: `http://localhost:8000/docs`.

## System

| Method | Path | Description |
|---|---|---|
| GET | `/` | Liveness/info |
| GET | `/health` | Health check (Docker/K8s probe convention) |
| GET | `/repository-path` | Confirms data directories exist |

## Repository (`/repository`)

| Method | Path | Body/Params | Description |
|---|---|---|---|
| POST | `/repository/clone` | `{"repo_url": str}` | Clone a public GitHub repo. Idempotent. |
| GET | `/repository/list` | — | List cloned repos |
| GET | `/repository/{repo}/scan` | — | File tree stats, language breakdown |
| GET | `/repository/{repo}/readiness` | — | DevOps Readiness Score (0-100) + checklist |

## RAG (`/rag`)

| Method | Path | Body | Description |
|---|---|---|---|
| POST | `/rag/{repo}/index` | — | Embed and store the repo's files in ChromaDB |
| POST | `/rag/{repo}/query` | `{"query": str, "top_k": int}` | Raw semantic search, no LLM |
| POST | `/rag/{repo}/ask` | `{"question": str, "top_k": int}` | RAG Q&A via generic prompt |

## Agent Router (`/agents`)

| Method | Path | Body | Description |
|---|---|---|---|
| POST | `/agents/{repo}/route` | `{"question": str, "top_k": int, "session_id": str\|null}` | Classifies intent, dispatches to the matching agent (repository_qa / docker / cicd / infrastructure / logs). Pass `session_id` to persist and use conversation history. |

## Docker Agent (`/docker`)

| Method | Path | Params | Description |
|---|---|---|---|
| POST | `/docker/{repo}/generate` | — | Preview a generated Dockerfile + docker-compose.yml |
| POST | `/docker/{repo}/pr` | `?base_branch=` (optional) | Generate, commit, push, and open a real PR |

## CI/CD Agent (`/cicd`)

| Method | Path | Params | Description |
|---|---|---|---|
| POST | `/cicd/{repo}/generate` | — | Preview a generated GitHub Actions workflow |
| POST | `/cicd/{repo}/pr` | `?base_branch=` (optional) | Generate, commit, push, and open a real PR |

## Infrastructure Agent (`/infra`)

| Method | Path | Params | Description |
|---|---|---|---|
| GET | `/infra/{repo}/recommend` | — | Recommend a deployment platform, with reasoning |
| POST | `/infra/{repo}/generate` | `?target_platform=aws\|azure\|render\|railway\|digitalocean` | Preview Terraform + K8s manifests |
| POST | `/infra/{repo}/pr` | `?target_platform=...&base_branch=...` | Generate, commit, push, and open a real PR |

## Log Analysis Agent (`/logs`)

| Method | Path | Body | Description |
|---|---|---|---|
| POST | `/logs/analyze` | `{"log_text": str, "repo_name": str\|null}` | Structured diagnosis of pasted logs. `repo_name` is optional context. |

## Conversations (`/conversations`)

| Method | Path | Body/Params | Description |
|---|---|---|---|
| POST | `/conversations` | `{"repo_name": str\|null}` | Create a session |
| GET | `/conversations` | `?repo_name=` (optional) | List sessions |
| GET | `/conversations/{session_id}/messages` | — | Full message history |
| DELETE | `/conversations/{session_id}` | — | Delete a session and its messages |

## Common error shapes

Every error returns `{"detail": "human-readable message"}` with an
appropriate status code:

| Status | Meaning |
|---|---|
| 400 | Missing configuration (e.g. `GEMINI_API_KEY` not set) |
| 404 | Repo not cloned / not indexed / session not found |
| 422 | Unrecognized stack, invalid platform name |
| 502 | The external API call itself failed (Gemini, GitHub) |
| 503 | Embedding model unavailable (network/model load failure) |
