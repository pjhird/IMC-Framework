# IMC-Framework

## Projects
- `nil-pipeline/` — NIL outreach pipeline for a sports agency (athlete–brand
  matching, scoring, pitch drafting, human review gate). Read
  `nil-pipeline/CLAUDE.md` before working on it; its "Build order" section
  is the roadmap and what to build next.

## Working on nil-pipeline
- Run tests from the repo root: `pytest nil-pipeline` (or `pytest` inside it).
- Offline demo: `python nil-pipeline/run.py` (no API key needed).
- Keep the human review gate: nothing is ever sent without approval.
- When a build-order phase is finished, mark it ✅ in `nil-pipeline/CLAUDE.md`
  and note any new commands or files there.
- Add tests for new behaviour; every change should leave `pytest` green.
