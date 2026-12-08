# Course Worksheet: Claude Code, MCP & Jira on AWS

Fill-in companion for the [course](./claude-code-mcp-jira-aws-course.md). Copy this file per run-through (for example `worksheet-2026-12.md`) and fill it in as you go.

---

## Module 1: Context Hygiene

| Field | Notes |
|---|---|
| Ticket key | |
| Read-only plan Claude proposed (summary) | |
| Changes you made to the plan | |
| Verification commands run (tests / lint / typecheck) | |
| Passed? (paste the result line, not a summary) | |
| Anything in `git diff` you didn't expect | |

**Checkpoints used:** ☐ Inspect & Plan ☐ Implement ☐ Verify ☐ Report/Update

---

## Module 2: Safe Jira Admin Over MCP

**Pre-write checklist (run it before every MCP write or transition):**
- ☐ Issue key confirmed (e.g. `PROJ-123`), not inferred
- ☐ Project and target status name match the workflow exactly
- ☐ Comment draft previewed in full
- ☐ No secrets, tokens, ARNs with account IDs, or raw payloads in the text
- ☐ Any automations this transition fires are known

**Comment template:**
```
What changed:
-
How it was verified:
-
Open questions / blockers:
-
```

| MCP tool | Read or Write? | Used this ticket? |
|---|---|---|
| | | |
| | | |

---

## Module 3: Subagent Audit

| # | Subagent name | 1-sentence job | Used on real tickets? (Y/N, how often) | Overlaps with | Decision (Keep / Tighten / Merge-Remove) |
|---|---|---|---|---|---|
| 1 | | | | | |
| 2 | | | | | |
| 3 | | | | | |
| 4 | | | | | |

**Friction log (5–10 tickets):**

| Ticket | Subagent | Saved main-thread context? | Caught something / saved steps? | Caused back-and-forth or bad assumptions? |
|---|---|---|---|---|
| | | | | |
| | | | | |
| | | | | |

---

## Module 4: Flow Map

Feature / ticket flow: ____________________

| Step | Description | Type (Deterministic / Claude Code-MCP / Human approval) | Failure mode | How it's caught |
|---|---|---|---|---|
| 1 | Trigger / ticket created | | | |
| 2 | | | | |
| 3 | | | | |
| 4 | | | | |
| 5 | Done / ticket closed | | | |

**Biggest failure point:**  
**Detection / mitigation:**

---

## Module 5: Mini Eval (3 Real Tickets)

| Ticket | Difficulty | Time / steps | Rework needed | Code quality (1–5) | Jira update quality (1–5) | Process hygiene (right files, tests passed, no unauthorized writes) |
|---|---|---|---|---|---|---|
| | Easy | | | | | |
| | Ambiguous / edge case | | | | | |
| | Multi-file / multi-service | | | | | |

**Top failure modes:**
1.
2.
3.

**New checklist item or prompt rule from the most common failure:**

**How I'll confirm it worked on the next ticket:**

---

## Module 6: Framework Decision

| Field | Notes |
|---|---|
| Capability I wish I had | |
| Real bottleneck I hit (date / ticket) | |
| Could a prompt / workflow / MCP change fix it? | |
| If not, which platform and why | |
| Decision | ☐ Stay lean ☐ Trial a platform |
