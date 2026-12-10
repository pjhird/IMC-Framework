# Architecture: NIL / Endorsement Outreach Pipeline

## Stages
1. **Athlete profiling (weekly):** pull social stats, audience demographics, highlights, press. Store structured profile.
2. **Brand discovery:** research agent finds brands whose audience overlaps the athlete's; checks sponsorship activity and conflicts.
3. **Fit scoring:** rank each brand-athlete pair; drop low scores; attach rationale.
4. **Outreach drafting:** personalized pitch citing real numbers + concrete deliverables; one-page media kit per athlete.
5. **Human review gate:** approve / edit / reject. Nothing sends without sign-off.
6. **Send and track:** send via Gmail/Outlook, classify replies, log to CRM, auto-draft follow-ups after 5–7 days.
7. **Deal handoff:** contract agent summarizes terms, flags risky clauses, builds deliverables calendar.

## Scoring
| Component | Weight | How |
|---|---|---|
| Audience overlap | 35% | 1 − mean gap between demographic share vectors, scaled so a 0.4 gap scores 0 |
| Engagement quality | 20% | engagement rate vs follower-tier benchmark |
| Values / brand fit | 15% | LLM 1–5 rubric with written reasoning |
| Deal likelihood | 15% | recent athlete deals, local proximity, shared interests |
| Estimated value | 15% | projected deal size vs target |

Hard filters before scoring: sponsor conflicts, prohibited categories (configurable by state and school in `config/nil_rules.json`), contacted in last 90 days.
Guardrails: show fit reasoning in the review queue; cap pitches per brand across the roster.
Improvement: log outcomes, fit logistic regression after a few hundred attempts.

## Components
- **Orchestrator:** LangGraph (durable state, branching, human-in-the-loop interrupts). Alternatives: n8n, Temporal.
- **State store:** Postgres (athletes, brands, pairs, scores, drafts, outreach status).
- **Agents:** Profiler, Brand Researcher, Scorer, Writer, Response Classifier, Contract Summarizer.
- **Tools:** social data API, web search, CRM, email, doc storage — via MCP or function calls.
- **Approval UI:** Retool or small React app.

## Two loops
- **Outbound (weekly cron):** profile → discover → score → draft → pause for review → send.
- **Inbound (event-driven):** email webhook → classifier → CRM update → follow-up draft (back to review) or contract summarizer.

## Design choices
- Structured outputs (Pydantic) everywhere.
- Idempotency key: (athlete, brand, week).
- Observability: LangSmith or Langfuse per node (prompts, tool calls, cost, latency).
- Cost: small model for classification/filtering, strong model for reasoning/writing.
- Audit trail: who approved what, when.
