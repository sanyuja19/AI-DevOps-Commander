# Architecture Decision Log

## ADR-001: Signature Differentiators

**Date:** After Milestone 1, before starting Milestone 2
**Status:** Accepted, implemented (Milestones 3.5 and 8)

### Decision

Beyond the base blueprint (RAG repo chat + Docker/CI-CD/Infra generation),
this project adds two signature features:

1. **DevOps Readiness Score** (Milestone 3.5) — a heuristic scorecard
   (10 weighted checks, 100 points) run against the cloned repo,
   summarized into an actionable checklist. Placed right after the
   Repository Reader (Milestone 3) since it only needs file-tree data —
   no RAG or LLM-heavy pipeline required.

2. **Auto-PR** (Milestone 8, extended in 9 and 10) — the Docker, CI/CD,
   and Infrastructure Agents don't just return generated text; they can
   commit it to a new branch, push, and open a real GitHub Pull Request.

### Why

Together these tell one story: the app diagnoses a repo's DevOps
maturity, then actively fixes what's missing, rather than being a
chatbot that only answers questions about code.

### Consequences

- `services/github_service.py` split into a local-only tier
  (`create_branch_with_files` — no credentials, fully testable anywhere)
  and a network tier (`push_branch`, `open_pull_request` — needs
  `GITHUB_TOKEN` with write access to the target repo).
- Auto-PR only works on repos the user has write access to — their own
  repos or forks, not arbitrary public repos. This is a GitHub
  permission boundary, not a limitation of this code, and is documented
  in the README rather than left as a surprise.
- The router (Milestone 6) dispatches to each agent's *generation/preview*
  function only, never the auto-PR function — opening a real PR is kept
  an explicit action via each agent's dedicated `/pr` endpoint, never
  something a chat question triggers implicitly.

---

## ADR-002: Keyword-based intent classification, not LLM-based

**Date:** Milestone 6
**Status:** Accepted

### Decision

The master router's intent classifier (`agents/intent_classifier.py`)
and the Repository Agent's sub-intent classifier
(`agents/repository_subintent.py`) both use keyword matching, not an
LLM call.

### Why

- **Cost:** classification runs on every single request; an LLM call for
  this would multiply API cost for no accuracy benefit at this scale.
- **Testability:** keyword classification is fully testable without a
  `GEMINI_API_KEY` — genuinely important, since most of this project's
  automated test suite (see `docs/testing.md`) depends on not requiring
  live API credentials to run.
- **Latency:** instant, vs. a network round-trip per question.

### Known tradeoff

Keyword matching is less flexible than LLM-based classification for
ambiguous or unusually-phrased questions. One real ambiguity was found
and fixed during testing: a question mentioning both "docker" and "logs"
(e.g. "my docker logs show a crash") needed `logs` checked before
`docker` in the priority order, since the more specific debugging intent
should win. See `agents/intent_classifier.py`'s ordering comment.

If this rigidity becomes a real problem as more agents are added, the
fix is isolated to swapping the one classifier function — no other part
of the graph depends on how `state["intent"]` gets set, only that it
does.

---

## ADR-003: SQLite for conversation history, not Postgres

**Date:** Milestone 13
**Status:** Accepted

### Decision

Conversation persistence uses Python's stdlib `sqlite3`, not a new
external database dependency.

### Why

At this project's scale — single-user, embedded storage, no
concurrent-writer contention — SQLite is the right-sized choice.
Reaching for Postgres here would be solving a scaling problem this
project doesn't have, at the cost of a new external service dependency
and deployment complexity. It also meant the entire conversation
persistence layer could be tested with zero mocking — real database
writes, in every test run, with no network involved.

### Consequences

If this project ever needs multi-writer concurrent access (e.g. a
genuinely multi-user deployment), this is the component to revisit
first — `services/conversation_service.py`'s functions are the only
place that would need to change; nothing above the service layer
depends on SQLite specifically.
