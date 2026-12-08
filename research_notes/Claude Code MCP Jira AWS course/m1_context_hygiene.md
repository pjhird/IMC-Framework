# Context Hygiene and End-to-End Task Loops in Claude Code (state as of December 2026)

Scope note: The primary sources are the live Claude Code docs at code.claude.com (fetched 2026-12-08) and the Claude Code changelog (latest entries v2.1.334 to v2.1.339, December 1 to 7, 2026). The original April 2025 engineering post "Claude Code: Best practices for agentic coding" (anthropic.com/engineering/claude-code-best-practices) now returns a **308 permanent redirect** to the docs page code.claude.com/docs/en/best-practices ([redirect observed](https://www.anthropic.com/engineering/claude-code-best-practices)). The docs page has been rewritten, and some well-known 2025 advice is now explicitly listed as obsolete (see Q6). Treat any course material built on the 2025 post as possibly outdated.

## Q1. Plan mode, /clear, /compact (and auto-compaction), /context, /rewind and checkpoints: what they are, and when Anthropic recommends using them

### Takeaway
In late 2026 the defaults do most of the work. Sessions start in auto mode, compaction runs on its own (near 400K tokens on 1M-window models), and Claude delegates to subagents by itself. You still steer by hand: `/clear` between unrelated tasks (each Jira ticket gets a fresh session), `/compact <focus>` before switching phases, `/rewind` (Esc Esc) to undo a bad direction, plan mode when you want to review a plan before anything touches disk, and `/context` to see what is eating the window.

### Cited Findings
**Plan mode**
- Plan mode "tells Claude to research and propose changes without making them. Claude reads files, runs shell commands to explore, and writes a plan, but does not edit your source." Edits stay blocked until you approve the plan. The exception is interactive terminal sessions with bypass permissions available, where "Plan mode's blocks don't hold there, so don't rely on them." — [Permission modes](https://code.claude.com/docs/en/permission-modes)
- How to enter it: `Shift+Tab` cycles default → acceptEdits → plan (auto appears when available). You can also prefix a single prompt with `/plan` (for example `/plan fix the auth bug`), start with `claude --permission-mode plan`, or set `defaultMode: "plan"` in `.claude/settings.json`. The status bar shows `⏸ plan mode on`. — [Permission modes](https://code.claude.com/docs/en/permission-modes); [Commands](https://code.claude.com/docs/en/commands)
- The mode table lists plan mode as best for "Exploring a codebase before changing it". The common-workflows page says "For changes you want to review before they touch disk, switch to plan mode." — [Permission modes](https://code.claude.com/docs/en/permission-modes); [Common workflows](https://code.claude.com/docs/en/common-workflows)
- Approval options: "Yes, and use auto mode", "Yes, manually approve edits", or "No, keep planning". `Ctrl+G` opens the plan in your editor so you can change it before Claude proceeds. Setting `showClearContextOnPlanAccept: true` adds an option that approves the plan and clears the planning context. This option has been hidden by default since v2.1.81 (March 2026). — [Permission modes](https://code.claude.com/docs/en/permission-modes); [Changelog](https://code.claude.com/docs/en/changelog)
- In plan mode, shell commands go through the auto-mode classifier when `useAutoModeDuringPlan` is on (the default). Otherwise, commands outside the read-only set prompt for approval. — [Permission modes](https://code.claude.com/docs/en/permission-modes)
- The plan Claude wrote in plan mode is "Re-injected from disk" after compaction. — [Context window](https://code.claude.com/docs/en/context-window)
- The `opusplan` model alias uses Opus in plan mode and switches to Sonnet for execution. — [Model config](https://code.claude.com/docs/en/model-config)

**/clear**
- `/clear [name]` starts "a new conversation with empty context." Passing a name labels the old conversation in the `/resume` picker. — [Commands](https://code.claude.com/docs/en/commands)
- Recommended use: "`/clear` between unrelated tasks. It costs nothing, and it means the next task doesn't keep paying for the previous one's history." — [Best practices](https://code.claude.com/docs/en/best-practices)
- The "two failed corrections" rule: "after two failed corrections run `/clear` and write a better prompt instead of a third… a third correction mostly adds to a conversation that already contains two failed attempts for Claude to keep re-reading." — [Best practices](https://code.claude.com/docs/en/best-practices)
- You can undo a /clear. Since v2.1.191 (June 2026), the rewind menu shows a `/resume <session-id> (previous session)` entry that restores the pre-/clear conversation within the same process. — [Checkpointing](https://code.claude.com/docs/en/checkpointing); [Changelog](https://code.claude.com/docs/en/changelog)

**/compact and auto-compaction**
- `/compact [instructions]` frees up context "by summarizing the conversation so far" and accepts optional focus instructions. — [Commands](https://code.claude.com/docs/en/commands)
- Guidance: use "`/compact` with a focus, like `/compact keep the API changes and the test commands`. On a long session `/compact` is itself a big request, since it reads the whole conversation to summarize it, and even more so once the cache has expired." — [Best practices](https://code.claude.com/docs/en/best-practices)
- Compact with a focus "before starting a long new task. The summary keeps what you choose instead of what the automatic pass guesses is important." — [Context window](https://code.claude.com/docs/en/context-window)
- Default thresholds:
  - Current native-1M models (the Fable models, Sonnet 5 and later, Haiku 5.5, Opus 4.7 and later) use `auto`, which is 400K. "On `auto` at 400K, compaction runs at about 367K tokens."
  - `/autocompact 1M` raises the window, and compaction then runs at about 967K.
  - Sonnet 4.6 and Opus 4.6 without extended context compact at 200K.
  — [Model config](https://code.claude.com/docs/en/model-config)
- How to change the auto-compact window:
  - `/autocompact <tokens|auto>` saves the value per model in `modelSettings`.
  - The `autoCompactWindow` setting applies to all models.
  - `--autocompact` sets it for one launch.
  - `CLAUDE_CODE_AUTO_COMPACT_WINDOW` sets it for scripts and cloud environments. This variable takes precedence over the others.
  — [Model config](https://code.claude.com/docs/en/model-config)
- The 400K default rolled out in v2.1.334 (December 2026): "Auto-compact's per-model setting moves to about 400K on most current 1M-context models". — [Changelog](https://code.claude.com/docs/en/changelog)
- What survives compaction:
  - Re-injected from disk: the system prompt, project-root CLAUDE.md, unscoped rules, auto memory, and the plan-mode plan.
  - Skill descriptions are rebuilt (v2.1.304+).
  - Path-scoped rules and nested CLAUDE.md files reload only on demand.
  - Up to 5 recently modified files are re-read. Files over 5K tokens come back as path references only.
  - Invoked skill bodies are re-injected, capped at 5K tokens per skill and 25K total.
  - Context that hooks added earlier is only summarized.
  - `SessionStart` hooks with the `compact` matcher run again.
  — [Context window](https://code.claude.com/docs/en/context-window)
- "If a rule must persist across compaction, drop the `paths:` frontmatter or move it to the project-root CLAUDE.md." "Put the most important instructions near the top of `SKILL.md`" (truncation keeps the start). — [Context window](https://code.claude.com/docs/en/context-window)
- Idle compaction: "On the one-hour cache, a session past about 200K tokens that sits idle is compacted shortly before the cache expires, so after lunch you continue from a summary." — [Best practices](https://code.claude.com/docs/en/best-practices)

**/context**
- `/context [all]` shows usage "as a colored grid" with "optimization suggestions for context-heavy tools, memory bloat, and capacity warnings". `/context all` lists the loaded **Memory files**, so you can confirm a CLAUDE.md actually loaded. — [Commands](https://code.claude.com/docs/en/commands); [Memory](https://code.claude.com/docs/en/memory)
- Recent changes:
  - v2.1.334 (December 2026): the status line's `used_percentage` counts against the auto-compact window, like `/context` does.
  - v2.1.335: the "Autocompact is thrashing" error now names instruction files such as CLAUDE.md when they are the largest consumer.
  — [Changelog](https://code.claude.com/docs/en/changelog)
- For cost diagnosis, `/usage` "is the first place to look". It breaks usage down by skill, subagent, plugin and MCP server, and flags long-context or cache-miss patterns once one passes 10% of usage. — [Best practices](https://code.claude.com/docs/en/best-practices)

**/rewind and checkpoints**
- "Every prompt you send that starts a turn creates a new checkpoint." File snapshots are kept for the 100 most recent checkpoints. Checkpoints persist across `--resume` and are deleted after about 30 days (`cleanupPeriodDays`). — [Checkpointing](https://code.claude.com/docs/en/checkpointing)
- `/rewind` (aliases `/checkpoint` and `/undo`), or Esc twice on an empty prompt, opens a menu with these actions:
  - Restore code and conversation
  - Restore conversation
  - Restore code
  - Summarize from here
  - Summarize up to here
  — [Checkpointing](https://code.claude.com/docs/en/checkpointing); [Commands](https://code.claude.com/docs/en/commands)
- Recommended uses: "low-risk to try the bolder approach first and rewind if it doesn't work out". The menu "can also summarize part of the conversation when it has gone stale". — [Best practices](https://code.claude.com/docs/en/best-practices)
- Limitations:
  - "A file that only Bash commands changed isn't tracked."
  - Subagent edits are generally not restored. This includes background forked skills and background `/code-review --fix`.
  - External edits to tracked files can be lost on restore.
  - Symlinked and hard-linked paths are skipped.
  - "Checkpoints… work alongside git rather than replacing it."
  — [Checkpointing](https://code.claude.com/docs/en/checkpointing); [Best practices](https://code.claude.com/docs/en/best-practices)
- Related controls:
  - `/branch` forks the conversation so you can try another direction while keeping the original.
  - `/btw` asks a side question "without adding to the conversation".
  - `/rename` plus `claude --resume <name>` lets you continue multi-day work, checkpoints included.
  — [Commands](https://code.claude.com/docs/en/commands); [Best practices](https://code.claude.com/docs/en/best-practices)

### Inferences
- For a Jira-ticket workflow, a clean loop looks like this:
  1. Run `/clear` (or start a new session or worktree) per ticket.
  2. Optionally run `/plan` with the ticket's acceptance criteria and review the plan with `Ctrl+G`.
  3. Implement in auto or acceptEdits mode.
  4. Use `/compact keep <ticket id, acceptance criteria, test commands>` if the session runs long.
  5. Use `/rewind` for failed experiments. Commit to git at milestones, because Bash-driven changes (for example `sam build`, `cdk synth`, codegen) are not checkpointed.
- Instructions given only in chat (for example "don't touch the prod stack") disappear in compaction. Durable constraints belong in CLAUDE.md, deny rules, or hooks.

### Gaps
- The docs give no explicit "always use plan mode for X-sized tasks" rule in late 2026. The guidance is softer than the 2025 post's explore → plan → code → commit sequence.
- I found no official figure for the per-file size limit on path-scoped rules or nested CLAUDE.md. The docs mention it exists but I did not retrieve the number.

## Q2. How to structure CLAUDE.md (project, user, nested, imports) and memory: what goes in, what stays out, and how big it should be

### Takeaway
Keep each CLAUDE.md under about 200 lines, and only write down what Claude cannot learn by reading the repo. That means exact build, test, typecheck and lint commands, misleading spots in the code, decisions made outside the repo, and anything you've corrected twice. Move part-of-codebase rules to `.claude/rules/` with `paths:`, move procedures to skills, and move hard rules to hooks or deny rules. Auto memory (Claude-written `MEMORY.md`, first 200 lines or 25KB loaded) is on by default and holds learned preferences.

### Cited Findings
- Locations, listed in load order from broadest to most specific:

  | Scope | Location |
  | :- | :- |
  | Managed policy | `/etc/claude-code/CLAUDE.md` on Linux, or the `claudeMd` key in managed settings |
  | User | `~/.claude/CLAUDE.md` |
  | Project | `./CLAUDE.md` or `./.claude/CLAUDE.md` |
  | Local (gitignored) | `./CLAUDE.local.md` |

  Files are concatenated, not overridden. Files closer to the working directory are read last. — [Memory](https://code.claude.com/docs/en/memory)
- Ancestor-directory CLAUDE.md files load at launch. Subdirectory CLAUDE.md files load on demand when Claude reads, writes or edits a file in that subdirectory. — [Memory](https://code.claude.com/docs/en/memory)
- Imports: `@path/to/file` syntax. Relative paths resolve from the importing file, and imports can nest up to "a maximum depth of four hops". Imports inside backticks or code blocks are not expanded. External imports trigger a one-time approval dialog. — [Memory](https://code.claude.com/docs/en/memory)
- "**Size**: target under 200 lines per CLAUDE.md file. Longer files consume more context and reduce adherence… Imports help you organize a long file but don't reduce its context cost." Claude Code warns at startup and in `/status` when files exceed the recommended length or their combined total is too large. It skips files over 4 MiB. — [Memory](https://code.claude.com/docs/en/memory)
- What to include, per best practices:
  - "the exact test, typecheck, and lint commands, and how to run a single test file"
  - "Places where the code is misleading"
  - "Decisions that aren't in the repo"
  - "Anything you've had to correct twice already"

  Test before writing anything down: "Could it find this by reading the code? Would it actually go and look? If both are yes, leave it out." — [Best practices](https://code.claude.com/docs/en/best-practices)
- When to add to it: "Claude makes the same mistake a second time", a code review catches something, you repeat a correction from last session, or a new teammate would need the same context. — [Memory](https://code.claude.com/docs/en/memory)
- Write instructions concrete enough to verify: "Run `npm test` before committing" rather than "Test your changes". Contradictions lead Claude to "pick one arbitrarily". — [Memory](https://code.claude.com/docs/en/memory)
- What NOT to include:
  - Architecture or file-layout descriptions: "Claude reads the repo itself." This is listed under "What you can stop doing".
  - `/doctor` trims "directory layouts, dependency lists, and architecture overviews" and "keeps pitfalls, rationale, and conventions that differ from tool defaults."
  — [Best practices](https://code.claude.com/docs/en/best-practices); [Memory](https://code.claude.com/docs/en/memory)
- Emphasis: "If Claude keeps ignoring a line that *is* in `CLAUDE.md`, adding IMPORTANT probably won't fix it. Either the file has grown long enough that the line gets lost, or the line is a rule that can't have exceptions, in which case it belongs in a hook." — [Best practices](https://code.claude.com/docs/en/best-practices)
- `.claude/rules/*.md`:
  - Rules without `paths:` load at launch.
  - Rules with `paths:` globs load only when Claude reads or edits matching files. `paths` is the only frontmatter field read.
  - User-level rules live in `~/.claude/rules/`.
  - Path-scoped rules are summarized away on compaction.
  — [Memory](https://code.claude.com/docs/en/memory); [Context window](https://code.claude.com/docs/en/context-window)
- Procedures belong in skills, because the full body loads only when needed, while CLAUDE.md "takes a little of Claude's attention on *every* task". — [Best practices](https://code.claude.com/docs/en/best-practices)
- Block-level HTML comments in CLAUDE.md are stripped before injection, so you can leave maintainer notes at no token cost. — [Memory](https://code.claude.com/docs/en/memory)
- Tools for creating and checking the file:
  - `/init` generates a starting CLAUDE.md. With `CLAUDE_CODE_NEW_INIT=1` it runs an interactive flow that also covers skills and hooks.
  - `/doctor` suggests cuts.
  - `/doctor prompt-audit` (v2.1.283+) flags instructions written for older models, dead file references, and contradictions.
  — [Memory](https://code.claude.com/docs/en/memory); [Best practices](https://code.claude.com/docs/en/best-practices)
- AGENTS.md: Claude reads `AGENTS.md` when no CLAUDE.md or CLAUDE.local.md exists (v2.1.277+). If both exist, only CLAUDE.md is read unless CLAUDE.md imports AGENTS.md. — [Memory](https://code.claude.com/docs/en/memory)
- Monorepos: `claudeMdExcludes` skips other teams' CLAUDE.md files. — [Memory](https://code.claude.com/docs/en/memory)
- Auto memory:
  - It is on by default locally and stored at `~/.claude/projects/<project>/memory/` (a `MEMORY.md` index plus topic files). Worktrees share it. It is machine-local.
  - "the first 200 lines or 25KB of `MEMORY.md`, whichever comes first, load at session start". Topic files are read on demand.
  - It records four types: `user`, `feedback`, `project`, `reference`.
  - It skips anything derivable from code or already in CLAUDE.md.
  - Toggle it via `/memory`, `autoMemoryEnabled`, or `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`.
  — [Memory](https://code.claude.com/docs/en/memory)
- "Remember X" saves to auto memory. To put something in CLAUDE.md, say "add this to CLAUDE.md" or edit via `/memory`. — [Memory](https://code.claude.com/docs/en/memory)
- Personal preferences go in `CLAUDE.local.md`, added to `.gitignore`. Across worktrees, import a file from `~` instead. — [Best practices](https://code.claude.com/docs/en/best-practices); [Memory](https://code.claude.com/docs/en/memory)
- Recommended example shape: `# Commands` (install, single-test, typecheck), `# Conventions`, `# Gotchas` (for example "Integration tests need DATABASE_URL set"). — [Best practices](https://code.claude.com/docs/en/best-practices)

### Inferences
- For AWS apps, high-value CLAUDE.md lines are the things not visible in code:
  - Which AWS profile or account is dev vs prod
  - The exact `sam`/`cdk`/`terraform plan` and test commands
  - The fact that integration tests need LocalStack or specific env vars
  - The Jira ticket-key convention for branches and commits
  - "Never deploy, only synth/plan"

  The last one should also be a deny rule or hook, not only a CLAUDE.md line.
- Service-specific rules (for example Lambda handler conventions under `services/*/src/**`) fit `.claude/rules/` with `paths:`.

### Gaps
- I found no official token-count guidance for CLAUDE.md (only the line count, under 200). The combined-file limit's exact value was not retrieved.

## Q3. What Anthropic's best-practices guidance says about explore → plan → code → commit, verification loops, and giving Claude a way to check its own work

### Takeaway
Verification is the centerpiece of the current guidance: "Give Claude something it can run that comes back pass or fail." There is a range of strictness, from a prompt instruction, to `/goal`, to a `Stop` hook (enforced), to independent review (`/code-review`, a reviewer subagent, `/verify` for running the app). Always ask for evidence (the command and its output). The explicit four-step explore → plan → code → commit recipe from the 2025 post is no longer on the current page. It survives implicitly: plan mode, "write a failing test that reproduces it, then fix it", spec-first interviews, then a fresh session to build.

### Cited Findings
- "Claude stops when the work looks done. If it has nothing to run that tells it whether the work actually *is* done, 'looks done' is all it has to go on. In practice that makes you the test suite." — [Best practices](https://code.claude.com/docs/en/best-practices)
- Valid checks: "A test file; A build's exit code; A linter; A script that diffs output against a fixture; A browser screenshot next to the mockup." "If your repo already has one of these, the single most useful line in your `CLAUDE.md` is the command that runs it." — [Best practices](https://code.claude.com/docs/en/best-practices)
- Strictness range, from loosest to strictest:
  1. In the prompt: "run the auth tests after, and keep going until they pass".
  2. `/goal all tests in tests/auth pass and lint is clean`: "a separate model checks against the conversation after every turn". Mainly useful for long background runs.
  3. A `Stop` hook that exits with code 2 to send Claude back to work.
  4. `/code-review`, which "reviews the diff in a fresh subagent that never saw your conversation".
  — [Best practices](https://code.claude.com/docs/en/best-practices)
- "Ask Claude for *evidence*: the command it ran and its output, or the screenshot. 'All tests pass' on its own tells you very little." — [Best practices](https://code.claude.com/docs/en/best-practices)
- `/verify` "Confirm[s] a code change does what it should by building your project's app, running it, and observing the result, rather than relying on tests or type checks." If a project or personal skill named `verify` or `simplify` exists, "Claude Code's commit instructions tell Claude to run it right before each commit, except for changes to docs or tests." — [Commands](https://code.claude.com/docs/en/commands); [Skills](https://code.claude.com/docs/en/skills)
- Review against the spec: "use a subagent to review the rate limiter diff against SPEC.md… report gaps that affect correctness and skip style". Keep "skip style", because "A reviewer that's asked to find problems will always find *something*." — [Best practices](https://code.claude.com/docs/en/best-practices)
- Specific prompts beat vague ones. For example, instead of "fix the login bug", write "look at token refresh in src/auth/, write a failing test that reproduces it, then fix it". — [Best practices](https://code.claude.com/docs/en/best-practices)
- Spec first: "Interview me until you could write the spec, then write it to SPEC.md." Then "start a fresh session to build from it, so the build begins with a clean context and a written definition of done." — [Best practices](https://code.claude.com/docs/en/best-practices)
- "Watch the first minute, press `Esc` the moment Claude drifts." — [Best practices](https://code.claude.com/docs/en/best-practices)
- Checklist for unattended runs:
  1. Does it know what done looks like?
  2. Can it check its own work?
  3. What's it allowed to touch?
  4. What stops it (`--max-turns`, `--max-budget-usd`)?
  5. Where does the result go, and who signs off?
  — [Best practices](https://code.claude.com/docs/en/best-practices)
- Common-workflow recipes end with verification steps such as "run tests for the refactored code" and "run the new tests and fix any failures". — [Common workflows](https://code.claude.com/docs/en/common-workflows)
- Context engineering principle: aim for "the smallest possible set of high-signal tokens". Use just-in-time retrieval via lightweight references (file paths, queries), compaction, structured note-taking outside the window, and sub-agents with clean contexts that return condensed summaries. — [Effective context engineering for AI agents (Sept 29, 2025)](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)

### Inferences
- A Jira → PR loop consistent with the docs:
  1. Pull the ticket (via the Atlassian MCP or CLI) into a spec or acceptance criteria.
  2. Have Claude write a failing test from the acceptance criteria.
  3. Implement.
  4. Enforce the typecheck, unit tests, and `cdk synth`/`sam validate` with a Stop hook.
  5. Run `/code-review` (or a read-only reviewer subagent) against the acceptance criteria with "skip style".
  6. Open the PR and require a human approver.
- Evidence-in-output (test logs, `synth` diff) doubles as PR description material.

### Gaps
- I could not fetch the archived 2025 post (web.archive.org is blocked) to quote its exact explore → plan → code → commit text, TDD and visual-iteration sections, or its "think < think hard < ultrathink" ladder. Its content is only indirectly reflected in the current "What you can stop doing" table.

## Q4. Skills, slash commands, and hooks as ways to make verification deterministic

### Takeaway
Anthropic now frames instructions as either non-deterministic (prompt, CLAUDE.md, skills: "Claude decides") or deterministic (hooks, deny rules, managed settings: "Claude Code enforces"). Custom slash commands were merged into skills in January 2026. Use skills for procedures, with `disable-model-invocation: true` for side-effecting ones. Use `PostToolUse` hooks for format and lint after edits, `PreToolUse` hooks to block protected paths, and `Stop` hooks to gate "done" on tests or typecheck.

### Cited Findings
- Deterministic vs non-deterministic table. For "When it's done": the non-deterministic options are a request for evidence, `/goal`, and `/code-review`. The deterministic options are "Tests, typecheck, a `Stop` hook, CI". "If you keep adding emphasis to a `CLAUDE.md` line and Claude still misses it, that's a sign the line belongs in a hook. The reverse holds too." — [Best practices](https://code.claude.com/docs/en/best-practices)
- "Custom commands have been merged into skills. Your existing `.claude/commands/` files keep working." To convert, move `.claude/commands/deploy.md` to `.claude/skills/deploy/SKILL.md` and you still type `/deploy`. — [Skills](https://code.claude.com/docs/en/skills)
- The changelog confirms the merge in v2.1.3 (January 9, 2026): "Merged slash commands and skills, simplifying the mental model with no change in behavior". `context: fork` arrived in v2.1.0 (January 7, 2026). — [Changelog](https://code.claude.com/docs/en/changelog)
- Skill content lifecycle: the description is always in context, and the "body loads only when it's used". Once loaded, it stays in the conversation and is re-attached after compaction (first 5K tokens each, 25K total). — [Skills](https://code.claude.com/docs/en/skills)
- Frontmatter fields:
  - `description`
  - `disable-model-invocation` (only the user can invoke)
  - `user-invocable: false` (only Claude can invoke)
  - `allowed-tools`
  - `context: fork` plus `agent` (run in a subagent)
  - `paths`
  - `hooks` (skill-scoped hooks)
  - `effort`
  - `` !`cmd` `` injects shell output before Claude sees the skill.

  Unknown fields are silently ignored. — [Skills](https://code.claude.com/docs/en/skills)
- Release-skill example: "For a workflow with side effects… add `disable-model-invocation: true`. Claude then can't start the skill on its own." — [Best practices](https://code.claude.com/docs/en/best-practices)
- Example PostToolUse formatter:
  ```json
  {"hooks":{"PostToolUse":[{"matcher":"Edit|Write","hooks":[{"type":"command","command":"f=$(jq -r '.tool_input.file_path') && npx prettier --write --ignore-unknown \"$f\""}]}]}}
  ```
  "Whether Claude remembers the rule no longer matters, because Claude isn't the one running it." — [Best practices](https://code.claude.com/docs/en/best-practices)
- Example Stop hook: `"Stop": [{"hooks": [{"type":"command","command":"pnpm tsc --noEmit 1>&2 || exit 2"}]}]`.
  - "Exit code 2 is what blocks the stop", and stderr is fed back to Claude.
  - After 8 consecutive blocked stops with no tool call between them, Claude Code ends the turn. `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP` raises this cap.
  — [Best practices](https://code.claude.com/docs/en/best-practices)
- PreToolUse can block edits to protected paths such as `migrations/` (exit 2). Asking Claude "write a hook that blocks edits to the migrations folder" works, and `/hooks` shows the result. — [Best practices](https://code.claude.com/docs/en/best-practices); [Hooks guide](https://code.claude.com/docs/en/hooks-guide)
- Hook types: `command`, `http`, `mcp_tool`, `prompt`, `agent` (experimental). For real enforcement use command, http or mcp_tool, and add `onFailure: "block"` if a crashing hook should also block. — [Best practices](https://code.claude.com/docs/en/best-practices); [Hooks guide](https://code.claude.com/docs/en/hooks-guide)
- Hook events, current list (abridged):
  - SessionStart, Setup, UserPromptSubmit, UserPromptExpansion
  - PreSkillShellCommand
  - PreToolUse, PermissionRequest, PermissionDenied
  - PostToolUse, PostToolUseFailure, PostToolBatch
  - Notification
  - SubagentStart and SubagentStop
  - TaskCreated and TaskCompleted
  - Stop, StopFailure
  - InstructionsLoaded, ConfigChange, CwdChanged, FileChanged
  - WorktreeCreate and WorktreeRemove
  - PreCompact and PostCompact
  - PreModelSwitch and PostModelSwitch
  - SessionEnd

  `Interrupt` was added in v2.1.335. — [Hooks guide](https://code.claude.com/docs/en/hooks-guide); [Changelog](https://code.claude.com/docs/en/changelog)
- A `SessionStart` hook with `"matcher": "compact"` re-injects critical context after every compaction. Plain stdout becomes context, for example `git log --oneline -5`. — [Hooks guide](https://code.claude.com/docs/en/hooks-guide)
- Deny rules "hold in every permission mode, including auto and `bypassPermissions`", for example `"deny": ["Read(./.env)", "Read(./secrets/**)"]`. Limitation: they "match tool calls, not intent" (a script that opens the file isn't caught). Pair them with `/sandbox` for an OS-level limit. — [Best practices](https://code.claude.com/docs/en/best-practices)
- "Keep the enforced set small… If you ever find yourself at forty of them, most are probably preferences." — [Best practices](https://code.claude.com/docs/en/best-practices)
- Subagents for verification: a custom `.claude/agents/reviewer.md` with `tools: Read, Grep, Glob` is a reviewer that cannot edit, and this limit is "enforced by Claude Code rather than requested in a prompt". — [Best practices](https://code.claude.com/docs/en/best-practices)

### Inferences
- A baseline setup for an AWS/TypeScript or Python repo:
  - A PostToolUse formatter or linter (prettier/eslint or ruff) on Edit|Write.
  - A Stop hook running the typecheck plus fast unit tests (and possibly `cdk synth --quiet`) with `|| exit 2`.
  - A PreToolUse hook or deny rules blocking `cdk deploy`, `terraform apply`, `aws ... delete-*`, and reads of credentials files.
  - A `/ticket` or `/release` skill with `disable-model-invocation: true`.
- Keep slow integration tests out of the Stop hook (the block cap and latency). Run them in CI instead.

### Gaps
- Exact timeout defaults for hook types in late 2026 were not retrieved. The changelog shows tool-hook timeout changed from 60s to 10 minutes in v2.1.3; the current value is unverified.

## Q5. Common failure modes (context bloat, drift, over-long sessions) and concrete mitigations

### Takeaway
Anthropic groups session failures into four kinds: missing information, no way to check work, unenforced must/never rules, and excess cost. In late 2026, context failures show up less as "running out" and more as paying for, and being distracted by, stale history. They also show up as instructions lost in compaction or buried in an over-long CLAUDE.md.

### Cited Findings
- The four failure modes:
  - Claude "built something different… It's missing information it can't get from reading the repo."
  - "Claude said it was done and it wasn't quite… no way to check its own work."
  - "Claude did something that must never happen… A prompt alone can't guarantee either."
  - It "took more time, tokens, or permission prompts than the task was worth."
  — [Best practices](https://code.claude.com/docs/en/best-practices)
- Context rot: as the window fills, "the model's ability to accurately recall information from that context decreases". Context is a finite attention budget. — [Effective context engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)
- Bloat and cost: "a session that's collected three unrelated tasks re-reads all three on every turn of the fourth". The prompt cache lasts about 1 hour on subscriptions and 5 minutes on API keys or cloud providers. Mitigation: `/clear` between tasks, `/compact` with a focus, and watch background `/loop` and `/goal` work. — [Best practices](https://code.claude.com/docs/en/best-practices)
- MCP bloat: "Connected servers add their tool names and instructions to the context even when you're not using them, so it's worth turning off the ones you don't need". — [Best practices](https://code.claude.com/docs/en/best-practices)
- Compaction thrash: if you see "Raised this conversation's auto-compact window", use fewer tools or shorter instruction files, "because a smaller window can refill right after each compaction". The thrashing error now names CLAUDE.md when it dominates (v2.1.335). — [Model config](https://code.claude.com/docs/en/model-config); [Changelog](https://code.claude.com/docs/en/changelog)
- Drift and correction loops: press Esc early, and after two failed corrections use `/clear` plus a better prompt. `/rewind` lets you try bold approaches safely. — [Best practices](https://code.claude.com/docs/en/best-practices)
- Lost-after-compaction: "If an instruction disappeared after compaction, it was given only in conversation, lives in a nested CLAUDE.md that hasn't reloaded yet, or is a path-scoped rule that hasn't matched a file since. Add conversation-only instructions to CLAUDE.md to make them persist." — [Memory](https://code.claude.com/docs/en/memory)
- Boundaries stated in conversation (for example "don't push until I've reviewed") are honored by the auto-mode classifier, but "the sentence can get lost when the conversation compacts, so anything that matters belongs in a deny rule." — [Best practices](https://code.claude.com/docs/en/best-practices)
- Over-long CLAUDE.md: the ignored line "gets lost". Shorten the file, use path-scoped rules or skills, and run `/doctor prompt-audit`. — [Best practices](https://code.claude.com/docs/en/best-practices); [Memory](https://code.claude.com/docs/en/memory)
- Subagent costs: subagents use extra tokens, a fresh subagent "can end up *slower*", and "Handing the same task to a subagent doesn't make the answer any better". Use them for parallelism, noisy output, or independent review. Ask for short summaries back, and use `model: haiku` for simple jobs. — [Best practices](https://code.claude.com/docs/en/best-practices)
- Parallel-session collisions: use worktrees (`claude -w name`, `.worktreeinclude` for gitignored `.env` files). — [Best practices](https://code.claude.com/docs/en/best-practices)
- Unattended runs building on a wrong assumption all night: use the 5-question checklist, `--max-turns`, `--max-budget-usd`, branch protection, and human sign-off. — [Best practices](https://code.claude.com/docs/en/best-practices)
- Over-eager reviewers: "If you fix every finding, you end up with extra abstraction layers and tests for cases that can't happen." — [Best practices](https://code.claude.com/docs/en/best-practices)

### Inferences
- For Jira work, the biggest practical risks are:
  - Carrying ticket A's history into ticket B. Fix: `/clear` or a new worktree per ticket.
  - Huge AWS CLI or CloudFormation outputs flooding context. Fix: delegate to a subagent or pipe through `jq`/`head`.
  - Too many MCP servers enabled (Jira, Confluence, AWS docs, and others). Fix: disable the unused ones per session via `/mcp`.

### Gaps
- No quantitative Anthropic data on adherence decline versus CLAUDE.md length was found, only qualitative statements.

## Q6. Features added, renamed or deprecated recently (2025–2026)

### Takeaway
Much changed between mid-2025 and December 2026:
- Checkpoints and `/rewind` arrived (v2.0.0).
- The `#` memory shortcut was removed.
- Slash commands merged into skills.
- `/goal`, auto memory, `.claude/rules/`, AGENTS.md support and `/doctor prompt-audit` arrived.
- Auto mode became the default starting mode.
- `/ultraplan` was removed.
- The auto-compact default moved to about 400K on 1M models.

Several 2025-era tips (ALL CAPS emphasis, "think hard", architecture dumps in CLAUDE.md, subagents to protect context) are now officially discouraged.

### Cited Findings
Dates and versions below are from the changelog. Version attribution comes from my parsing of the changelog page and should be spot-checked.
- v1.0.86 (August 22, 2025): "Added /context to help users self-serve debug context issues". — [Changelog](https://code.claude.com/docs/en/changelog)
- v2.0.0 (September 29, 2025): "/rewind a conversation to undo code changes" (checkpoints). — [Changelog](https://code.claude.com/docs/en/changelog)
- v2.0.17 (October 15, 2025): Haiku 4.5 uses Sonnet in plan mode and Haiku for execution. — [Changelog](https://code.claude.com/docs/en/changelog)
- v2.0.70 (December 15, 2025): "Removed # shortcut for quick memory entry (tell Claude to edit your CLAUDE.md instead)". **The 2025 tip "press # to add to CLAUDE.md" is obsolete.** — [Changelog](https://code.claude.com/docs/en/changelog)
- v2.1.0 (January 7, 2026): skills and commands can run in a forked sub-agent via `context: fork`. — [Changelog](https://code.claude.com/docs/en/changelog)
- v2.1.3 (January 9, 2026): "Merged slash commands and skills". Tool-hook timeout went from 60s to 10 minutes. — [Changelog](https://code.claude.com/docs/en/changelog)
- v2.1.63 (February 28, 2026): project configs and auto memory are shared across git worktrees. — [Changelog](https://code.claude.com/docs/en/changelog)
- v2.1.74 (March 12, 2026): `/context` gains actionable optimization suggestions. — [Changelog](https://code.claude.com/docs/en/changelog)
- v2.1.81 (March 20, 2026): plan mode hides the "clear context" option by default (`showClearContextOnPlanAccept`). — [Changelog](https://code.claude.com/docs/en/changelog)
- v2.1.108 (April 14, 2026): `/undo` becomes an alias for `/rewind`. — [Changelog](https://code.claude.com/docs/en/changelog)
- v2.1.139 (May 11, 2026): "Added `/goal` command: set a completion condition and Claude keeps working across turns until it's met." — [Changelog](https://code.claude.com/docs/en/changelog)
- v2.1.191 (June 24, 2026): `/rewind` can resume the conversation from before `/clear`. — [Changelog](https://code.claude.com/docs/en/changelog)
- v2.1.222 (August 4, 2026): "Removed ultraplan feature". The commands reference says: "`/ultraplan` — Removed. Use plan mode instead." — [Changelog](https://code.claude.com/docs/en/changelog); [Commands](https://code.claude.com/docs/en/commands)
- v2.1.197 and earlier: `/agents` opened an interactive UI. It now only prints a reminder to ask Claude or edit `.claude/agents/` directly. — [Commands](https://code.claude.com/docs/en/commands)
- AGENTS.md read natively from v2.1.277. `/doctor prompt-audit` and auto mode as the default starting mode for terminal and VS Code arrived with v2.1.283. — [Memory](https://code.claude.com/docs/en/memory); [Permission modes](https://code.claude.com/docs/en/permission-modes)
- Skill descriptions re-injected after compaction from v2.1.304. — [Context window](https://code.claude.com/docs/en/context-window)
- `ultrathink` still works per-turn, and from v2.1.311 it also raises that turn to `xhigh`. `CLAUDE_CODE_DISABLE_ULTRATHINK` arrived in v2.1.316. Effort (`/effort low|medium|high|xhigh|max`) is the main reasoning control, with a default of `medium` on Opus 5.5, Sonnet 5.5, Haiku 5.5 and Fable 5.2. — [Model config](https://code.claude.com/docs/en/model-config); [Best practices](https://code.claude.com/docs/en/best-practices)
- v2.1.334 to v2.1.339 (December 1–7, 2026):
  - Auto-compact defaults to about 400K on 1M models.
  - "Auto-compact window" row added to `/config`.
  - `Interrupt` hook event.
  - Folder-level REVIEW.md for `/code-review`.
  - VS Code "Edit automatically" renamed "Accept edits".
  - `/clear` fixed to release old tool results.
  — [Changelog](https://code.claude.com/docs/en/changelog)
- "What you can stop doing" (officially retired advice):
  - "manage [context] aggressively"
  - "Add IMPORTANT or ALL CAPS"
  - "Use subagents to protect your context window"
  - "Delegate to a subagent for a better answer"
  - "`think hard`, `think harder`, `be thorough`"
  - "keep going, loop until done, don't be lazy"
  - "Describe your architecture and file layout in CLAUDE.md"
  — [Best practices](https://code.claude.com/docs/en/best-practices)
- The April 2025 engineering post URL now 308-redirects to the docs best-practices page. — [anthropic.com/engineering/claude-code-best-practices](https://www.anthropic.com/engineering/claude-code-best-practices)

### Inferences
- Course material should teach effort levels, `/goal`, hooks and skills rather than "think harder" keywords or ALL-CAPS CLAUDE.md rules. It should also stop presenting context exhaustion as the primary constraint and present cost, focus and compaction-loss as the real issues.
- Model names in the current docs (Opus 5.5, Sonnet 5.5, Haiku 5.5, Fable 5.2) will date quickly. Point learners to `/model` and the model-config page.

### Gaps
- The exact release versions for auto memory's introduction and `.claude/rules/` were not pinned down from the changelog.
- I did not verify whether `/todos`, output styles or the `/config` structure changed materially.
- The archived 2025 post could not be retrieved for direct comparison.
