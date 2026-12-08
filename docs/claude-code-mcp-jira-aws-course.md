# Claude Code, MCP & Jira Orchestration on AWS: A Practical Engineering Course

**Audience:** Junior AI Engineer building full applications on AWS, using Claude Code end-to-end with an MCP server, managing Jira ticket admin, and auditing a 4-subagent setup without heavy frameworks.  
**Format:** 6 self-paced modules (~3.5–4 hours total, including hands-on checks).  
**Companion References:** [Building and Deploying Managed Agents](https://academy.langchain.com/enroll/3936727?et=free), [Deep Agents](https://www.langchain.com/deep-agents), [LangGraph](https://www.langchain.com/langgraph), [LangSmith Platform](https://www.langchain.com/langsmith-platform) ([LangSmith Observability](https://www.langchain.com/langsmith/observability), [LangSmith Evaluation](https://www.langchain.com/langsmith/evaluation), [LangSmith Deployment](https://www.langchain.com/langsmith/deployment), [LangSmith Fleet](https://www.langchain.com/langsmith/fleet)), and [Docs](https://docs.langchain.com/).

> Work through the hands-on exercises with the companion [worksheet](./course-worksheet.md).

---

## Course Overview & How to Use It

You do **not** need a heavy orchestration framework to get real value out of Claude Code + MCP + Jira. At your stage, the highest-leverage skills are:
1. Keeping your context window clean and scoped.
2. Treating MCP tool calls—especially Jira writes and transitions—with production discipline.
3. Knowing whether your **4 subagents** actually save time and context or just add overhead.
4. Understanding when a managed runtime, graph, or observability/eval layer (like [LangSmith](https://www.langchain.com/langsmith-platform) or [Deep Agents](https://www.langchain.com/deep-agents)) makes sense later as your AWS apps grow.

Each module includes:
- **Core Concepts**
- **Practical Rules for Your Stack (Claude Code + MCP + Jira + AWS)**
- **Hands-On Exercise**
- **Self-Check Questions**

---

## Module 1: Context Hygiene & End-to-End Loops in Claude Code (~35 min)

### Core Concepts
- When you use Claude Code for creation and completion, context bloat is the #1 cause of drifted edits, missed acceptance criteria, and repeated mistakes.
- **Read vs. Write separation:** Gathering context (reading files, diffs, logs, tickets) is cheap when summarized; mutating code or external tickets should happen deliberately after a clear plan.
- **Small checkpoints:** Break *"finish this ticket"* into explicit checkpoints: *Inspect & Plan → Implement → Verify → Report/Update*.

### Rules for Your Stack
- Summarize large ticket threads, logs, and search results into key facts before editing files.
- Keep one clear goal per prompt checkpoint instead of stacking unrelated changes into a giant thread.
- Always run concrete verification (tests, linters, typechecks, diff review) before claiming completion.

### Hands-On Exercise
1. Pick a small or medium Jira ticket.
2. Ask Claude Code to **only read** the ticket, inspect relevant files, and propose a short plan—no edits yet.
3. Approve or refine the plan, ask for implementation + tests, and review `git diff` yourself.

### Self-Check
- Did Claude Code read broadly without polluting your active build plan?
- Did you verify actual test/command output rather than trusting a summary alone?

---

## Module 2: Safe Jira Ticket Admin Over MCP (~40 min)

### Core Concepts
- Through MCP, Claude Code isn't just editing local files—it is interacting with a shared team system (**Jira**) where comments, labels, fields, and status transitions affect other people and workflows.
- **Read tools vs. Mutation tools:** Searching or reading an issue is reversible; posting comments, changing assignees, or transitioning statuses creates visible team state and potential automation triggers.

### Rules for Your Stack
- **Verify target keys and fields first:** Confirm the exact Jira issue key, project, and status names before writing or transitioning.
- **Draft before posting:** For non-trivial comments or status updates, preview the exact text and target ticket first.
- **Keep ticket notes concise and structured:** Include *What changed*, *How it was verified*, and *Any open questions/blockers*—skip raw log dumps.
- **Mind AWS & environment boundaries:** Never let an agent paste secrets, tokens, or raw sensitive payloads into Jira comments or issue descriptions.

### Hands-On Exercise
1. Use MCP to fetch a ticket's details, comments, and linked context.
2. Have Claude Code draft a concise progress/completion note and proposed status transition.
3. Check the draft for accuracy and tone before executing the MCP write/transition call.

### Self-Check
- Could any MCP action you took have hit the wrong ticket or triggered an unintended workflow transition?
- Is the Jira update clear enough for a teammate or reviewer to understand without opening your chat session?

---

## Module 3: Auditing Your 4 Subagents (Without Framework Overhead) (~45 min)

### Core Concepts
- Having **4 subagents** without a framework is lean and practical—if each subagent has a clear job and returns a net gain.
- A subagent is **useful** when it isolates noisy exploration/checks and returns a clean, actionable summary to your main thread.
- A subagent is **dead weight** when it duplicates another subagent, requires heavy manual context re-feeding every time, or adds hops without improving accuracy.

### Rules for Your Stack
- Map each of your 4 subagents to a distinct responsibility (for example: *Context/Ticket Reader*, *Code Implementer*, *Test/Verification Runner*, *Reviewer/Ticket Reporter*—or whatever your actual 4 roles are).
- Track friction over 5–10 tickets:
  - *Did it save main-thread context?*
  - *Did it catch something I would have missed or save me manual steps?*
  - *Did it cause extra back-and-forth or bad assumptions?*
- Merge or retire any subagent you rarely invoke or that performs worse than a direct prompt.

### Hands-On Exercise
1. List all **4 subagents** you currently have and write a 1-sentence job description for each.
2. Mark which ones you actually use on real tickets and note where any overlap or confusion exists.
3. Decide for each of the 4: **Keep as-is**, **Tighten scope/instructions**, or **Merge/Remove**.

### Self-Check
- Can you explain in one sentence why each of your 4 subagents exists?
- Are any two subagents doing nearly the same work?

---

## Module 4: Orchestration Patterns That Scale on AWS (~40 min)

### Core Concepts
- As your AWS applications grow beyond single-session coding into backend services, event-driven workers, or multi-step workflows, orchestration comes down to **control flow**, **state**, **boundaries**, and **failure handling**.
- **Deterministic vs. LLM-driven steps:** Use deterministic code/workflows for auth, permissions, retries, idempotency, and state transitions; use LLMs for interpretation, synthesis, routing, and drafting.
- **Handoff contracts:** Every handoff between steps or agents needs explicit inputs, expected outputs, and stop conditions so loops don't spin or lose context.

### Rules for Your Stack
- Keep Jira as a clear state tracker for human/team work, while keeping application runtime state explicit in your AWS services/data layer.
- Design for retries and partial failures—whether in an MCP call, an AWS job/API, or a multi-step task.
- Keep permissions least-privilege: separate read-only inspection from state-changing actions.

### Hands-On Exercise
1. Pick one end-to-end feature or Jira ticket flow in an AWS app you're building.
2. Map out the steps from trigger/ticket to completion, marking which steps are **deterministic**, which use **Claude Code / MCP**, and where **human approval** is required.
3. Identify the single biggest failure point in that flow and how you'd catch it.

### Self-Check
- Which parts of your workflow should never rely on "hoping the model remembers"?
- Where is human sign-off required before merging code or changing ticket state?

---

## Module 5: Evals, Tracing & Observing Agent Behavior (~35 min)

### Core Concepts
- You can't tell if an agent or workflow is reliably useful just by looking at a single good run—you need **traces** (what happened step by step) and **evals** (repeatable checks on realistic tasks).
- In multi-step or tool-connected workflows, failures often happen in **intermediate tool calls, bad context, or wrong routing**, not just the final sentence.

### Rules for Your Stack
- Compare your workflow against a small set of **real tickets from your backlog** (easy, ambiguous, edge-case, and multi-file/multi-service tickets).
- Grade **both** the code/output quality *and* process hygiene (right files touched, tests passed, accurate Jira updates, no unauthorized mutations).
- Use courses and platform docs like [Building and Deploying Managed Agents](https://academy.langchain.com/enroll/3936727?et=free), [LangSmith Observability](https://www.langchain.com/langsmith/observability), and [LangSmith Evaluation](https://www.langchain.com/langsmith/evaluation) when you want structured ideas on tracing and evaluating agents as your apps scale.

### Hands-On Exercise
1. Pick **3 real Jira tickets** of different difficulty levels.
2. Run your Claude Code + MCP + subagent workflow on them and record: time/steps taken, mistakes or rework needed, and quality of the final code and Jira update.
3. Turn your most common failure into a reusable checklist item or prompt rule.

### Self-Check
- What are the top 2–3 failure modes you see across real tickets?
- How do you verify that a fix actually prevented that failure on the next ticket?

---

## Module 6: When to Adopt Frameworks or Managed Platforms (~30 min)

### Core Concepts
- Staying framework-free right now is completely fine when your primary loop is **you + Claude Code + MCP + Jira** building AWS applications.
- Frameworks and managed platforms become compelling when you outgrow manual loops and need **standardized managed runtimes, durable threads/state, hosted endpoints, or centralized fleet/eval tooling** across services or teams.

### Rules for Your Stack
- **Stay lean while learning fundamentals:** Master code quality, debugging on AWS, MCP safety, and clear ticket workflows first.
- **Adopt new layers only for a concrete bottleneck:** Look at [Deep Agents](https://www.langchain.com/deep-agents), [LangGraph](https://www.langchain.com/langgraph), [LangSmith Deployment](https://www.langchain.com/langsmith/deployment), [LangSmith Fleet](https://www.langchain.com/langsmith/fleet), or [Building and Deploying Managed Agents](https://academy.langchain.com/enroll/3936727?et=free) when you specifically need those runtime, graph-state, hosting, or platform capabilities.

### Hands-On Exercise
1. Write down one capability you **wish** you had today (e.g., better evals, cleaner subagent handoffs, safer Jira transitions, or better AWS runtime visibility).
2. Decide whether a **prompt/workflow/MCP improvement** solves it today or whether a **platform/framework** is actually needed.

### Self-Check
- Are you considering a tool because of a real bottleneck you hit, or just because it's popular?

---

## Discovery Prompt (Copy & Paste with Your Context)

Use this prompt in a new session (with Claude Code, an AI assistant, or a mentor) whenever you want to audit your current setup and get a tailored next-step plan:

> **Discovery Prompt:**  
> "I'm a junior AI engineer building full applications on **AWS**. I use **Claude Code** end-to-end for creation and completion, connected through an **MCP** server that I use for **Jira ticket administration**. Right now I'm **not using an agent orchestration framework**, and Claude Code shows **4 subagents**. I'm not sure yet whether my subagents and current workflow are actually helping or just adding friction.
>
> Help me run a practical discovery and audit of my setup:
> 1. Ask me targeted questions (one small batch at a time) to uncover:
>    - What my **4 subagents** are and how I actually invoke them on Jira tickets.
>    - What tools my **MCP server** exposes (especially Jira read vs. write/transition actions and any AWS/repo tools).
>    - What kinds of **AWS apps and Jira tickets** I work on most often.
>    - Where I hit the most **rework, context bloat, mistakes, or slowdowns** right now.
> 2. Based on my answers, help me **audit each of the 4 subagents** (keep, refine, merge, or drop), **tighten my Claude Code + MCP + Jira workflow**, and give me **1–2 concrete experiments** to test whether my setup is genuinely improving my speed and reliability."
