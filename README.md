# AI DevOps Commander

> Agentic RAG-Based DevOps Automation Platform

An AI DevOps Engineer that clones and understands a GitHub repository,
scores its DevOps maturity, answers questions grounded in the actual
code, and generates (and can auto-PR) Dockerfiles, CI/CD workflows, and
Infrastructure-as-Code — powered by RAG, LangGraph multi-agent
orchestration, and Google Gemini.

## Status

✅ All 16 milestones complete, including the two signature features
(DevOps Readiness Score, Auto-PR) added beyond the original scope. See
`docs/architecture-decisions.md` for why those were prioritized.

## Architecture

```
Streamlit Dashboard (frontend/)
        │  HTTP
        ▼
FastAPI Backend (backend/)
        │
        ├── api/            thin HTTP routes — validate → call service → shape response
        ├── services/       business logic (cloning, scanning, RAG, agents, git writes)
        ├── agents/         LangGraph master router + per-intent nodes
        ├── rag/            embedding, chunking, vector storage, LLM generation
        ├── prompts/        every prompt template, kept as data
        ├── models/         Pydantic request/response schemas
        └── config/         typed settings, single source of truth
        │
        ▼
ChromaDB (vector store)  +  SQLite (conversation history)  +  Gemini API
```

**Request flow for a chat question** (`POST /agents/{repo}/route`):
`classify intent → dispatch to agent node → (retrieve chunks via ChromaDB if needed) → build prompt → Gemini → optionally persist to SQLite`

## Feature map

| Capability | Endpoint(s) | Milestone |
|---|---|---|
| Clone & list repos | `POST /repository/clone`, `GET /repository/list` | 2 |
| File scanning & stats | `GET /repository/{repo}/scan` | 3 |
| **DevOps Readiness Score** | `GET /repository/{repo}/readiness` | 3.5 |
| RAG indexing & search | `POST /rag/{repo}/index`, `/query` | 4 |
| Gemini Q&A | `POST /rag/{repo}/ask` | 5 |
| Unified chat router | `POST /agents/{repo}/route` | 6-11 |
| Repository Agent (summarize/architecture/function/general) | via router | 7 |
| Docker Agent + **Auto-PR** | `POST /docker/{repo}/generate`, `/pr` | 8 |
| CI/CD Agent + Auto-PR | `POST /cicd/{repo}/generate`, `/pr` | 9 |
| Infrastructure Agent (recommend + generate) + Auto-PR | `GET /infra/{repo}/recommend`, `POST /infra/{repo}/generate`, `/pr` | 10 |
| Log Analysis Agent | `POST /logs/analyze` | 11 |
| Streamlit Dashboard | `frontend/` | 12 |
| Conversation history / memory | `POST /conversations`, etc. | 13 |

## Setup

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and set at minimum `GEMINI_API_KEY` (get one at
https://aistudio.google.com/apikey). `GITHUB_TOKEN` is only needed for
the auto-PR features — see below.

Then run both processes (in separate terminals):

```bash
# Terminal 1 — backend
cd backend
uvicorn main:app --reload

# Terminal 2 — frontend
cd frontend
streamlit run Home.py
```

Visit `http://localhost:8000/docs` for interactive API documentation, or
`http://localhost:8501` for the Streamlit dashboard.

## Running the test suite

```bash
pip install -r requirements-dev.txt
cd backend
pytest
```

See `docs/testing.md` for what is and isn't covered by automated tests,
and why.

## Usage guide

**Via the dashboard:** clone a repo in the sidebar, review its Readiness
Score on the Home page, ask questions on the Chat page, preview/PR
Docker+CI+Infra artifacts on the Artifacts page, and paste failing logs
on the Logs page.

**Via the API directly**, e.g. to ask a question:

```bash
curl -X POST http://localhost:8000/repository/clone \
  -H "Content-Type: application/json" \
  -d '{"repo_url": "https://github.com/your-username/your-repo"}'

curl -X POST http://localhost:8000/rag/your-repo/index

curl -X POST http://localhost:8000/agents/your-repo/route \
  -H "Content-Type: application/json" \
  -d '{"question": "explain the project architecture"}'
```

Full endpoint reference: `docs/api-reference.md`.

## Auto-PR: what you need to know before using it

`POST /docker/{repo}/pr`, `/cicd/{repo}/pr`, and `/infra/{repo}/pr` push
a branch and open a real pull request on GitHub. This **only works on
repos you have write access to** — your own repos, or forks. Pushing to
a repo you don't own will fail with a clear permission error (that's
GitHub's permission model, not a bug here). Requires `GITHUB_TOKEN` with
`repo` scope, set in `.env`.

## Known limitations (documented honestly, not hidden)

- **Readiness Score is heuristic.** It detects file *presence*, not
  intent — a template repo shipping a placeholder `.env` is flagged the
  same as a real secret leak.
- **Intent classification is keyword-based**, not LLM-based, for cost
  and testability reasons. Ambiguous phrasing can occasionally
  misclassify (see `agents/intent_classifier.py` for the priority
  ordering this was tuned against).
- **Log type detection is intentionally not classified** — one prompt
  handles Docker/CI/K8s/build logs alike, relying on Gemini's own
  inference rather than a brittle keyword layer.
- **SQLite, not Postgres**, for conversation history — appropriate for
  single-user/embedded scale, not a multi-writer production deployment.

## Future improvements

- LLM-based intent classification as an opt-in upgrade path for the router
- Multi-repo/microservices-aware RAG (cross-repo dependency understanding)
- Live log streaming from running containers/clusters
- Code citations with exact file:line references in RAG answers

## Tech stack

Python · FastAPI · LangChain · LangGraph · Google Gemini · Sentence
Transformers · ChromaDB · SQLite · GitPython · Streamlit

## Notes

- **First RAG index call downloads a model.** The embedding model
  (`sentence-transformers/all-MiniLM-L6-v2`, ~80MB) downloads from Hugging
  Face automatically the first time you call `POST /rag/{repo}/index` or
  `/query`. Requires internet access to `huggingface.co`; cached locally
  after that, so it only happens once.
