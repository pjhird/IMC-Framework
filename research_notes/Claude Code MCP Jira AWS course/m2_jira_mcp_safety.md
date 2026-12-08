# Safe Jira ticket administration from Claude Code over MCP (as of Dec 2026)

> Research environment note: support.atlassian.com, developer.atlassian.com, www.atlassian.com, modelcontextprotocol.io, simonwillison.net, genai.owasp.org, invariantlabs.ai and catonetworks.com were **blocked by this session's network proxy**, so those primary pages could not be opened. Claims about them come from (a) Atlassian's own GitHub repo (`github.com/atlassian/atlassian-mcp-server`), which was reachable, (b) search-engine summaries of the blocked pages (flagged as "via search summary"), or (c) secondary sources (flagged). code.claude.com docs and the sooperset/mcp-atlassian source code were read directly. The report writer should treat "via search summary" items as needing a final check against the primary page.

## 1. Jira MCP tooling: Atlassian Rovo MCP Server and sooperset/mcp-atlassian

### Takeaway
Atlassian's official Rovo MCP Server is GA, uses OAuth 2.1 (or org-enabled API tokens), and is reached in Claude Code with `claude mcp add --transport http atlassian https://mcp.atlassian.com/v2/mcp`. It groups tools into `read_jira`/`search_jira`/`write_jira` (on by default) and `delete_jira`/`manage_jira` (admin-enabled, off by default). The community sooperset/mcp-atlassian server (v0.24.8, Nov 2026) has the finest client-side controls: `READ_ONLY_MODE`, `ENABLED_TOOLS`, `TOOLSETS` and `JIRA_PROJECTS_FILTER`. Every tool carries a `read` or `write` tag and MCP `readOnlyHint`/`destructiveHint` annotations.

### Cited Findings

**Atlassian Rovo MCP Server (official, remote)**
- Status: the repo badge says "Generally Available" and links to an Atlassian GA blog post. The repo gives no GA date. — [atlassian/atlassian-mcp-server](https://github.com/atlassian/atlassian-mcp-server); GA blog: [atlassian.com/blog/rovo/atlassian-rovo-mcp-ga](https://www.atlassian.com/blog/rovo/atlassian-rovo-mcp-ga?nb=1) (blocked; not read)
- Endpoints: `https://mcp.atlassian.com/v2/mcp` is recommended for all clients. The v1 endpoints `https://mcp.atlassian.com/v1/mcp/authv2` and `https://mcp.atlassian.com/v1/mcp` still work, and existing v1 connections automatically switch to v2 tools. The legacy SSE endpoint `https://mcp.atlassian.com/v1/sse` "will no longer be supported" after **30 June 2026**, so it should now be treated as dead. — [atlassian/atlassian-mcp-server](https://github.com/atlassian/atlassian-mcp-server)
- Auth options: OAuth 2.1 (browser flow) or API tokens. A token is either a personal API token (Basic auth) or a service-account API key (Bearer). An org admin must enable API-token auth. Jira Service Management tools require API tokens. Compass works only with OAuth 2.1. — [atlassian/atlassian-mcp-server](https://github.com/atlassian/atlassian-mcp-server)
- Permission model: users see only data they already have permission to view. Actions respect project-level and space-level roles. OAuth and API tokens both honor the configured scopes and Atlassian permissions. — [atlassian/atlassian-mcp-server](https://github.com/atlassian/atlassian-mcp-server)
- Jira permission groups: `read_jira`, `write_jira` and `search_jira` are standard. `delete_jira` and `manage_jira` must be enabled by an admin and are **disabled by default**. Admins grant or revoke access per group, and each tool inherits its group's access. — [atlassian/atlassian-mcp-server](https://github.com/atlassian/atlassian-mcp-server)
- Admin controls:
  - Domain allow/block list for external AI tool domains on the Rovo MCP settings page. Atlassian-supported domains are allowed by default, and this applies to OAuth 2.1 connections.
  - IP allowlisting applies to requests made through the server.
  - Audit log under Insights → Audit log, filtered by "Rovo MCP User Actions".
  - Admins can revoke the app, and users can revoke their own authorizations.
  - Source: [atlassian/atlassian-mcp-server](https://github.com/atlassian/atlassian-mcp-server)
- Claude Code setup from Atlassian: `claude mcp add --transport http atlassian https://mcp.atlassian.com/v2/mcp`, then run `/mcp` in a session to authenticate. — [atlassian/atlassian-mcp-server](https://github.com/atlassian/atlassian-mcp-server)
- Atlassian's security guidance:
  - LLMs are vulnerable to prompt injection, including indirect injection and tool poisoning, which can lead to data exfiltration or unintended changes.
  - Mitigations: trusted clients and servers only; review which tools and data each agent can reach; least privilege (scoped tokens, minimal project access); require human confirmation for high-impact actions; monitor audit logs.
  - Source: [atlassian/atlassian-mcp-server](https://github.com/atlassian/atlassian-mcp-server)
- v2 tool names (via search summary of the official supported-tools page, which applies to Atlassian MCP v2):
  - `createJiraIssue` and `editJiraIssue` are primary `write_jira` tools.
  - `transitionJiraIssue` moves an issue to a new status, or assigns it to a sprint or backlog.
  - `addOrEditJiraIssueComment` both adds and edits comments.
  - `addOrEditJiraIssueWorklog` logs time or edits an existing worklog.
  - The server exposes a small set of primary tools plus discovery. A full flat list is at `mcp.atlassian.com/v2/mcp?tools=all`.
  - Sources: [support.atlassian.com supported-tools](https://support.atlassian.com/atlassian-rovo-mcp-server/docs/supported-tools/); [developer.atlassian.com supported-tools](https://developer.atlassian.com/cloud/rovo-mcp/guides/supported-tools/) (both blocked; content via search summary)
- Legacy or v1 names still appear in community posts and third-party catalogs: `addCommentToJiraIssue`, `addWorklogToJiraIssue`, `getJiraIssue`, `getTransitionsForJiraIssue`. They appear to predate the v2 rename. — [Atlassian Community "What can MCP actually do?"](https://community.atlassian.com/forums/Atlassian-Remote-MCP-Server/What-can-MCP-actually-do/ba-p/3164534); [Speakeasy catalog](https://www.speakeasy.com/product/mcp-gateway/catalog/atlassian-rovo); [Scalekit](https://www.scalekit.com/blog/jira-mcp-vs-api) (secondary)
- Read vs. mutating classification for the official server, from the groups above:
  - Read: get/search tools such as `getJiraIssue`, `getTransitionsForJiraIssue` and JQL search (`read_jira`/`search_jira`).
  - Mutating (`write_jira`): `createJiraIssue`, `editJiraIssue`, `transitionJiraIssue`, `addOrEditJiraIssueComment`, `addOrEditJiraIssueWorklog`.
  - Assignment goes through `editJiraIssue` in v2. This is an inference, because no dedicated assign tool appeared in the v2 snippets.
  - Delete and admin tools require `delete_jira`/`manage_jira`.
  - Sources: [atlassian/atlassian-mcp-server](https://github.com/atlassian/atlassian-mcp-server); [support.atlassian.com supported-tools](https://support.atlassian.com/atlassian-rovo-mcp-server/docs/supported-tools/) (via search summary)

**sooperset/mcp-atlassian (community, self-hosted, Python)**
- Latest release on PyPI: `mcp-atlassian` **0.24.8**, uploaded 2026-11-23. The README says 98 tools in total across Jira and Confluence. — [PyPI JSON](https://pypi.org/pypi/mcp-atlassian/json); [GitHub README](https://github.com/sooperset/mcp-atlassian)
- Auth: Cloud uses `JIRA_USERNAME` + `JIRA_API_TOKEN`. Server/Data Center uses a PAT in `JIRA_PERSONAL_TOKEN`. OAuth 2.0 is also supported. Transports are stdio (e.g. via `uvx`), SSE and streamable-http. — [GitHub README](https://github.com/sooperset/mcp-atlassian)
- `READ_ONLY_MODE=true` "Disables all write operations (create, update, delete). Default is false." — [.env.example](https://raw.githubusercontent.com/sooperset/mcp-atlassian/main/.env.example)
- `ENABLED_TOOLS` is a comma-separated allowlist of tool names, e.g. `ENABLED_TOOLS=confluence_search,jira_get_issue`. "TOOLSETS filtering also applies — a tool must pass both filters." — [.env.example](https://raw.githubusercontent.com/sooperset/mcp-atlassian/main/.env.example)
- `TOOLSETS` filters by group:
  - Core toolsets: `jira_issues`, `jira_fields`, `jira_comments`, `jira_transitions`, `confluence_pages`, `confluence_comments`.
  - `TOOLSETS=default` gives about 35 core tools. `TOOLSETS=all` gives 25 toolsets and 98 tools.
  - Unknown names are silently ignored. If **all** names are unknown, no tools are enabled (fail-closed).
  - The file still says "in v0.22.0, the default will change to core toolsets only", but the current version is 0.24.8. This comment may be stale, so verify the actual default.
  - Source: [.env.example](https://raw.githubusercontent.com/sooperset/mcp-atlassian/main/.env.example)
- `JIRA_PROJECTS_FILTER=PROJ,DEVOPS` limits searches and other operations to the listed project keys. — [.env.example](https://raw.githubusercontent.com/sooperset/mcp-atlassian/main/.env.example)
- Other hardening knobs:
  - `MCP_ATLASSIAN_FILES_DIR` confines the file paths used for attachment upload and download. Remote transports refuse to start when it is `/` or a home directory.
  - Read retries cover 429/502/503/504. `ATLASSIAN_RETRY_INCLUDE_WRITES=false` is the default and should be enabled "only if your write endpoints are known to be idempotent".
  - Per-site rate cap `ATLASSIAN_REQUESTS_PER_SECOND=5` and `ATLASSIAN_MAX_CONCURRENT_REQUESTS=4`, both commented-out examples.
  - `FASTMCP_HTTP_HOST_ORIGIN_PROTECTION` provides Host/Origin checks.
  - Source: [.env.example](https://raw.githubusercontent.com/sooperset/mcp-atlassian/main/.env.example)
- Jira tools by tag, extracted from `servers/jira.py` (exposed with a `jira_` prefix, e.g. `jira_get_issue`). Write tools are wrapped with `@check_write_access` and carry `destructiveHint`; read tools carry `readOnlyHint: True`. — [src/mcp_atlassian/servers/jira.py](https://raw.githubusercontent.com/sooperset/mcp-atlassian/main/src/mcp_atlassian/servers/jira.py)
  - **Read:** get_user_profile, search_assignable_users, get_issue_watchers, get_issue, search, search_fields, get_field_options, get_project_issues, get_transitions, get_worklog, download_attachments, get_issue_images, get_agile_boards, get_board_issues, get_sprints_from_board, get_sprint_issues, get_link_types, batch_get_changelogs, get_project_issue_types, get_create_fields, get_project_versions, get_project_components, get_all_projects, search_projects, get_project_fields, service-desk queue/request-type getters, proforma form getters, get_issue_dates, get_issue_sla, get_issue(s)_development_info, get_project_epic_hierarchy, get_cross_project_dependencies.
  - **Write:**
    - Issues: create_issue, batch_create_issues, update_issue, assign_issue, **delete_issue**, move_issue.
    - Comments: add_comment, edit_comment.
    - Worklogs and transitions: add_worklog, transition_issue.
    - Watchers: add_watcher, remove_watcher.
    - Links: link_to_epic, create_issue_link, create_remote_issue_link, remove_issue_link.
    - Sprints: create_sprint, update_sprint, add_issues_to_sprint, move_issues_to_backlog.
    - Other: create_customer_request, create_version, batch_create_versions, update_version, update_proforma_form_answers.
- `jira_transition_issue` takes `transition_id` as an "ID or name of the transition to perform (case-insensitive name match, e.g. 'In Progress', 'Done'). Use the jira_get_transitions tool first". It also takes optional `fields` (e.g. `{"resolution": {"name": "Fixed"}}`) and an optional `comment`. — [jira.py](https://raw.githubusercontent.com/sooperset/mcp-atlassian/main/src/mcp_atlassian/servers/jira.py)

### Inferences
- On the official server, the strongest control is server-side: an Atlassian org admin keeps `delete_jira`/`manage_jira` off, uses domain/IP controls, and watches the audit log. On sooperset, the strongest control is at server launch: `READ_ONLY_MODE=true` for a "reader" server instance, or `ENABLED_TOOLS` naming only the needed write tools, plus `JIRA_PROJECTS_FILTER`.
- A practical pattern is to register **two servers**: a read-only `jira-ro` instance (READ_ONLY_MODE=true), allowed freely, and a separate `jira-rw` instance limited by ENABLED_TOOLS to e.g. `jira_add_comment,jira_transition_issue`, with every tool under an `ask` rule. This makes read vs. write separation visible in the `mcp__server__tool` names.
- The v2 Rovo server's "primary tools plus discovery" design means per-tool permission rules depend on the tool names the client actually sees. Run `/mcp` to list them before writing allow/ask/deny rules.

### Gaps
- The full, authoritative v2 Rovo Jira tool list (exact names for read tools, assign, delete and manage tools) could not be read because Atlassian doc hosts were blocked. Verify at the support.atlassian.com supported-tools page or with `?tools=all`.
- Rovo MCP server rate limits and the GA date were not confirmed.
- The OAuth scopes requested by Rovo MCP were not retrieved.

## 2. Adding MCP servers to Claude Code and permissions for MCP tools

### Takeaway
Add servers with `claude mcp add` at local (default), project (`.mcp.json`, shared via git, approval-gated) or user scope. Gate tools in `settings.json` with `permissions.allow/ask/deny` using `mcp__<server>__<tool>` names. Rules are evaluated deny → ask → allow, a deny at any scope wins, and managed settings can lock all of this down. Note that `mcp__` rules with parentheses (parameter matching) are skipped in settings files.

### Cited Findings
- Command forms (short flags: `-t`, `-H`, `-e`, `-s`):
  - `claude mcp add --transport http <name> <url>` (HTTP is recommended)
  - `--header "Authorization: Bearer ..."`
  - SSE is deprecated
  - stdio: `claude mcp add --env KEY=val --transport stdio <name> -- <cmd>`
  - Source: [code.claude.com/docs/en/mcp](https://code.claude.com/docs/en/mcp)
- Scopes:
  - Local (default) loads for the current project only, is not shared, and is stored in `~/.claude.json`.
  - Project loads for the current project, is shared via git, and is stored in `.mcp.json` at the project root.
  - User loads in all your projects and is stored in `~/.claude.json`.
  - When names collide, precedence is local > project > user > plugin > claude.ai connectors, with no field merging.
  - Source: [code.claude.com/docs/en/mcp](https://code.claude.com/docs/en/mcp)
- `.mcp.json` shape: `{"mcpServers": {"name": {"type": "http", "url": "https://..."}}}`. `${VAR}` and `${VAR:-default}` expansion works in `command`, `args`, `env`, `url` and `headers`, which keeps tokens out of git. — [code.claude.com/docs/en/mcp](https://code.claude.com/docs/en/mcp)
- Interactive sessions ask for approval before using project-scoped `.mcp.json` servers. `claude mcp reset-project-choices` resets those choices. In `claude -p` runs and Agent SDK sessions servers load without asking. `disabledMcpjsonServers` blocks a server in every mode. — [code.claude.com/docs/en/mcp](https://code.claude.com/docs/en/mcp); [permissions](https://code.claude.com/docs/en/permissions)
- OAuth: run `/mcp`, choose the server and log in through the browser. Tokens are stored and refreshed automatically, and "Clear authentication" revokes them. The shell equivalents are `claude mcp login <name>` and `claude mcp logout <name>`. — [code.claude.com/docs/en/mcp](https://code.claude.com/docs/en/mcp)
- Docs warning: "Verify you trust each server before connecting it. Servers that fetch external content can expose you to prompt injection risk." — [code.claude.com/docs/en/mcp](https://code.claude.com/docs/en/mcp)
- MCP rule syntax:
  - `mcp__puppeteer` matches every tool from that server.
  - `mcp__puppeteer__*` also matches all of its tools.
  - `mcp__puppeteer__puppeteer_navigate` matches one tool.
  - Dots and spaces in a server name become `_`.
  - Plugin servers use the form `mcp__plugin_<plugin>_<server>__*`.
  - Connectors fetched from claude.ai appear as `mcp__claude_ai_<server>__<tool>`.
  - Source: [code.claude.com/docs/en/permissions](https://code.claude.com/docs/en/permissions)
- Globs:
  - Deny and ask rules accept tool-name globs, e.g. `"mcp__*"` denies every MCP tool.
  - Allow globs work only after a literal `mcp__<server>__` prefix, e.g. `mcp__github__get_*`.
  - An unanchored allow glob such as `"mcp__*"` is skipped and auto-approves nothing.
  - Source: [permissions](https://code.claude.com/docs/en/permissions)
- Precedence:
  - "Rules are evaluated in order: deny, then ask, then allow. The first match in that order determines the outcome, and rule specificity doesn't change the order."
  - An allow rule can't carve an exception out of a deny rule.
  - A deny at any scope can't be overridden by another scope or by `--allowedTools`.
  - Source: [permissions](https://code.claude.com/docs/en/permissions)
- Parameter matching: "To match a parameter on an MCP tool, pass a deny rule with `--disallowedTools`. When Claude Code loads a settings file, it skips any `mcp__` rule that has parentheses." For example, you cannot write `mcp__atlassian__transitionJiraIssue(transition:Done)` in settings.json. — [permissions](https://code.claude.com/docs/en/permissions)
- Allow rules for MCP tools must not use a specifier. With one, the rule "doesn't match any call". — [permissions](https://code.claude.com/docs/en/permissions)
- Permission modes:
  - `default` (Manual) prompts.
  - `acceptEdits` auto-accepts file edits.
  - `plan` explores read-only.
  - `auto`: a background classifier reviews actions instead of prompting.
  - `dontAsk` auto-denies anything that would prompt, but still runs pre-approved `permissions.allow` tools.
  - `bypassPermissions` skips prompts and should be used only in isolated containers or VMs.
  - `permissions.disableBypassPermissionsMode` / `permissions.disableAutoMode` set to `"disable"` block those modes, which is most useful in managed settings.
  - `permissions.denyInsteadOfPrompting: true` denies instead of waiting on a prompt.
  - Source: [permissions](https://code.claude.com/docs/en/permissions)
- Managed settings: user and project settings can't override managed settings. `allowManagedPermissionRulesOnly` makes managed settings the only source of permission rules. `allowManagedHooksOnly` restricts hooks. — [permissions](https://code.claude.com/docs/en/permissions); [hooks](https://code.claude.com/docs/en/hooks)
- Managed MCP: `managed-mcp.json` deploys a fixed server set, `managedMcpServers` provides servers to every user, and `allowedMcpServers` / `deniedMcpServers` restrict servers by name or URL pattern. For example, `serverName: "claude.ai Slack"` blocks that connector. — [code.claude.com/docs/en/mcp](https://code.claude.com/docs/en/mcp); [managed-mcp](https://code.claude.com/docs/en/managed-mcp)
- Project `.claude/settings.json` `permissions.allow` rules apply only after the user accepts the workspace trust dialog. `deny` and `ask` rules always apply because they only restrict. — [permissions](https://code.claude.com/docs/en/permissions)
- Org controls on claude.ai connector tools (e.g. a claude.ai Atlassian connector):
  - A tool set to `ask` prompts on every call, "even in `acceptEdits`, `auto`, and `bypassPermissions`". Allow rules don't skip it, and in `dontAsk` or `-p` it is denied.
  - A tool set to `blocked` is removed from Claude's tool list.
  - Source: [code.claude.com/docs/en/mcp](https://code.claude.com/docs/en/mcp)
- Server-side forced approval: a server author can set `_meta["anthropic/requiresUserInteraction"]: true` on a tool. Claude Code then prompts on every call in all modes, with no "don't ask again" option and no allow-rule bypass. An `allow` from `--permission-prompt-tool` is converted to deny. — [code.claude.com/docs/en/mcp](https://code.claude.com/docs/en/mcp)
- MCP `readOnlyHint` lets Claude Code run read-only calls in parallel. `idempotentHint` marks tools that are safe to retry after a dropped connection; the docs' example is a `set_issue_status` tool. — [code.claude.com/docs/en/mcp](https://code.claude.com/docs/en/mcp)
- Output limits: `MAX_MCP_OUTPUT_TOKENS` adjusts the token cap. Text results over 50,000 characters are saved to a file and replaced by a reference. — [code.claude.com/docs/en/mcp](https://code.claude.com/docs/en/mcp)

### Example config shape (assembled from the documented syntax; tool names for the official server should be checked with `/mcp`)
```json
{
  "permissions": {
    "defaultMode": "default",
    "disableBypassPermissionsMode": "disable",
    "allow": [
      "mcp__jira-ro__*",
      "mcp__atlassian__getJiraIssue",
      "mcp__atlassian__searchJiraIssuesUsingJql",
      "mcp__atlassian__getTransitionsForJiraIssue"
    ],
    "ask": [
      "mcp__atlassian__transitionJiraIssue",
      "mcp__atlassian__addOrEditJiraIssueComment",
      "mcp__atlassian__editJiraIssue",
      "mcp__atlassian__createJiraIssue",
      "mcp__atlassian__addOrEditJiraIssueWorklog"
    ],
    "deny": [
      "mcp__jira-rw__jira_delete_issue",
      "mcp__atlassian__*delete*"
    ]
  }
}
```
(Syntax per [permissions](https://code.claude.com/docs/en/permissions). The `searchJiraIssuesUsingJql` name is unverified for v2. A deny glob in the tool-name position is allowed for deny rules per the same page.)

### Inferences
- Pinning `ask` on every mutating Jira tool, and keeping it in managed settings, survives even `auto` mode. Ask rules prompt "even when a more specific allow rule also matches". For connector-delivered Atlassian tools, the org-level `ask` setting is stronger still because it also holds in `bypassPermissions`.
- Do not "Yes, don't ask again" a Jira write tool. Doing so converts per-ticket human review into a blanket allow.

### Gaps
- I did not verify whether the Rovo server sets `anthropic/requiresUserInteraction` or MCP annotations on its write tools.

## 3. PreToolUse hooks to block or confirm Jira transitions and comments, and to scan outgoing text for secrets

### Takeaway
PreToolUse hooks match MCP tools by name or regex (e.g. `mcp__atlassian__.*`). They receive `tool_name` and `tool_input` as JSON on stdin and can block (exit 2, or JSON `permissionDecision: "deny"`), force a prompt (`"ask"`), or defer. Hooks can't override deny or ask rules, but a blocking hook beats allow rules. This makes hooks a good fit for content checks such as secret scanning, a target-status allowlist, or project-key checks, which permission rules can't do for MCP parameters in settings files.

### Cited Findings
- Config shape: event → matcher group → handlers. `type` can be `command`, `http`, `mcp_tool`, `prompt` or `agent`. `if` uses permission-rule syntax. `args` gives exec form. — [code.claude.com/docs/en/hooks](https://code.claude.com/docs/en/hooks)
- MCP tools appear as `mcp__<server>__<tool>`. Plain names (letters, digits, `_`, `-`, spaces, `,`, `|`) are exact matches, so `mcp__memory` alone matches nothing. Any other character makes the matcher an unanchored JS regex; use `^...$` for a whole-string match. Docs example matchers: `"mcp__memory__.*"` and `"mcp__.*__write.*"`. — [hooks](https://code.claude.com/docs/en/hooks)
- stdin includes `session_id`, `cwd`, `permission_mode`, `hook_event_name`, `tool_name`, `tool_input` and `tool_use_id`. — [hooks](https://code.claude.com/docs/en/hooks)
- Exit codes:
  - 0 means success, and stdout is parsed as JSON if it is a single object.
  - **2 blocks the tool call**, and stderr is shown to Claude as the reason. A PreToolUse call stays blocked even if the JSON returns `"allow"`.
  - Other codes are non-blocking errors unless `onFailure: "block"` is set.
  - Source: [hooks](https://code.claude.com/docs/en/hooks)
- JSON decision: `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "..."}}`. The values are `allow`, `deny`, `ask` and `defer`. `updatedInput` can rewrite the tool input; its details were in a truncated section. — [hooks](https://code.claude.com/docs/en/hooks)
- Precedence:
  - "PreToolUse hook decisions don't bypass permission rules … a matching deny rule blocks the call, and a matching ask rule still prompts even when the hook returned `allow`."
  - "A hook that exits with code 2 stops the tool call before permission rules are evaluated, so the block applies even when an allow rule would otherwise let the call proceed."
  - MCP tools marked `requiresUserInteraction` still prompt when a hook returns `allow`.
  - Source: [permissions](https://code.claude.com/docs/en/permissions)
- Caveat: if no managed settings, `managed-mcp.json` or Team/Enterprise login is present, an installed *mod* handling `tool.check` can approve a call that a PreToolUse hook blocked. — [permissions](https://code.claude.com/docs/en/permissions)
- `if` filtering is best-effort: "use the permission system rather than a hook to enforce hard allow or deny rules". Admins can restrict hooks with `allowManagedHooksOnly`. Project-level hooks follow workspace-trust rules. — [hooks](https://code.claude.com/docs/en/hooks)
- A `mcp_tool` hook type can call an MCP tool, such as a security scanner, as the hook handler. A `PostToolUse` example with `"type": "mcp_tool", "server": "my_server", "tool": "security_scan"` appears in the docs. — [hooks](https://code.claude.com/docs/en/hooks)
- Untrusted repos: `--settings '{"disableAllHooks": true}'`, `--bare` or `--setting-sources user` keep project hooks and `.mcp.json` from loading. — [permissions](https://code.claude.com/docs/en/permissions)

### Example (illustrative; built from the documented schema, not copied from docs)
`.claude/settings.json`:
```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "^mcp__(atlassian|jira-rw)__.*(transition|Transition|comment|Comment|edit|Edit|create|Create|worklog|Worklog).*$",
        "hooks": [
          { "type": "command", "command": "${CLAUDE_PROJECT_DIR}/.claude/hooks/jira-guard.sh" }
        ]
      }
    ]
  }
}
```
`jira-guard.sh` sketch:
```bash
#!/bin/bash
input=$(cat)
tool=$(jq -r '.tool_name' <<<"$input")
payload=$(jq -c '.tool_input' <<<"$input")
# 1) Secret scan of everything Claude is about to write to Jira
if grep -Eq 'AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----|xox[baprs]-|ghp_[A-Za-z0-9]{36}|ATATT[A-Za-z0-9_-]{20,}' <<<"$payload"; then
  echo "Blocked: possible secret in outgoing Jira content" >&2; exit 2
fi
# 2) Project allowlist
key=$(jq -r '.tool_input.issueIdOrKey // .tool_input.issue_key // empty' <<<"$input")
if [[ -n "$key" && ! "$key" =~ ^(OPS|SUP)- ]]; then
  echo "Blocked: $key is outside allowed projects" >&2; exit 2
fi
# 3) Force a human prompt for transitions
if [[ "$tool" == *ransition* ]]; then
  jq -n '{hookSpecificOutput:{hookEventName:"PreToolUse",permissionDecision:"ask",permissionDecisionReason:"Jira transition requires human confirmation"}}'
  exit 0
fi
exit 0
```
(The argument names `issueIdOrKey` and `issue_key` are assumptions; `issue_key` matches sooperset's signature in [jira.py](https://raw.githubusercontent.com/sooperset/mcp-atlassian/main/src/mcp_atlassian/servers/jira.py). `ATATT` is the commonly seen Atlassian API-token prefix, but I found no source for it in this session; treat it as unverified.)

### Inferences
- The docs say hooks are not a hard boundary (best-effort `if`, mod caveat). The durable layering is therefore: managed `deny`/`ask` rules, then hooks for content checks, then server-side least privilege.
- A PostToolUse hook on Jira read tools could log or flag ticket text containing instruction-like strings. That gives detection only, not prevention.

### Gaps
- The exact `updatedInput` and PostToolUse MCP-output-rewrite fields were in truncated parts of the hooks page and were not verified.

## 4. MCP security risks: prompt injection via tickets, exfiltration, token scoping, confused deputy

### Takeaway
Jira tickets are attacker-writable input, especially in JSM portals and public-facing projects. An agent that reads tickets, holds private data and can write (comments, transitions, links) has all three legs of Willison's "lethal trifecta". This was demonstrated against Atlassian MCP in Cato CTRL's June 2025 "Living off AI" PoC. Mitigations are architectural: least privilege, separating read and write, human approval for writes, and spec-level OAuth hygiene (no token passthrough, minimal scopes, per-client consent).

### Cited Findings
- Lethal trifecta: access to private data + exposure to untrusted content + ability to communicate externally. Coined by Simon Willison on 16 June 2025. He warned that MCP encourages mix-and-match combinations of servers. — [simonwillison.net/2025/Jun/16/the-lethal-trifecta](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/) (blocked; via search summary); [Willison talk, Aug 2025](https://simonwillison.net/2025/Aug/9/bay-area-ai/)
- Cato CTRL "Living off AI" PoC (19 June 2025):
  - An attacker files a JSM support ticket containing a hidden prompt.
  - When an engineer asks an MCP-connected Claude to process it, the injected instructions run with the engineer's permissions. In one scenario they add a comment to all open issues, and data can be written back into the ticket for the attacker to read.
  - "Internal users unwittingly proxy the attack."
  - Tracked as MITRE ATLAS case study AML.CS0039.
  - Sources: [Cato Networks blog](https://www.catonetworks.com/blog/cato-ctrl-poc-attack-targeting-atlassians-mcp/) (blocked; via search summary); [Infosecurity Magazine](https://infosecurity-magazine.com/news/atlassian-ai-agent-mcp-attack); [SC World](https://www.scworld.com/news/jira-tickets-become-attack-vectors-in-poc-living-off-ai-attack); [Willison link post](https://simonwillison.net/2025/Jun/19/atlassian-prompt-injection-mcp); [AML.CS0039 summary](https://www.startupdefense.io/mitre-atlas-case-studies/aml-cs0039-living-off-ai-prompt-injection-via-jira-service-management)
- Invariant Labs:
  - **Tool poisoning** (1 Apr 2025): hidden instructions in an MCP tool *description* told Cursor to read SSH keys and the MCP config.
  - **GitHub MCP toxic agent flow** (26 May 2025): a malicious public issue led an agent to leak private-repo data into a public PR. Invariant concluded the flaw sat in agent architecture, so patching the server could not fix it.
  - Invariant's `mcp-scan` checks configs for tool poisoning and "rug pulls" (tool descriptions changing after approval). Snyk acquired Invariant in June 2025.
  - Sources: [Invariant tool poisoning](https://invariantlabs.ai/blog/mcp-security-notification-tool-poisoning-attacks) (blocked); summarized in [getmaxim.ai](https://www.getmaxim.ai/articles/mcp-tool-poisoning-indirect-prompt-injection/), [winbuzzer](https://winbuzzer.com/2025/05/27/github-copilot-ecosystem-hit-by-critical-mcp-server-security-flaw-xcxwbn/) (secondary)
- MCP spec Security Best Practices (via secondary summaries; primary at modelcontextprotocol.io was blocked):
  - **Token passthrough** is forbidden: servers MUST NOT accept tokens that were not issued for the MCP server.
  - **Confused deputy:** an MCP proxy using a static OAuth client ID with a third-party auth server can be tricked into handing an auth code to an attacker. Mitigations are per-client consent, exact redirect-URI matching, and state bound to the session.
  - **Scope minimization:** start with a minimal scope set and elevate incrementally through `WWW-Authenticate` challenges, rather than granting broad `*`/admin scopes.
  - The spec also covers SSRF, session hijacking, and local-server compromise.
  - Sources: [MCP spec security best practices](https://modelcontextprotocol.io/specification/2025-11-25/basic/security_best_practices) (blocked); [harden.run](https://harden.run/guides/mcp-spec-security-best-practices); [blog.mcpservers.org](https://blog.mcpservers.org/posts/mcp-security-best-practices) (secondary; one secondary source cites a 2026-07-28 revision that I could not confirm)
- OWASP: LLM01 Prompt Injection is #1 in the OWASP Top 10 for LLM Applications. OWASP also maintains an MCP Security Testing Guide covering threats such as context and memory attacks. — [genai.owasp.org LLM01](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) (blocked; not read); [OWASP MCP-Security-Testing-Guide](https://github.com/OWASP/MCP-Security-Testing-Guide/blob/main/03.%20MCP%20Threats%20and%20Attack%20Patterns/3.08-context-memory.md)
- Atlassian's own repo names indirect prompt injection and tool poisoning as risks that can lead to "data exfiltration or unintended changes". It recommends least privilege, human confirmation for high-impact actions, and audit-log monitoring. — [atlassian/atlassian-mcp-server](https://github.com/atlassian/atlassian-mcp-server)
- Claude Code docs: servers that fetch external content expose you to prompt-injection risk, so verify trust before connecting. — [code.claude.com/docs/en/mcp](https://code.claude.com/docs/en/mcp)

### Inferences
- Jira-specific exfiltration channels go beyond "send email". They include writing comments or fields on attacker-visible tickets (a JSM portal customer sees public comments), creating remote issue links to attacker URLs, and editing descriptions. All of these are `write_jira` tools, so gating every write tool with a human prompt directly breaks the exfiltration leg.
- Token scoping: OAuth inherits the *user's* full Jira permissions. For admin automation, a dedicated service-account API key limited to specific projects (supported by Rovo as Bearer auth) shrinks the blast radius compared with a personal admin's OAuth session.
- Don't combine Jira write tools with other outbound tools (Slack, email, WebFetch to arbitrary domains) in the same session when processing untrusted tickets.

### Gaps
- I could not read the exact current MCP spec text or OWASP pages because those hosts were blocked.
- I found no official Atlassian statement of Rovo-side prompt-injection filtering.

## 5. Jira-specific gotchas: transitions, automation, ADF, rate limits

### Takeaway
Transitions are workflow-specific and executed by **transition ID**, not status name. Always list available transitions first, because the IDs differ per workflow and project. Transitions and comments fire Automation rules and notifications, so an agent's write can cascade. REST v3 bodies use ADF, although MCP servers accept Markdown and convert it. Jira Cloud rate-limits with 429 + `Retry-After`, and writes should not be blindly retried.

### Cited Findings
- REST: `GET /rest/api/3/issue/{issueIdOrKey}/transitions` lists the transitions available, and `POST` to the same path performs one. The body is `{"transition": {"id": "31"}}`, optionally with `fields` such as resolution. Success is 204 with no body. — [atlassian-cli guide](https://atlassian-cli.pages.dev/blog/jira-rest-api-guide); [mcpservers.org jira-api skill](https://mcpservers.org/agent-skills/anthropic/jira-api) (secondary; official REST reference on developer.atlassian.com blocked)
- sooperset accepts an ID or a case-insensitive *name* for `transition_id` and tells the model to call `jira_get_transitions` first. Some transitions require fields such as `resolution`. — [jira.py](https://raw.githubusercontent.com/sooperset/mcp-atlassian/main/src/mcp_atlassian/servers/jira.py)
- Rovo v2 `transitionJiraIssue` also covers moving an issue to a sprint or backlog, which widens its effect beyond status changes. — [support.atlassian.com supported-tools](https://support.atlassian.com/atlassian-rovo-mcp-server/docs/supported-tools/) (via search summary)
- ADF: REST v3 represents rich-text fields (description, comment) as Atlassian Document Format nested JSON. — [atlassian-cli guide](https://atlassian-cli.pages.dev/blog/jira-rest-api-guide) (secondary)
- sooperset's comment and description parameters take Markdown. Its code notes that Cloud "renders it server-side and stores ADF (markdown observed to render on Cloud, without the client-side markdown-to-ADF guarantees …)". Rendering fidelity is therefore not guaranteed. — [jira.py](https://raw.githubusercontent.com/sooperset/mcp-atlassian/main/src/mcp_atlassian/servers/jira.py)
- Automation:
  - Jira automation has issue-event triggers, including a multi-select trigger for updates, transitions and assignments.
  - The "Issue commented" trigger fires on new comments, but not on edits (older docs).
  - Sources: [Atlassian Automation triggers docs](https://confluence.atlassian.com/automation101/jira-automation-triggers-1456179704.html); [older trigger docs](https://confluence.atlassian.com/display/AUTOMATION/Jira+automation+triggers)
- Community reports from 2026 describe inconsistent comment-trigger firing and actor quirks (anecdotal). — [Atlassian Community thread](https://community.atlassian.com/forums/Jira-questions/Comment-additions-do-not-fire-automation-triggers-on-atlassian/qaq-p/3252109)
- Rate limits:
  - 429 responses carry `Retry-After` in seconds. There is a burst limit, and `RateLimit-Reason` identifies the throttle type.
  - Atlassian recommends exponential backoff with a cap plus jitter.
  - Sources: [Atlassian rate-limiting](https://developer.atlassian.com/cloud/jira/platform/rate-limiting/) (via search summary); [JRACLOUD-69262](https://jira.atlassian.com/browse/JRACLOUD-69262)
- Third-party 2026 guides describe points-based hourly quotas, a per-issue write limit (10/min, 50/hr) and enforcement from 2 Mar 2026. The figures conflict between guides and are **unverified**. — [AnyGen](https://www.anygen.io/showcase/jira-cloud-api/index.html); [Activepieces](https://www.activepieces.com/blog/jira-cloud-api-auth-and-limits-for-developers-2026)
- sooperset retries reads on 429/5xx by default but not writes (`ATLASSIAN_RETRY_INCLUDE_WRITES=false`), to avoid duplicate comments or worklogs. — [.env.example](https://raw.githubusercontent.com/sooperset/mcp-atlassian/main/.env.example)

### Inferences
- Have the agent call get-transitions, show the human the exact `transition id → target status` mapping and any required fields, then call transition with the ID. Relying on name matching can choose the wrong transition when workflows share names (e.g. two "Done" paths).
- Before granting write access, check Automation rules on the target projects. One agent comment or transition can fan out to notifications, SLA changes, customer emails (JSM) or further transitions.
- Comments and worklogs are not idempotent. Retries after a timeout can duplicate them, so check before re-posting.

### Gaps
- I could not open the official Jira REST v3 transitions or ADF reference, or the rate-limiting page itself.
- I could not confirm the exact 2026 points-based quota numbers.
- I found no official doc on Automation loop prevention or rule actor behavior for API-originated changes.
