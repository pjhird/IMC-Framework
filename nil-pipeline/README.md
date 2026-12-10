# NIL Outreach Pipeline

Starter project for an AI-driven NIL/endorsement outreach workflow for a sports agency.

## Quick start
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py          # offline demo, no API key needed
pytest
```
Review the drafted pitches: `python review_server.py`, then open http://127.0.0.1:8765.
Approving only marks a pitch approved; nothing is sent from the review UI.

To use Claude for fit scoring and pitch writing: `cp .env.example .env`, add your key, then `python run.py --llm`.

Open this folder in Claude Code (`claude` in this directory) — `CLAUDE.md` gives it the full context.
See `docs/architecture.md` for the full design.
