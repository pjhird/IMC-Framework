# Claude Code Subagents and Multi-Agent Tradeoffs (as of Dec 2026)

Research date: 2026-12-08. Primary sources: code.claude.com/docs (current pages, which reference Claude Code versions up to about v2.1.317) and anthropic.com/engineering posts. cognition.ai and cognition.com could not be fetched from this research environment (network block), so Cognition claims come from search-result snippets and secondary summaries, and are flagged as such.

Version caveat for the report writer: Claude Code ships often and the docs carry many version notes (e.g. "v2.1.198+", "v2.1.296+"). Many 2025-era blog posts and tutorials are now out of date in specific ways (see "Outdated info" bullets below). Tell readers to run `claude --version` and treat the docs as the source of truth.

## 1. How subagents are defined, the /agents command, and how Claude decides to delegate

### Takeaway
A subagent is a Markdown file with YAML frontmatter. Only `name` and `description` are required. It lives in `.claude/agents/` (project), `~/.claude/agents/` (user), a plugin, managed settings, or the `--agents` CLI flag. Claude delegates on its own by matching the task against each `description`. You can also invoke one explicitly by name, @-mention, or `--agent`. In current versions `/agents` no longer opens a management UI: you edit the files directly or ask Claude to.

### Cited Findings
**What a subagent is**
- Subagents are "specialized assistants that run in their own context window." Use one when a side task would flood the main conversation with output you won't reference again. "the subagent does that work in its own context and returns only the summary." Its requests count toward the same usage limits as the main conversation. — [Claude Code docs: Subagents](https://code.claude.com/docs/en/sub-agents)

**Locations and priority** (when names collide, the higher-priority definition wins)
- 1. Managed settings (org-wide); 2. `--agents` CLI flag (session); 3. `.claude/agents/` (project); 4. `~/.claude/agents/` (all projects); 5. a plugin's `agents/` directory (lowest). — [Subagents](https://code.claude.com/docs/en/sub-agents)
- Project agents are found by walking up from the working directory to the repo root, and the closest definition wins. Both directories are scanned recursively. Identity comes only from the `name` field, not the filename. If two files in the same `.claude/agents/` declare the same name, only one loads. — [Subagents](https://code.claude.com/docs/en/sub-agents)
- Claude Code watches these directories, so "the next delegation uses the updated definition, with no restart needed." Exceptions: `--add-dir` directories and sessions started with `--disable-slash-commands`. — [Subagents](https://code.claude.com/docs/en/sub-agents)
- Name collisions across scopes resolve as managed > CLI flag > project > user > plugin for subagents. For skills the order is managed > user > project. — [Extend Claude Code (features overview)](https://code.claude.com/docs/en/features-overview)

**Frontmatter fields** (from [Subagents](https://code.claude.com/docs/en/sub-agents))
- Only `name` and `description` are required. Unknown fields are silently ignored. Run `claude --debug` and search for `does not recognize or apply` to catch typos (v2.1.296+).
- `name`: unique, up to 256 chars, no `:` (reserved for plugin scoping).
- `description`: "When Claude should delegate to this subagent." If all descriptions combined exceed 15,000 tokens, Claude Code shows a startup warning.
- `tools`: an allowlist. All tools are inherited if omitted. `disallowedTools`: a denylist. A specifier like `Bash(git push *)` still removes the whole tool.
- `model`: `sonnet`, `opus`, `haiku`, `fable`, a full model ID, or `inherit`.
- `permissionMode`: `default`, `acceptEdits`, `auto`, `dontAsk`, `bypassPermissions`, `plan`, or `manual`. Ignored for plugin subagents.
- `maxTurns`; `autoCompactWindow` (minimum 100000, v2.1.296+); `skills` (preloaded in full, up to 32); `mcpServers`; `hooks`; `memory` (`user`/`project`/`local`); `background`; `omitClaudeMd` (v2.1.271+); `effort`; `isolation: worktree`; `color`; `initialPrompt`; `experimental.cacheTtl`.
- A file is skipped, with the reason logged only under `--debug`, if any of these is true: it has no `name`; the opening `---` isn't on line 1; the name starts with `-` or contains `:`; `description` is missing; or the YAML is invalid. `claude plugin validate <dir>` checks a directory.
- Example: `name: code-reviewer` / `description: Reviews code for quality and best practices` / `tools: Read, Glob, Grep` / `model: sonnet`, followed by a system-prompt body.

**The /agents command**
- In current versions, `/agents` only prints a reminder to ask Claude or to edit `.claude/agents/` and `~/.claude/agents/` directly. "On Claude Code v2.1.197 and earlier, it opens an interactive wizard with a Running tab that lists live subagents and a Library tab for creating, editing, and deleting them." — [Subagents](https://code.claude.com/docs/en/sub-agents)
- **Outdated info flag:** the many 2025 tutorials that say "run /agents to create an agent via the wizard" describe the pre-v2.1.198 behavior. — [Subagents](https://code.claude.com/docs/en/sub-agents)
- The Task tool was renamed Agent in v2.1.63. `Task(...)` still works as an alias in permission rules. — [Subagents](https://code.claude.com/docs/en/sub-agents)

**How delegation is decided**
- "Claude decides delegation from the request, each subagent's `description`, and current context." To encourage automatic use, put phrases like "use proactively" in the description. — [Subagents](https://code.claude.com/docs/en/sub-agents)
- Explicit invocation options:
  - natural language ("Use the code-reviewer subagent to…")
  - an @-mention: `@"code-reviewer (agent)"` or `@agent-<name>`
  - a whole session as one agent: `claude --agent code-reviewer`, or `"agent": "code-reviewer"` in settings
  - With `--agent`, the custom prompt "replaces the default Claude Code system prompt entirely."
  - Source: [Subagents](https://code.claude.com/docs/en/sub-agents)
- Best practice from the docs: "Write descriptions that single out one subagent… Make each description specific enough to route to the right subagent." — [Subagents](https://code.claude.com/docs/en/sub-agents)
- In current versions Claude also delegates by default: "Broad codebase searches go to the built-in Explore agent. Side tasks get forked while fork mode is on (the default). The subagents it starts run in the background by default." — [Best practices](https://code.claude.com/docs/en/best-practices)

### Inferences
- When auditing custom agents, check: (a) whether the descriptions overlap, since overlap means unpredictable routing; (b) whether the `tools` lists are minimal; (c) misspelled frontmatter keys, which are silently ignored, so check with `claude --debug`; (d) whether any project agent shadows a user or built-in agent of the same name, e.g. a project `Explore` overrides the built-in.

### Gaps
- The docs don't publish the exact routing algorithm beyond "request + description + context." No quantitative data exists on how often auto-delegation picks the right agent.

## 2. Built-in subagents, and what "the 4 subagents Claude Code shows" likely are

### Takeaway
Current docs list seven built-ins: Explore, Plan, general-purpose, claude, statusline-setup, claude-code-guide, and web-fetch. Older versions and many third-party guides list four or five: general-purpose, Explore, Plan, statusline-setup, and later claude-code-guide. A list of "4 subagents" the user never wrote is almost certainly built-ins, or plugin agents, not user-defined ones. The panel/UI version and plugin list should be checked to confirm.

### Cited Findings
- Current built-ins, per [Subagents](https://code.claude.com/docs/en/sub-agents):
  - **Explore**: read-only search; has Bash and MCP but not Edit, Write, or NotebookEdit. Claude specifies a thoroughness level: quick, medium, or very thorough.
  - **Plan**: research during plan mode; same read-only tool set; "the main conversation remains read-only."
  - **general-purpose**: all tools; multi-step work needing both exploration and action; parent's model by default.
  - **claude**: a catch-all when no specialized agent fits.
  - **statusline-setup**: Sonnet; runs when you use `/statusline`.
  - **claude-code-guide**: Haiku; answers questions about Claude Code features.
  - **web-fetch**: Haiku, or the parent's model if Haiku isn't usable; reads web pages.
- Explore's model depends on how you connect. On a Claude subscription, Console account, or LLM gateway it runs on whatever the `opus` alias resolves to. On Bedrock, Google Cloud Agent Platform, Microsoft Foundry, Claude Platform on AWS, or a Claude apps gateway it runs on Fable. — [Subagents](https://code.claude.com/docs/en/sub-agents)
- **Outdated info / conflict:** third-party guides describe Explore as "runs on Haiku and is read-only" and list the built-ins as general-purpose, Plan, Explore, statusline-setup, and claude-code-guide. — [nikiforovall.blog](https://nikiforovall.blog/claude-code-rules/tips-and-tricks/built-in-agents), [amitkoth.com](https://amitkoth.com/claude-code-agent-types), [Piebald-AI system prompts](https://github.com/Piebald-AI/claude-code-system-prompts). This conflicts with the current docs, which say Explore uses the opus alias or Fable depending on connection. — [Subagents](https://code.claude.com/docs/en/sub-agents)
- Secondary sources say Explore and Plan are one-shot and return no agent ID, so they can't be resumed. — [search summary of third-party guides, e.g. nikiforovall.blog](https://nikiforovall.blog/claude-code-rules/tips-and-tricks/built-in-agents) (not confirmed in the official docs I read)
- Explore, Plan, and web-fetch skip CLAUDE.md. Explore and Plan also skip the git status snapshot. — [Subagents](https://code.claude.com/docs/en/sub-agents); [Features overview](https://code.claude.com/docs/en/features-overview)
- Ways to disable built-ins:
  - `Agent(Explore)` in `permissions.deny` blocks one built-in.
  - `Agent` in `permissions.deny` blocks all subagents.
  - `CLAUDE_CODE_DISABLE_EXPLORE_PLAN_AGENTS=1` removes Explore and Plan (v2.1.198+).
  - `CLAUDE_AGENT_SDK_DISABLE_BUILTIN_AGENTS=1` removes all built-ins in non-interactive mode and the SDK.
  - Source: [Subagents](https://code.claude.com/docs/en/sub-agents)
- The skills `agent:` field accepts built-ins "(`Explore`, `Plan`, `general-purpose`) or any custom subagent from `.claude/agents/`." — [Skills](https://code.claude.com/docs/en/skills)

### Inferences
- "4 subagents" most plausibly means general-purpose, Explore, Plan, and statusline-setup (the set in many mid/late-2025 builds and in the old `/agents` Library tab), or that set with claude-code-guide swapped in. Some of the seven current built-ins are context-specific (statusline-setup runs only via `/statusline`; web-fetch handles web reads), which may explain why a UI shows fewer than seven. Plugin-installed agents (namespaced `plugin:name`) are a second possibility. The junior engineer should check whether the names contain a `:`, which marks a plugin agent, and whether matching files exist in `.claude/agents/` or `~/.claude/agents/`.
- Built-ins should not be "audited away" lightly. Explore and Plan are what Claude Code uses by default for searches and plan mode. Disabling them pushes that work back into the main context or onto general-purpose.

### Gaps
- No official changelog entry was retrieved that gives the exact version history of the built-in list (when claude-code-guide, claude, and web-fetch were added, or whether an `output-style-setup` agent existed). This couldn't be confirmed from primary sources in the time available.

## 3. Context isolation, return path, cost, parallel/background, nesting, forks

### Takeaway
A normal subagent starts fresh. It gets its own system prompt, Claude's task message, CLAUDE.md (most agents), git status, and preloaded skills. It does not get the conversation history, and only its final result returns to the parent. A fork is the exception: it inherits the whole conversation and shares the parent's prompt cache. Subagents run in the background by default, can nest three levels deep, and at least 20 can run concurrently. They cost extra tokens and can be slower than doing the work inline.

### Cited Findings
**What a subagent sees**
- A non-fork subagent starts with:
  - its own system prompt plus environment details (not the Claude Code system prompt)
  - the task message Claude writes
  - CLAUDE.md, unless it's Explore, Plan, or web-fetch, or sets `omitClaudeMd`
  - a git status snapshot (skipped by Explore and Plan)
  - preloaded skills
  - a sibling roster when SendMessage is available
- It does not receive "your conversation history, invoked skills, or files already read." Output styles, auto memory, and the parent's context-window size also don't carry over.
- Source: [Subagents](https://code.claude.com/docs/en/sub-agents)

**What returns**
- Only the final summary returns, plus an agent ID. Background results arrive as "a completion notification in a later turn." — [Subagents](https://code.claude.com/docs/en/sub-agents)
- Anthropic's context-engineering post says sub-agents return "a condensed, distilled summary of its work (often 1,000-2,000 tokens)," giving "a clear separation of concerns." — [Effective context engineering for AI agents (Sep 29, 2025)](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)

**Cost and token implications**
- "What they cost you is mostly tokens, since every subagent sends its own requests… Sometimes it's time as well: a fresh subagent first has to gather context your conversation already had, so it can end up *slower* than doing the task where you are." — [Best practices](https://code.claude.com/docs/en/best-practices)
- "by default it's the same model (or a smaller one) on the same task. You get parallelism or a fresh pair of eyes out of it, but not a smarter answer." — [Best practices](https://code.claude.com/docs/en/best-practices)
- Prompt cache lifetimes: subscriptions get about an hour; API keys, cloud providers, and usage credits get five minutes; "Subagents get five minutes unless you change it." — [Best practices](https://code.claude.com/docs/en/best-practices). `subagentPromptCacheTtl` can set it to `1h`, and 1-hour cache writes are billed at a higher rate. — [Agent teams](https://code.claude.com/docs/en/agent-teams)
- `/usage` on Pro, Max, Ultra, Team, and Enterprise attributes recent usage to skills, subagents, plugins, and MCP servers. "Every subagent, and every agent a dynamic workflow spawns, sends its own requests on top of the main conversation's." — [Manage costs](https://code.claude.com/docs/en/costs)
- **Outdated advice (per Anthropic's own docs):** the docs list "Use subagents to protect your context window" as dropped advice: "Running out of context is rarely the problem anymore. Subagents are still great for parallel work, keeping noisy output out of your way, and independent review, but each of those costs extra tokens." They also list "Delegate to a subagent for a better answer" as dropped: "Handing the same task to a subagent doesn't make the answer any better. A fresh reviewer does help, because it hasn't seen your reasoning." The given reason is that "Most current models have a 1M-token window and compaction happens on its own." — [Best practices](https://code.claude.com/docs/en/best-practices)

**Foreground vs background**
- Foreground blocks the main conversation, and permission prompts pass through to you. Background runs concurrently, and its prompts surface in the main session naming the subagent. By default, subagents Claude spawns from the main conversation start in the background. `CLAUDE_CODE_FORK_SUBAGENT=0` lets Claude wait. Ctrl+B backgrounds a waiting task. `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` forces waiting. — [Subagents](https://code.claude.com/docs/en/sub-agents)
- Background subagents get a reduced built-in tool set. MCP, Read, Grep, Glob, Bash, Edit, Write, WebFetch, WebSearch, Skill, SendMessage, and others are kept. "Most other built-in tools are removed without error." — [Subagents](https://code.claude.com/docs/en/sub-agents)

**Nesting, concurrency, resuming**
- Subagents can spawn subagents "up to three layers below the main conversation" by default. At the limit the Agent tool is withheld. `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` changes the depth, and `1` turns nesting off. — [Subagents](https://code.claude.com/docs/en/sub-agents)
- At least 20 subagents can run at once by default. `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS` changes this (v2.1.217+). The limit doesn't cap total spawns. — [Subagents](https://code.claude.com/docs/en/sub-agents)
- **Outdated info flag:** older guidance said subagents could not spawn subagents. Current docs allow three levels. — [Subagents](https://code.claude.com/docs/en/sub-agents)
- Resuming: each invocation is a new instance. To continue one, use SendMessage with its agent ID or name, and its full history is kept. Transcripts are stored at `~/.claude/projects/{project}/{sessionId}/subagents/agent-{agentId}.jsonl` and deleted after `cleanupPeriodDays` (default 30). — [Subagents](https://code.claude.com/docs/en/sub-agents)

**Forks**
- "A fork is a subagent that inherits the entire conversation so far instead of starting fresh." Use one when a fresh subagent would need too much background, or to try several approaches from the same starting point. The fork's tool calls stay out of the parent, and only its final result comes back. — [Subagents](https://code.claude.com/docs/en/sub-agents)
- Forks share the parent's prompt cache: "a fork costs less than a fresh subagent for tasks that need the same context." A fork can't spawn further forks. Forks can use `isolation: "worktree"`. `/subtask <task>` starts one manually. Fork mode is on by default from v2.1.302 (and in interactive terminals from v2.1.232). Turn it off with `"Agent(fork)"` in deny rules or `CLAUDE_CODE_FORK_SUBAGENT=0`. — [Subagents](https://code.claude.com/docs/en/sub-agents)
- Skills with `context: fork` do not fork the conversation, despite the name: "Despite the name, a skill with `context: fork` doesn't run in a fork of the current conversation… When the task depends on that history, fork the conversation instead." — [Skills](https://code.claude.com/docs/en/skills)

### Inferences
- The cost picture is three-way:
  - Fresh subagent: separate cache and must re-gather context. Cheap for the main context, potentially expensive overall.
  - Fork: reuses cache and context. Cheaper when the task needs that context, but it also carries conversation noise.
  - Inline: no overhead, but output stays in the main context for every later turn.
- The two big wins are verbose output (test runs, log scans, wide searches) and independent review.

### Gaps
- No official per-subagent token-overhead number (e.g., "a fresh Explore call costs N tokens on average") was found.

## 4. Tool scoping and model choice as levers

### Takeaway
`tools` and `disallowedTools` give enforced capability limits, which is stronger than prompt instructions. `model` (e.g. `haiku` for simple lookups) and `effort` are the main cost levers. Permission mode is mostly inherited from the parent, so a subagent's own `permissionMode` often doesn't apply.

### Cited Findings
- "Give a custom subagent in `.claude/agents/` only `tools: Read, Grep, Glob`. Now it's a reviewer that can't edit anything, and that limit is enforced by Claude Code rather than requested in a prompt." — [Best practices](https://code.claude.com/docs/en/best-practices)
- "Set `model: haiku` in a subagent's definition if its work is simple, like collecting the files that import a module or checking links in the docs… Haiku costs a lot less per request." — [Best practices](https://code.claude.com/docs/en/best-practices); "For simple subagent tasks, specify `model: haiku`." — [Manage costs](https://code.claude.com/docs/en/costs)
- Model precedence:
  1. the per-invocation `model` parameter
  2. the definition's `model`, including `inherit`
  3. `CLAUDE_CODE_SUBAGENT_MODEL`
  4. the parent's model
  - `CLAUDE_CODE_SUBAGENT_MODEL` alone doesn't change Explore or Plan. Adding `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` (v2.1.257+) forces one model on every subagent.
  - Family aliases may resolve to the parent's exact version, so use a full model ID to pin a version.
  - Source: [Subagents](https://code.claude.com/docs/en/sub-agents)
- "A switch to Opus also applies to the subagents that inherit your session's model." — [Manage costs](https://code.claude.com/docs/en/costs)
- Effort can be set per definition (`effort`) or per invocation (v2.1.292+). `CLAUDE_CODE_EFFORT_LEVEL` overrides it. — [Subagents](https://code.claude.com/docs/en/sub-agents)
- Permission inheritance: "If the main conversation is in `bypassPermissions`, `acceptEdits`, or auto mode, the subagent runs in that mode and ignores its own `permissionMode`." Plan mode also propagates. — [Subagents](https://code.claude.com/docs/en/sub-agents)
- For finer control than `tools`, a `PreToolUse` hook in frontmatter can block, e.g., SQL write statements (exit code 2). The docs call the prompt the policy and the hook a "backstop." — [Subagents](https://code.claude.com/docs/en/sub-agents)
- The docs' own example code-reviewer includes Bash, and the docs note it "can change files through Bash." Read-only by prompt is not read-only by capability. — [Subagents](https://code.claude.com/docs/en/sub-agents)
- In Anthropic's research system, the lead was Opus 4 and the subagents were Sonnet 4. "Upgrading to Sonnet 4 gave a larger gain than doubling the token budget on Sonnet 3.7." — [How we built our multi-agent research system (Jun 13, 2025)](https://www.anthropic.com/engineering/multi-agent-research-system)

### Inferences
- Audit checklist:
  - Does any "reviewer" or "explorer" have Edit, Write, or unrestricted Bash? If so it isn't truly read-only.
  - Does any agent omit `tools`? Then it inherits everything, including MCP.
  - Is an expensive model used for mechanical lookups?
  - Does the team rely on `permissionMode` in a definition that will be overridden by the parent's mode?

### Gaps
- No published benchmark compares Haiku and Sonnet/Opus subagent quality for code exploration specifically.

## 5. Anthropic's and Cognition's guidance on multi-agent systems

### Takeaway
Anthropic's evidence says multi-agent setups pay off for breadth-first, parallelizable, read-heavy work: research improved 90.2% at roughly 15x the tokens of a chat. They pay off poorly for tightly coupled tasks like most coding. Anthropic also says to start with the simplest solution. Cognition argued in June 2025 against multi-agent systems because of context fragmentation and conflicting implicit decisions. In April 2026 it narrowed that to: extra agents contributing intelligence (e.g. review) works, while parallel writers still don't. The two positions converge on "parallel readers and reviewers, a single writer."

### Cited Findings
**Anthropic, "How we built our multi-agent research system" (June 13, 2025)** — [link](https://www.anthropic.com/engineering/multi-agent-research-system)
- Token cost: agents use about 4x the tokens of chat interactions, and "multi-agent systems use about 15× more tokens than chats."
- Token usage alone explains 80% of performance variance on BrowseComp. Tool calls and model choice bring the explained total to 95%.
- An Opus 4 lead with Sonnet 4 subagents "outperformed single-agent Claude Opus 4 by 90.2% on our internal research eval."
- Where multi-agent fits: breadth-first queries, heavy parallelization, information exceeding one context window, many complex tools. Poor fit: tasks needing shared context or many inter-agent dependencies. "most coding tasks involve fewer truly parallelizable tasks than research," and agents aren't yet good at real-time coordination and delegation. The task's value must justify the roughly 15x cost.
- Parallelism: 3-5 subagents in parallel, each using 3+ tools in parallel, "cut research time by up to 90% for complex queries."
- Delegation lessons: each subagent needs an objective, an output format, tool and source guidance, and task boundaries, because vague instructions caused duplicated work. Effort-scaling rules: 1 agent with 3-10 calls for simple facts; 2-4 subagents with 10-15 calls each for comparisons; 10+ for complex research. Early versions spawned 50 subagents for simple queries.
- Synchronous limits: the lead waits for each batch, can't steer subagents, subagents can't coordinate, and one slow subagent blocks the rest.

**Anthropic, "Building effective agents" (Dec 19, 2024; Erik S. and Barry Zhang)** — [link](https://www.anthropic.com/engineering/building-effective-agents)
- "we recommend finding the simplest solution possible, and only increasing complexity when needed." Add complexity "only when it demonstrably improves outcomes."
- Orchestrator-workers: "a central LLM dynamically breaks down tasks, delegates them to worker LLMs, and synthesizes their results." It is suited "for complex tasks where you can't predict the subtasks needed."
- Parallelization comes in two forms: sectioning (independent subtasks) and voting (the same task run multiple times).
- "Agentic systems often trade latency and cost for better task performance"; agents mean "higher costs, and the potential for compounding errors."

**Anthropic, "Effective context engineering for AI agents" (Sep 29, 2025)** — [link](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- Context rot: as context grows, "the model's ability to accurately recall information from that context decreases."
- There are three long-horizon techniques:
  - Compaction: "the first lever"; risks losing "subtle but critical context."
  - Structured note-taking: e.g. NOTES.md or a to-do list.
  - Sub-agents: best where "parallel exploration pays dividends"; returns of about 1,000-2,000 tokens.

**Cognition (Walden Yan), "Don't Build Multi-Agents" (June 2025)** — primary page unreachable from this environment. Claims below are from search snippets and secondary summaries.
- Principle 1: "Share context, and share full agent traces, not just individual messages." The Flappy Bird example shows that copying the original task to subagents isn't enough: they misinterpret it and produce pieces that don't fit together. — [search snippet of cognition.ai/blog/dont-build-multi-agents](https://cognition.ai/blog/dont-build-multi-agents); [jxnl.co summary](https://jxnl.co/writing/2025/09/11/why-cognition-does-not-use-multi-agent-systems/)
- Principle 2 ("actions carry implicit decisions"): parallel agents make conflicting implicit decisions that create integration problems. The exact wording was not verified. — [jxnl.co summary](https://jxnl.co/writing/2025/09/11/why-cognition-does-not-use-multi-agent-systems/); [Devin context-engineering principles summary](https://agentic-ai.readthedocs.io/en/latest/ContextEngineering/devin/)
- The essay's recommendation is commonly summarized as a single-threaded linear agent, with a compression model for very long tasks. This comes from secondary sources and wasn't verified against the original.

**Cognition (Walden Yan), "Multi-Agents: What's Actually Working" (April 22, 2026)** — [cognition.com/blog/multi-agents-working](https://cognition.com/blog/multi-agents-working), via search snippets; [ZenML summary](https://www.zenml.io/llmops-database/multi-agent-systems-in-production-code-generation-and-review-at-scale)
- The original observations still hold for parallel-writer swarms, which still see little real adoption. What works is a narrower class: "multiple agents contributing intelligence to a task while writes stay single-threaded." The example is Devin writing code while a separate Devin Review agent reviews it. Also: "share as much context as possible between the agents… same sources of information… todo list, plan files… same priors."

### Inferences
- Anthropic and Cognition agree more than the "debate" framing suggests. Both say coding has a lot of shared state and few independent subtasks, so multi-agent pays off mainly for read-heavy fan-out (search, research, review) and adversarial or independent verification, not for splitting one change across parallel writers.
- The 15x figure applies to Anthropic's research system, not to Claude Code subagents. Agent teams have their own figure of about 7x, quoted in section 7. Treat both as orders of magnitude, not as cost estimates for a given repo.

### Gaps
- Cognition primary texts couldn't be fetched (cognition.ai and cognition.com are blocked by the network policy here), so the exact quotes for Principle 2 and the recommendations are unverified. To quote Cognition directly, the network needs to allow those hosts.
- No controlled study was found measuring subagent versus single-agent outcomes for Claude Code coding tasks specifically.

## 6. Recommended patterns and anti-patterns for subagents in coding workflows

### Takeaway
Good patterns:
- read-only explorers and searchers
- independent reviewers that never saw the writing (with tools limited to Read/Grep/Glob)
- runners for verbose tasks (tests, logs)
- parallel independent investigations

Anti-patterns:
- overlapping or duplicate roles with vague descriptions
- parallel writers editing the same files
- delegating just to get a "better answer"
- reviewers told to find problems without scope (they will invent some)
- spawning many agents for simple tasks

### Cited Findings
- When subagents pay off, per the docs:
  - running independent work at the same time
  - keeping long output (test runs, wide searches) out of the main conversation
  - "Getting a reviewer that hasn't seen how the code was written"
  - "Giving a task fewer tools than the main session has, like a reviewer that can read but not edit"
  - Source: [Best practices](https://code.claude.com/docs/en/best-practices)
- `/code-review` "reviews the diff in a fresh subagent that never saw your conversation. It isn't swayed by the reasoning that produced the code." — [Best practices](https://code.claude.com/docs/en/best-practices)
- Scope reviewers: "Don't drop the `skip style` part of that prompt. A reviewer that's asked to find problems will always find *something*. If you fix every finding, you end up with extra abstraction layers and tests for cases that can't happen." — [Best practices](https://code.claude.com/docs/en/best-practices)
- The sample reviewer agent has `tools: Read, Grep, Glob`. Its description is "Reviews changed files against the spec they were built from. Use after implementing a feature, before opening the PR." It reports only gaps that affect correctness. — [Best practices](https://code.claude.com/docs/en/best-practices)
- Doc best practices: design focused subagents, "each subagent should excel at one specific task"; write descriptions that single out one subagent; limit tool access; check agents into version control. — [Subagents](https://code.claude.com/docs/en/sub-agents)
- Delegate verbose operations: "Running tests, fetching documentation, or processing log files… Delegate these to subagents so the verbose output stays in the subagent's context while only a summary returns." Also ask for short summaries back. — [Manage costs](https://code.claude.com/docs/en/costs); [Best practices](https://code.claude.com/docs/en/best-practices)
- Parallel writers: "Two teammates editing the same file leads to overwrites. Break the work so each teammate owns a different set of files." For "sequential tasks, same-file edits, or work with many dependencies, a single session or subagents are more effective." — [Agent teams](https://code.claude.com/docs/en/agent-teams). For separate pieces of work, "give each its own checkout so the edits can't collide" (`claude -w`, worktrees). — [Best practices](https://code.claude.com/docs/en/best-practices). Subagents can also set `isolation: worktree`. — [Subagents](https://code.claude.com/docs/en/sub-agents)
- Over-spawning: early Anthropic research agents "spawned 50 subagents for simple queries," and vague task descriptions caused duplicated work. — [Multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system)
- Competing-hypotheses debugging, where agents try to disprove each other, counters anchoring: "Sequential investigation suffers from anchoring." — [Agent teams](https://code.claude.com/docs/en/agent-teams)
- Writes should stay single-threaded while extra agents contribute review and intelligence. — [Cognition, Multi-Agents: What's Actually Working (Apr 2026), via snippets](https://cognition.com/blog/multi-agents-working)

### Inferences
- Audit rubric for each custom subagent:
  1. Does it have one clear job, distinct from the built-ins? A custom "explorer" usually duplicates Explore. A custom "do anything" agent duplicates general-purpose.
  2. Is its description specific and non-overlapping?
  3. Is it read-only by `tools`, not just by prompt?
  4. Does it run on a model that fits the job?
  5. Does it write files that another agent or the main thread also writes? If so, add worktree isolation or serialize.
  6. Does its prompt say what to return and what to skip?
  7. Is it actually used? Check the subagent share in `/usage`.
- "Planner/architect/implementer/tester/reviewer" role-play pipelines are the pattern Cognition and Anthropic most caution against for coding: sequential, shared-state work split across context-isolated agents.

### Gaps
- No empirical data was found on failure rates of parallel subagent writers in Claude Code specifically.

## 7. Alternatives: skills, slash commands, agent teams, hooks, workflows

### Takeaway
- Use a **skill** for reusable instructions or knowledge in the current context. Slash commands are now skills.
- Use a **hook** for deterministic enforcement at zero context cost.
- Use **CLAUDE.md** for always-on rules.
- Use **agent teams** (experimental) when workers must talk to each other.
- Use **dynamic workflows** when work outgrows a handful of subagents.
- A subagent is the right tool only when you need isolated context, parallelism, a fresh reviewer, or narrower tools.

### Cited Findings
- Skill vs subagent: skills are "Reusable instructions, knowledge, or workflows" that add to the main window. Subagents are an "Isolated worker with its own context." "Use a subagent when you need context isolation or when your context window is getting full." They combine: subagents can preload skills (`skills:`), and skills can run in a subagent via `context: fork`. — [Features overview](https://code.claude.com/docs/en/features-overview)
- Skills with `context: fork` plus `agent: Explore|Plan|general-purpose|<custom>` run the SKILL.md as the subagent's task. This "only makes sense for skills with explicit instructions." — [Skills](https://code.claude.com/docs/en/skills)
- Slash commands: "Custom commands have been merged into skills." `.claude/commands/` files still work but are "the older format… Prefer a skill for new work." — [Skills](https://code.claude.com/docs/en/skills). **Outdated info flag:** tutorials treating slash commands as a separate feature from skills predate this merge.
- Hook vs skill: hooks fire deterministically on lifecycle events with "Zero [context cost] unless the hook returns output." "Put guardrails in hooks. An instruction like 'never edit `.env`'… is a request, not a guarantee. A `PreToolUse` hook that blocks the edit is enforcement." Hooks can also run a subagent. — [Features overview](https://code.claude.com/docs/en/features-overview)
- When to add each feature: "A side task floods your conversation with output you won't reference again → Route it through a subagent"; "You want something to happen every time without asking → Write a hook"; "You paste the same playbook… for the third time → Capture it as a skill." — [Features overview](https://code.claude.com/docs/en/features-overview)
- Context cost by feature:
  - CLAUDE.md: every request
  - Skills: descriptions on every request, full content when used
  - Subagents: "Isolated from main session"
  - Hooks: zero
  - Source: [Features overview](https://code.claude.com/docs/en/features-overview)
- Hooks as cost reducers: a hook can grep a 10,000-line log for `ERROR`, "reducing context from tens of thousands of tokens to hundreds". Often this is cheaper than spawning a subagent for the same job. — [Manage costs](https://code.claude.com/docs/en/costs)
- Agent teams: experimental and off by default (`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`).
  - In a team, teammates are full Claude Code sessions that message each other and share a task list.
  - Subagents vs teams: subagents are "Best for: Focused tasks where only the result matters", at "Lower" token cost. Teams are "Complex work requiring discussion and collaboration", at "Higher" cost.
  - Recommended size is 3-5 teammates.
  - Teams can't nest, and only one team is allowed per session.
  - Enabling teams changes delegation: a subagent that Claude names launches as a teammate.
  - Source: [Agent teams](https://code.claude.com/docs/en/agent-teams)
- "Agent teams use approximately 7x more tokens than standard sessions when teammates run in plan mode." — [Manage costs](https://code.claude.com/docs/en/costs)
- Dynamic workflows: "Script Claude writes that runs many subagents in the background," for "Work that outgrows a handful of subagents, or findings you want cross-checked." With subagents, Claude decides turn by turn. In a workflow, the script decides. — [Features overview](https://code.claude.com/docs/en/features-overview)
- Cross-session messaging and manual git worktrees are lighter alternatives to teams. — [Agent teams](https://code.claude.com/docs/en/agent-teams); [Features overview](https://code.claude.com/docs/en/features-overview)

### Inferences
- Many custom subagents in the wild are really skills in disguise: a checklist or playbook that doesn't need isolation. Converting these to skills, or to `context: fork` skills, reduces both routing confusion and token cost. Rules framed as "the agent must never…" belong in hooks or deny rules, not in subagent prompts.

### Gaps
- No primary-source quantitative comparison was found for subagent and skill token cost on the same task.
