# NIL Outreach Pipeline

Multi-agent pipeline for a sports agency: find brands that fit each client
athlete, score the matches, draft personalized NIL pitches, and hold every
pitch for human approval before anything is sent.

## Commands
- `pip install -r requirements.txt`
- `python run.py` — offline run (no API key needed), writes `output/review_queue.json`
- `python run.py --llm` — uses Claude for fit scoring and pitch writing (needs `ANTHROPIC_API_KEY` in `.env`)
- `pytest` — run tests

## Layout
- `data/` — sample athletes.csv and brands.csv (Phase 1 inputs)
- `pipeline/models.py` — Pydantic models (Athlete, Brand, ScoredPair, Pitch) and CSV loaders
- `pipeline/scoring.py` — hard filters + weighted 0–100 score
- `pipeline/agents.py` — LLM agents: fit rater, pitch writer, response classifier (offline fallbacks included)
- `pipeline/graph.py` — LangGraph outbound loop with `interrupt_before=["review"]`
- `run.py` — Phase 1 CLI runner
- `docs/architecture.md` — full design: stages, scoring logic, architecture, build order

## Scoring
Weights: overlap .35, engagement .20, fit .15, likelihood .15, value .15.
Hard filters run first: competitor conflicts, prohibited categories
(alcohol, gambling, cannabis, tobacco, adult), contacted in last 90 days.
Weights are placeholders until outcome data exists; then fit a logistic
regression on logged outcomes.

## Rules
- Nothing is ever sent without human approval. Keep the review gate.
- Every agent returns a typed Pydantic model; fail loudly on bad output.
- Outreach is idempotent, keyed by (athlete_id, brand_id, week).
- Use the fast model for classification, the strong model for fit + writing.
- NIL rules vary by state and school; prohibited categories must be configurable.

## Build order
1. ✅ Scoring + drafting from CSV (this repo today)
2. Review UI (Retool or small React app) reading the queue
3. Sending via Gmail/Outlook + CRM logging (HubSpot)
4. Postgres state store + LangGraph checkpointer
5. Inbound loop: email webhook → classifier → follow-up or contract summary
6. Automated data collection (Phyllo/Modash, brand research agent)
7. Observability (Langfuse/LangSmith) and learned weights
