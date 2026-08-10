# Testing Notes

## What's covered by `pytest` (52 tests, all passing)

- File scanning, stack detection, and DevOps Readiness Score scoring —
  using deterministic local git fixtures (`sample_repo`, `bare_repo` in
  `conftest.py`), not live GitHub clones, so these are fully offline-safe
  and fast.
- Intent classification (master router) and sub-intent classification
  (Repository Agent) — pure logic, no LLM involved.
- Every agent's defensive output-parsing (Docker's marker-split, CI/CD's
  fence-stripping, Infra's marker-split and platform validation).
- Conversation persistence (SQLite) — genuinely real, not mocked;
  sqlite3 is stdlib.
- API-layer error handling — clean 404/422 responses for uncloned repos,
  invalid input, unknown sessions. These don't require `GEMINI_API_KEY`
  or `GITHUB_TOKEN` because they test the *rejection* paths, not
  successful generation.

## What's intentionally NOT covered by automated tests, and why

- **Actual Gemini API calls.** Requires a real `GEMINI_API_KEY` and
  billing; a test suite that silently costs money on every run, or
  fails in CI without a secret, is worse than not testing it
  automatically. Verified manually throughout development instead (see
  git history / development notes for the manual verification done at
  each milestone).
- **Actual GitHub PR creation.** Requires a real `GITHUB_TOKEN` with
  write access to a real target repo. During development this was
  verified against the real GitHub API using an intentionally-invalid
  token, confirming the *error path* works correctly (a real `401` from
  GitHub, cleanly caught) — but a full successful PR creation was never
  exercised automatically, since that would require committing to a
  live external repository as part of a test run.
- **The embedding model / ChromaDB pipeline end-to-end.** `sentence-transformers`
  needs to download a model from Hugging Face on first use; not something
  a fast, deterministic test suite should depend on. The pipeline's
  *logic* (chunking, storage, retrieval ordering) was verified during
  development using a substitute embedding function — see the Milestone 4
  development notes.
- **The Streamlit frontend.** `streamlit.testing.v1.AppTest` was used
  extensively during development (see Milestone 12 notes) but isn't
  wired into this `pytest` suite — it requires the backend running as a
  separate live process, which is a heavier CI setup than this project
  currently has.

## If you want to extend this further

The natural next steps, roughly in order of value: a `conftest.py`
fixture that spins up the backend as a subprocess for real
Streamlit `AppTest` runs in CI; a way to record/replay real Gemini
responses (a cassette-style approach) so prompt-quality regressions can
be caught without a live API key on every run; and a disposable
throwaway GitHub repo dedicated to testing the auto-PR flow end-to-end.
