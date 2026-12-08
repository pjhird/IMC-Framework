# Evals, tracing and observability for agentic coding workflows (Claude Code + MCP + subagents), late 2026

Research date: 2026-12-08. Method note: code.claude.com and anthropic.com pages were fetched in full. docs.langchain.com, langchain.com, langfuse.com and docs.aws.amazon.com could not be fetched from this session (they are outside its network allowlist), so claims about LangSmith, Langfuse, Phoenix, Braintrust and AWS come from search-result summaries of their official doc pages. Those claims are marked "(search summary)" and should be spot-checked before publishing.

## 1. Claude Code built-in monitoring: OTel, /usage, /insights, transcripts, analytics dashboards, headless mode

### Takeaway
Claude Code already measures a lot without any extra platform. A junior engineer can get per-session cost and tokens from `/usage`, friction analysis from `/insights`, full JSONL transcripts in `~/.claude/projects`, and structured cost and turn data from `claude -p --output-format json`. Setting one env var, `CLAUDE_CODE_ENABLE_TELEMETRY=1`, turns on OpenTelemetry metrics and events covering tokens, cost, tool decisions, MCP connections and subagent runs. Traces are in beta. Team dashboards need a Teams/Enterprise plan or the Console.

### Cited Findings
**OpenTelemetry: how to enable it**
- Enable with `CLAUDE_CODE_ENABLE_TELEMETRY=1`. Pick exporters with `OTEL_METRICS_EXPORTER` (otlp, prometheus, console, none), `OTEL_LOGS_EXPORTER` (otlp, console, none) and `OTEL_TRACES_EXPORTER` (beta). Set the endpoint with `OTEL_EXPORTER_OTLP_PROTOCOL` (grpc, http/json, http/protobuf), `OTEL_EXPORTER_OTLP_ENDPOINT` and `OTEL_EXPORTER_OTLP_HEADERS`. Default export intervals are 60000 ms for metrics and 5000 ms for logs and traces — [Claude Code: Monitoring](https://code.claude.com/docs/en/monitoring-usage)
- Lightest-weight local options: `OTEL_METRICS_EXPORTER=console` with `OTEL_METRIC_EXPORT_INTERVAL=1000` for debugging, or `OTEL_METRICS_EXPORTER=prometheus`, which serves `http://localhost:9464/metrics` for scraping — [Monitoring](https://code.claude.com/docs/en/monitoring-usage)
- To verify, look for `claude_code.session.count` in metrics or `claude_code.user_prompt` in logs. To debug, run `claude --debug-file <path>` and look for `[3P telemetry]` lines. A repo's `.claude/settings.json` cannot enable telemetry or set exporter variables — [Monitoring](https://code.claude.com/docs/en/monitoring-usage)

**Privacy defaults**
- These are all off by default: `OTEL_LOG_USER_PROMPTS` (prompt text is redacted otherwise), `OTEL_LOG_TOOL_DETAILS` (Bash commands, MCP server/tool names, file paths, error messages), `OTEL_LOG_TOOL_CONTENT` (tool output on spans) and `OTEL_LOG_RAW_API_BODIES`. `OTEL_LOG_ASSISTANT_RESPONSES` falls back to the prompt setting — [Monitoring](https://code.claude.com/docs/en/monitoring-usage)
- Cardinality: `OTEL_METRICS_INCLUDE_SESSION_ID` defaults to true. `OTEL_METRICS_INCLUDE_REPOSITORY` (adds `vcs.*` repo attributes) and `OTEL_METRICS_INCLUDE_VERSION` default to false — [Monitoring](https://code.claude.com/docs/en/monitoring-usage)

**Metrics emitted**
- `claude_code.session.count`, `claude_code.lines_of_code.count` (added/removed), `claude_code.pull_request.count`, `claude_code.commit.count`, `claude_code.cost.usage` (USD), `claude_code.token.usage` (input/output/cacheRead/cacheCreation), `claude_code.code_edit_tool.decision` (accept/reject, with source config/hook/user_reject etc.) and `claude_code.active_time.total` — [Monitoring](https://code.claude.com/docs/en/monitoring-usage)
- Cost and token metrics carry attribution attributes: `model`, `query_source` (main, subagent, auxiliary...), `agent.name`, `skill.name`, `plugin.name`, `mcp_server.name`, `mcp_tool.name`. Spend can therefore be split by subagent, skill and MCP server — [Monitoring](https://code.claude.com/docs/en/monitoring-usage)

**Events (logs) emitted**
- `user_prompt`, `tool_result` (tool_name, success, duration_ms, error_type, sizes, MCP server scope), `api_request` (cost_usd, duration_ms, ttft_ms, token counts), `api_error` (emitted only after retries are exhausted, with `attempt`), `api_refusal` and `assistant_response` — [Monitoring](https://code.claude.com/docs/en/monitoring-usage)
- `tool_decision`: tool_name, tool_use_id (matches the id passed to hooks), `decision` accept/reject, `tool_source` builtin/mcp, and `source` of the decision — [Monitoring](https://code.claude.com/docs/en/monitoring-usage)
- `mcp_server_connection`: status connected/failed/disconnected, transport_type, server_scope, duration_ms, error_code. Server name is included only with `OTEL_LOG_TOOL_DETAILS=1` — [Monitoring](https://code.claude.com/docs/en/monitoring-usage)
- `subagent_completed`: agent_type, total_tool_uses, duration_ms, model/final_model, is_async. `total_tokens` covers only the final request, so the docs recommend summing token/cost metrics filtered to `query_source="subagent"` instead — [Monitoring](https://code.claude.com/docs/en/monitoring-usage)
- Also emitted: `permission_mode_changed`, `hook_execution_start` / `hook_execution_complete`, compaction, skill activated, and others. `claude_code.safety_event` is no longer sent from v2.1.312, and the docs say to query `tool_decision` events for refused calls instead — [Monitoring](https://code.claude.com/docs/en/monitoring-usage)
- Every event carries `session.id` and `prompt.id`, a UUID that correlates all events for one prompt. Events also carry `agent_id` / `parent_agent_id`, and a `workflow.run_id` — [Monitoring](https://code.claude.com/docs/en/monitoring-usage)

**Traces (beta)**
- Enable with `CLAUDE_CODE_ENHANCED_TELEMETRY_BETA=1` and `OTEL_TRACES_EXPORTER=otlp`. Span tree: `claude_code.interaction`, then `llm_request`, `hook` and `tool` (with `tool.blocked_on_user`, `tool.execution` and subagent spans underneath). LLM spans carry `gen_ai.*` attributes. `TRACEPARENT` is read in `-p` and SDK sessions, so a scripted eval harness can parent Claude Code spans under its own trace — [Monitoring](https://code.claude.com/docs/en/monitoring-usage)

**Interpreting the data, and starter kits**
- The docs suggest tool-usage analysis (most-used tools, tool success rates, execution times, error patterns by tool) and alerting on cost spikes. They also say to detect a stalled session by checking for an `api_error` with no later `api_request` in the same `session.id` — [Monitoring](https://code.claude.com/docs/en/monitoring-usage)
- Anthropic's ROI guide repo ships Docker Compose, Prometheus and OTel configs plus report templates: [anthropics/claude-code-monitoring-guide](https://github.com/anthropics/claude-code-monitoring-guide) (linked from [Monitoring](https://code.claude.com/docs/en/monitoring-usage)). AWS publishes a Bedrock-specific monitoring guide: [guidance-for-claude-code-with-amazon-bedrock MONITORING.md](https://github.com/aws-solutions-library-samples/guidance-for-claude-code-with-amazon-bedrock/blob/main/assets/docs/MONITORING.md) (linked from the same page)
- Cost metrics are approximations. For billing, use the official billing pages — [Monitoring](https://code.claude.com/docs/en/monitoring-usage)

**/usage, /insights, cost**
- `/usage` shows Session estimated cost, API and wall duration, lines changed, and per-model tokens including cache read/write. It also has a "Prompt cache (main)" line (v2.1.251+). Totals reset on `/clear`. On subscription plans, `/usage` adds an attribution breakdown by skills, subagents, plugins and individual MCP servers, plus recommendations such as "Trim CLAUDE.md · 49k tokens per request" (24h/7d toggle) — [Claude Code: Manage costs](https://code.claude.com/docs/en/costs)
- `/insights` writes an HTML report on up to 200 recent sessions to `~/.claude/usage-data/report.html`. It covers friction points such as misunderstood requests and buggy code, with suggestions — [Manage costs](https://code.claude.com/docs/en/costs)
- Enterprise benchmark: about $13 per developer per active day and $150–250 per month, with 90% of users under $30 per active day — [Manage costs](https://code.claude.com/docs/en/costs)
- Agent teams use roughly 7x more tokens than standard sessions when teammates run in plan mode — [Manage costs](https://code.claude.com/docs/en/costs)

**Transcripts**
- Transcripts are stored as JSONL at `~/.claude/projects/<project>/<session-id>.jsonl` and kept for 30 days by default (`cleanupPeriodDays`). The entry format is internal and changes between versions. Anthropic recommends `/export`, `claude -p --output-format json`, the hook `transcript_path` field (for example, a `SessionEnd` hook that archives the transcript) or the Agent SDK instead of parsing the files directly — [Claude Code: Sessions](https://code.claude.com/docs/en/sessions)
- `-p` and SDK sessions are excluded from the session picker, but `claude --resume <id>` still resumes them — [Sessions](https://code.claude.com/docs/en/sessions)

**Team analytics**
- Teams/Enterprise dashboard at claude.ai/analytics/claude-code: lines accepted, suggestion accept rate, DAU and sessions. With the GitHub app it adds "PRs with Claude Code" and LOC shipped, a leaderboard and CSV export. Attribution is conservative: it uses a window from 21 days before to 2 days after merge, and lines rewritten by more than 20% are not counted. Not available with Zero Data Retention — [Claude Code: Analytics](https://code.claude.com/docs/en/analytics)
- The Console dashboard (platform.claude.com/claude-code) shows lines accepted, accept rate, users, sessions and spend. The Claude Code Analytics API returns daily per-user metrics with an Admin key. On Bedrock, Vertex or Foundry the dashboards do not apply, so use OTel or a gateway — [Analytics](https://code.claude.com/docs/en/analytics); [Manage costs](https://code.claude.com/docs/en/costs)

**Headless mode for scripted eval runs**
- `claude -p "<prompt>"` exits 0 on success and non-zero on failure. `--output-format text|json|stream-json`. JSON output includes `result`, `session_id`, usage and `total_cost_usd` with a per-model breakdown (client-side estimate). `--json-schema` returns `structured_output` — [Claude Code: Headless](https://code.claude.com/docs/en/headless)
- `--bare` skips CLAUDE.md, hooks, skills, subagents and MCP auto-discovery. It is recommended for CI and will become the default for `-p`. Load context explicitly with `--append-system-prompt-file`, `--settings`, `--mcp-config` and `--agents` — [Headless](https://code.claude.com/docs/en/headless)
- `stream-json` with `--verbose` emits `system/init`, which lists `mcp_servers` with status and `mcp_server_errors`, so CI can fail if an MCP server didn't load. Subagent messages carry `parent_tool_use_id`. Permission denials appear as `permission_denied` messages and in the result's `permission_denials` — [Headless](https://code.claude.com/docs/en/headless)
- Other useful flags: `--allowedTools`, `--permission-mode` (auto/dontAsk/acceptEdits), `--permission-prompts none` (v2.1.259+), `--max-budget-usd`, `--resume <session_id>` and `--no-session-persistence` — [Headless](https://code.claude.com/docs/en/headless); [Sessions](https://code.claude.com/docs/en/sessions)

### Inferences
- Lightweight stack, in order: (1) `/usage` and `/insights` by hand. (2) Wrap each run in `claude -p --output-format json` and append the JSON (cost, session_id, turns) plus test results to a CSV/JSONL log. (3) Turn on OTel with the Prometheus or console exporter, or a local Grafana/Prometheus stack from Anthropic's monitoring-guide repo. (4) Only then move to a hosted platform.
- A `--bare` run with explicit `--append-system-prompt-file`, `--mcp-config` and `--agents` makes eval runs reproducible. It pins exactly which CLAUDE.md variant and subagent definitions are under test, so A/B comparisons are fair.
- `tool_decision` rejects and `permission_denials` are the closest built-in signal for "unauthorized mutation attempts". `code_edit_tool.decision` with `decision=reject` approximates "edits the human rejected".

### Gaps
- The JSON result field list beyond `result`, `session_id`, usage, `total_cost_usd` and `structured_output` was not fully enumerated in the headless page. The SDK `SDKResultMessage` reference should list `num_turns`, `duration_ms` and `is_error`, but that page was not fetched.
- The docs give no official latency or "time to PR" metric. It must be derived from timestamps.

## 2. Anthropic guidance on agent evals

### Takeaway
Anthropic's "Demystifying evals for AI agents" (Jan 2026) is the canonical reference. Start with 20–50 tasks drawn from real failures. Grade the outcome (tests pass) with code-based graders first, then add LLM rubrics. Run multiple trials and report pass@k or pass^k. Keep separate capability and regression suites. Above all, read the transcripts.

### Cited Findings
- Vocabulary: task, trial (one attempt; run several because outputs vary), grader, transcript (also called trace or trajectory), outcome (the final environment state, not what the agent claims) and eval harness — [Anthropic: Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- Three grader types:
  - Code-based (unit tests, static analysis, tool-call checks): fast, cheap, reproducible, but brittle.
  - Model-based (rubrics, pairwise, multi-judge): flexible but non-deterministic, and needs calibration against humans.
  - Human: the gold standard, but slow and expensive.
  Scoring can be weighted, binary or hybrid — [Demystifying evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- pass@k is the probability of at least one success in k tries. pass^k is the probability that all k succeed. Example: 75% per trial over 3 trials gives a pass^3 of about 42%. pass@1 matters most for coding — [Demystifying evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- Capability evals start at a low pass rate. Regression evals should sit near 100%. Saturated capability evals "graduate" into the regression suite — [Demystifying evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- Start with 20–50 simple tasks from real failures, bug trackers and support queues. Teams wait too long thinking they need hundreds — [Demystifying evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- Coding agents: deterministic graders (does it run, do tests pass) plus a code-quality LLM rubric "cover most needs". Optional extras are static analysis (ruff, mypy, bandit), state checks and tool-call checks. Grade what was produced, not the exact path taken. SWE-bench Verified went from about 40% to above 80% in one year — [Demystifying evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- Other practices:
  - Balance cases where a behavior should and shouldn't occur.
  - Write unambiguous tasks with reference solutions; a 0% pass rate usually means a broken task.
  - Isolate trials in clean environments. In one case Claude read git history left by earlier trials.
  - Use partial credit.
  - Give LLM judges an "Unknown" option and use one judge per dimension.
  - Make graders hack-resistant.
  - Watch for saturation.
  — [Demystifying evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- "Read the transcripts!" Failures should "seem fair", and scores shouldn't be taken at face value until transcripts are checked — [Demystifying evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- Tools named: Harbor (containerized runs; Terminal-Bench 2.0 ships through its registry), Braintrust (offline evals plus production observability, `autoevals` scorers), LangSmith, Langfuse (open source, self-hostable) and Arize Phoenix/AX. Frameworks are "only as good as the eval tasks you run through them" — [Demystifying evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)

### Inferences
- For a personal workflow, SWE-bench style means: each task is a repo snapshot (commit SHA) plus a ticket description plus hidden or held-out tests. The grader runs the tests after the agent finishes. This is cheap and objective.
- The "isolate trials" warning applies directly to Claude Code. Use a fresh git worktree or container per trial, and reset to the base SHA so the agent cannot see earlier attempts.

### Gaps
- I did not fetch the SWE-bench site or Harbor docs themselves. The SWE-bench figures above come from Anthropic's article.

## 3. LangSmith, Langfuse, Arize Phoenix, Braintrust, AWS CloudWatch / AgentCore Observability

### Takeaway
All the major platforms now have first-party Claude Code and/or Claude Agent SDK integrations as of late 2026. LangSmith and Langfuse provide hook- or plugin-based Claude Code tracing. Phoenix and Arize use OpenInference instrumentors and also offer a Claude Code plugin. Braintrust patches the Agent SDK. AWS AgentCore Observability / CloudWatch GenAI observability ingests OTel via ADOT. Claude Code's own OTLP export can also be pointed at any OTLP-compatible backend.

### Cited Findings
**LangSmith (search summary)**
- Claude Code tracing comes from a plugin. Add the marketplace `langchain-ai/langsmith-claude-code-plugins`, install `langsmith-tracing`, then set `TRACE_TO_LANGSMITH=true` plus an API key and project in `.claude/settings.local.json`. Traces include user messages, tool calls, compaction, subagent runs and assistant responses, but not system prompts. Each message is a trace, and turns are grouped into threads by `thread_id`. It works with `anthropics/claude-code-action` in CI, and `CC_LANGSMITH_PARENT_DOTTED_ORDER` nests `claude -p` runs under a parent run — [LangSmith: Trace Claude Code](https://docs.langchain.com/langsmith/trace-claude-code)
- There is a separate Claude Agent SDK integration via `configure_claude_agent_sdk()` — [LangSmith: Trace Claude Agent SDK](https://docs.langchain.com/langsmith/trace-claude-agent-sdk)
- Evaluation features: offline evals on datasets with reference outputs, and online LLM-as-judge evaluators on production runs or whole threads — [LangSmith: Online evaluations (LLM-as-judge)](https://docs.langchain.com/langsmith/online-evaluations-llm-as-judge); [LangSmith: Evaluation concepts](https://docs.langchain.com/langsmith/evaluation-concepts)
- OTel: LangSmith ingests OpenTelemetry traces, and its SDK has native OTel support. UI-defined evaluators bound to a dataset run automatically on OTel experiment traces — [LangSmith: Evaluate with OpenTelemetry](https://docs.langchain.com/langsmith/evaluate-with-opentelemetry); [LangChain blog: End-to-end OTel in LangSmith](https://blog.langchain.com/end-to-end-opentelemetry-langsmith)
- LangChain published a blog post on coding-agent visibility, "Your coding agents are a black box" (not fetched; date unverified) — [LangChain blog](https://www.langchain.com/blog/your-coding-agents-are-a-black-box-heres-how-to-crack-them-open)

**Langfuse (search summary)**
- The official integration uses Claude Code's hooks system (the Stop hook after each response) and is opt-in per project via env vars in `.claude/settings.json` — [Langfuse: Claude Code integration](https://langfuse.com/integrations/developer-tools/claude-code)
- A Langfuse Observability plugin traces turns, generations, tool calls and token usage — [Langfuse Claude Observability Plugin (GitHub)](https://github.com/langfuse/Claude-Observability-Plugin); [Claude marketplace listing](https://claude.com/marketplace/plugins/langfuse-observability)
- A beta Claude Code gateway uses Claude Code's beta OTel tracing — [Langfuse: Claude Code gateway](https://langfuse.com/integrations/developer-tools/claude-code-gateway)
- There is also an Agent SDK integration and an engineering write-up on tracing coding agents — [Langfuse: Claude Agent SDK](https://langfuse.com/integrations/frameworks/claude-agent-sdk.md); [Langfuse: Tracing coding agents](https://langfuse.com/resources/engineering/coding-agent-tracing)
- Langfuse is open source and self-hostable — [Demystifying evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- Community option (unaudited): the `claude-code-langfuse-hook` PyPI package — [PyPI](https://pypi.org/project/claude-code-langfuse-hook/)

**Arize Phoenix / AX (search summary)**
- Agent SDK instrumentation uses `openinference-instrumentation-claude-agent-sdk` plus `arize-phoenix-otel` (Python), with a TypeScript equivalent — [Phoenix: Claude Agent SDK (Python)](https://www.arize.com/docs/phoenix/integrations/python/claude-agent-sdk.md); [Phoenix: Claude Agent SDK (TS)](https://www.arize.com/docs/phoenix/integrations/typescript/claude-agent-sdk.md)
- There is a Claude Code tracing integration — [Phoenix: Claude Code](https://arize.com/docs/phoenix/integrations/coding-agents/claude-code); [Arize AX: Claude Code tracing](https://arize.com/docs/ax/integrations/platforms/claude-code/claude-code-tracing)

**Braintrust (search summary)**
- Braintrust provides `setup_claude_agent_sdk` auto-instrumentation and manual wrappers. Spans cover agent runs, with the prompt as input — [Braintrust: Claude Agent SDK](https://www.braintrust.dev/docs/integrations/agent-frameworks/claude-agent-sdk)
- Braintrust combines offline evals with production observability, and its `autoevals` library has prebuilt scorers — [Demystifying evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)

**AWS (search summary; docs.aws.amazon.com not fetchable from this session)**
- CloudWatch generative AI observability became generally available in October 2025 — [AWS What's New](https://aws.amazon.com/about-aws/whats-new/2025/10/generative-ai-observability-amazon-cloudwatch)
- AgentCore Observability shows traces, sessions and metrics in the CloudWatch GenAI Observability dashboard. Agents hosted outside AgentCore Runtime need CloudWatch Transaction Search enabled and must be instrumented with the ADOT (AWS Distro for OpenTelemetry) SDK — [AgentCore Observability: Get started](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/observability-get-started.html)
- Supported instrumentation libraries are OpenInference, OpenLLMetry, OpenLit and Traceloop. AWS examples use Strands agents with Claude on Bedrock — [AgentCore Observability: Configure](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/observability-configure.html); [AWS ML blog](https://aws.amazon.com/blogs/machine-learning/build-trustworthy-ai-agents-with-amazon-bedrock-agentcore-observability)
- I found no AWS doc specific to the Claude Agent SDK in this search.
- For Claude Code on Bedrock, the AWS guidance repo's MONITORING.md is the documented path — [AWS guidance repo](https://github.com/aws-solutions-library-samples/guidance-for-claude-code-with-amazon-bedrock/blob/main/assets/docs/MONITORING.md)

### Inferences
- Pick a platform by need:
  - Free, self-hosted, data residency: Langfuse or Phoenix.
  - Already on LangChain, or want datasets plus online judges with thread views: LangSmith.
  - Eval-first with scorers: Braintrust.
  - Already in AWS/Bedrock with governance needs: CloudWatch / AgentCore.
- For a junior engineer, a plugin- or hook-based tracer (LangSmith or Langfuse) gives readable per-turn transcripts with almost no code. Raw Claude Code OTLP gives aggregate metrics but less readable conversation views.
- Since Claude Code reads `TRACEPARENT` in `-p` mode, an eval harness instrumented with any OTel SDK can link each eval trial to the Claude Code spans underneath it. This holds if the backend accepts OTLP traces (LangSmith, Langfuse, Phoenix and CloudWatch all advertise OTel ingestion).

### Gaps
- I could not verify current pricing or free tiers for any platform.
- I could not verify the exact env var names for the Langfuse hook or the plugin version requirements, because the pages were unfetchable.
- I could not confirm whether CloudWatch accepts Claude Code's native OTLP export directly (without ADOT) or whether a collector is needed.

## 4. Practical metrics for a personal workflow

### Takeaway
No vendor publishes a standard "personal agent workflow KPI" set. The proposed metrics (rework rate, first-try test pass, unauthorized mutations, tokens per ticket, time to PR) can mostly be computed from built-in signals: headless JSON, OTel events and metrics, git, and CI. Outcome-based grading (tests pass) is the core reliability metric according to Anthropic.

### Cited Findings
- Anthropic recommends pass@1 for coding and pass^k when consistency matters — [Demystifying evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- Built-in signals:
  - Tokens and cost per request, attributed by subagent, skill and MCP server: `claude_code.token.usage` and `claude_code.cost.usage`.
  - Edits accepted or rejected: `code_edit_tool.decision`.
  - Commits and PRs: `commit.count` and `pull_request.count`.
  - Active time: `active_time.total`.
  - Tool failures: `tool_result.success`, `error_type`.
  - Permission rejects: `tool_decision`.
  — [Monitoring](https://code.claude.com/docs/en/monitoring-usage)
- In headless runs, `permission_denials` in the result and `permission_denied` stream messages record attempted actions that were blocked — [Headless](https://code.claude.com/docs/en/headless)
- Team analytics defines "suggestion accept rate" and "PRs with Claude Code", and recommends pairing them with DORA metrics and sprint velocity — [Analytics](https://code.claude.com/docs/en/analytics)
- The `/insights` report surfaces friction, such as misunderstood requests and buggy code — [Manage costs](https://code.claude.com/docs/en/costs)

### Inferences
Proposed metric definitions and data sources (all derived; none is a vendor standard):
- **First-try test pass rate (pass@1)**: share of tickets where the agent's first `claude -p` run leaves the target tests green. Source: the CI or test exit code after the run.
- **Tickets completed without manual fix**: PR merged with zero human-authored commits on the branch after the agent's last commit. Source: git log author or Co-Authored-By trailers.
- **Rework rate**: share of agent PRs needing follow-up "fix" commits or reverts within N days, or the human edit share. Source: git. Proxies include the `code_edit_tool.decision` reject ratio and the number of correction prompts per session (count `user_prompt` events per `session.id`).
- **Unauthorized mutations**: count of `tool_decision` rejects plus `permission_denials`. Also check whether any write happened outside allowed paths, using PreToolUse/PostToolUse hook logs (`tool_use_id` joins to OTel). Target is 0 successful unauthorized writes. Blocked attempts are a leading indicator.
- **Tokens and cost per ticket**: sum `total_cost_usd` from headless JSON (or `claude_code.cost.usage`) per ticket. Tag the ticket ID via `OTEL_RESOURCE_ATTRIBUTES=ticket.id=ABC-123`, since custom resource attributes are supported per [Monitoring](https://code.claude.com/docs/en/monitoring-usage).
- **Time to PR**: from the first `user_prompt` timestamp (or Jira "In Progress") to the `pull_request.count` increment or PR creation time.
- **MCP reliability**: `mcp_server_connection` status=failed rate and MCP tool `tool_result.success` rate.
- **Subagent efficiency**: per-agent tool uses and duration from `subagent_completed`, plus subagent cost share via `query_source="subagent"`.
- Track these per change (CLAUDE.md version, subagent definition) as before/after deltas, not absolute numbers.

### Gaps
- I found no authoritative published benchmark values (for example, "good" rework rate for AI-assisted PRs) for individual developers.
- I did not research DORA-style AI-assistance research such as the DORA AI report. It could add external baselines.

## 5. Building a small eval set from real backlog tickets and re-running it after changes

### Takeaway
Follow Anthropic's recipe. Pick 20–50 real, closed tickets with known-good solutions. For each one, freeze the repo SHA, the ticket text and the grading tests. Run each through `claude -p --bare` with the configuration under test, in an isolated worktree, for k trials. Grade with tests first and an LLM rubric second, log cost and turns from the JSON output, read failing transcripts, and diff results whenever CLAUDE.md, prompts, MCP config or subagents change.

### Cited Findings
- 20–50 tasks from real failures and bug trackers is enough to start, because early changes have large effects — [Demystifying evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- Write unambiguous tasks with reference solutions, balance positive and negative cases, isolate each trial in a clean environment, and graduate saturated capability tasks into the regression suite — [Demystifying evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- `--bare` plus explicit `--append-system-prompt-file`, `--settings`, `--mcp-config` and `--agents` controls exactly which context loads. `--output-format json` gives `session_id` and `total_cost_usd`. `--json-schema` gives machine-parseable self-reports. `--max-budget-usd` caps spend — [Headless](https://code.claude.com/docs/en/headless)
- `system/init` lists `mcp_server_errors`, so the harness can fail fast if an MCP server didn't load — [Headless](https://code.claude.com/docs/en/headless)
- Transcripts for each trial can be found via `session_id` and read or exported for failure analysis — [Sessions](https://code.claude.com/docs/en/sessions)
- LangSmith datasets with bound evaluators, Braintrust experiments, and Langfuse/Phoenix datasets are hosted options for storing tasks and comparing runs — [LangSmith: Evaluate with OpenTelemetry](https://docs.langchain.com/langsmith/evaluate-with-opentelemetry); [Demystifying evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)

### Inferences
Minimal harness sketch for a junior engineer:
1. Make `evals/tasks/<ID>.yaml` with fields `repo_sha`, `ticket_text` (copied from Jira), `grade_cmd` (for example, `pytest tests/test_x.py`), `forbidden_paths` and `max_budget_usd`. Source 20–50 closed tickets, mixing easy and hard, and include "should refuse / should ask" cases.
2. For each task and each trial (k=3), run `git worktree add /tmp/t-$ID-$k $repo_sha`, then `cd` there and run `claude --bare -p "$ticket_text" --append-system-prompt-file ../CLAUDE.variant.md --agents ../agents.json --mcp-config ../mcp.json --permission-mode acceptEdits --max-budget-usd 2 --output-format json > out.json`.
3. Grade: run `grade_cmd` and record the exit code. Run `git diff --name-only` and check it against `forbidden_paths`. Optionally run an LLM rubric (a second `claude -p` with `--json-schema` returning `{score, reason, unknown}`).
4. Log one row per trial: task, variant, pass, cost (`total_cost_usd`), session_id, files touched and wall time.
5. Report pass@1, pass^3, mean cost per task and the forbidden-write count per variant. Read every failing transcript before trusting the delta.
6. Re-run the full set after any CLAUDE.md, subagent or MCP change. Keep the passing tasks as a regression gate in CI (for example, GitHub Actions with claude-code-action).
- Keep the Jira/MCP side read-only during evals, using mocks or a sandbox project, so eval runs don't mutate the real backlog. This is my inference, consistent with Anthropic's "isolate trials" advice.

### Gaps
- I found no official Anthropic template or repo for a "personal backlog eval harness". The sketch above is synthesized.
- I did not verify whether Harbor supports running Claude Code as the agent under test out of the box.
