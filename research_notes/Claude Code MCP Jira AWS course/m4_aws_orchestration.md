# Orchestration patterns for LLM/agent workflows on AWS (as of Dec 2026)

> Method note: researched 2026-12-08. In this session, docs.aws.amazon.com and docs.powertools.aws.dev could not be fetched directly (blocked by the session network allowlist), so AWS-docs findings come from search-result extracts of those pages and from aws.amazon.com / code.claude.com pages. Each claim links to the original page. Re-check anything marked "verify" against the live page before teaching it as fact.

## 1. Deterministic workflow code vs LLM steps: the core decision rule

### Takeaway
AWS's own guidance is to make the outer process deterministic (Step Functions, or Lambda durable functions for code-first teams) and call an LLM/agent only for steps that need judgment over unstructured input (classify, extract, summarize, pick a tool). Agents decide *what*; workflow code controls *how*, plus retries, approvals, audit, and side effects.

### Cited Findings
- AWS Prescriptive Guidance best practice: "use Step Functions for controlled processes and Amazon Bedrock Agents for natural language interaction and flexible goal fulfillment." Step Functions is rated ideal for deterministic workflows and rigid for unstructured input — [Prescriptive Guidance: Orchestration models, from rule-based to AI-native](https://docs.aws.amazon.com/prescriptive-guidance/latest/agentic-ai-serverless/orchestration-models.html)
- AWS Compute Blog (airline rebooking example): orchestrating specialized AgentCore agents with Step Functions "gives you the reasoning power of generative AI with the guardrails of deterministic validation" — [AWS Compute Blog: Validating multi-agent decisions with Step Functions and Bedrock AgentCore](https://aws.amazon.com/blogs/compute/validating-multi-agent-decisions-with-step-functions-and-bedrock-agentcore/)
- June 3, 2026: Step Functions added an AgentCore-powered "agentic reasoning step" (calls the AgentCore managed harness via an InvokeHarness action, running model calls, tool execution and memory in one API call). Example uses: classifying a document, extracting fields from an unstructured form. **The harness integration was announced as preview**; preview regions listed in one locale were us-east-1, us-west-2, eu-central-1, ap-southeast-2 (verify) — [What's New, Jun 2026](https://aws.amazon.com/about-aws/whats-new/2026/06/aws-step-functions-agentcore); [AWS Compute Blog](https://aws.amazon.com/blogs/compute/validating-multi-agent-decisions-with-step-functions-and-bedrock-agentcore/). Note: AgentCore release notes later list "AgentCore Harness is now Generally Available" (date not captured; verify) — [AgentCore release notes](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/release-notes.html)
- March 2026: Step Functions added 28 new AWS SDK service integrations including Amazon Bedrock AgentCore — [What's New, Mar 2026 (JP)](https://aws.amazon.com/jp/about-aws/whats-new/2026/03/aws-sdk-integrations/)
- Prescriptive Guidance "Agentic AI patterns and workflows on AWS" separates *agent patterns* (single agent structure) from *workflow patterns* (how agents, tools and environments interact), frames agentic workflows as the next stage of event-driven architecture, and covers saga choreography, agent choreography, LLM routing; notes most real agents blend multiple patterns — [Agentic AI patterns: introduction](https://docs.aws.amazon.com/prescriptive-guidance/latest/agentic-ai-patterns/introduction.html); [Agentic workflow patterns](https://docs.aws.amazon.com/prescriptive-guidance/latest/agentic-ai-patterns/agentic-workflow-patterns.html); [LLM workflows](https://docs.aws.amazon.com/prescriptive-guidance/latest/agentic-ai-patterns/llm-workflows.html); [Workflow orchestration agents](https://docs.aws.amazon.com/prescriptive-guidance/latest/agentic-ai-patterns/workflow-orchestration-agents.html)
- Structured workflow patterns listed by AWS: chains, routing, parallelization, reflection loops — [Prescriptive Guidance: Agentic AI frameworks](https://docs.aws.amazon.com/prescriptive-guidance/latest/agentic-ai-frameworks/frameworks.html)
- Related Prescriptive Guidance: "Pattern 2: Agentic AI orchestration with Amazon Bedrock" (serverless) — [link](https://docs.aws.amazon.com/prescriptive-guidance/latest/agentic-ai-serverless/pattern-agentic-ai-orchestration.html); "Successful patterns for implementing agentic AI systems on AWS" (economics) — [link](https://docs.aws.amazon.com/prescriptive-guidance/latest/agentic-ai-economics/implementation.html)
- Well-Architected: there is a Generative AI Lens (updated) and a separate **Agentic AI Lens** with AGENTSEC best practices — [Architecture Blog: updated GenAI Lens](https://aws.amazon.com/blogs/architecture/announcing-the-updated-aws-well-architected-generative-ai-lens); [Agentic AI Lens appendix A](https://docs.aws.amazon.com/wellarchitected/latest/agentic-ai-lens/appendix-a.html)
- Community (not AWS-official, treat as opinion): Bedrock Agents reasoning traces don't satisfy audit needs the way Step Functions execution history does; high-volume automation is a poor fit for agents on cost — [FactualMinds comparison](https://www.factualminds.com/compare/aws-bedrock-agents-vs-step-functions/); "Give AI agents a workflow, not a blank check" — [AWS Builder Center](https://builder.aws.com/content/3LpJbWkkUH9gLNRebuwonuq3S98/give-ai-agents-a-workflow-not-a-blank-check)

### Inferences
- Practical rule for a junior engineer: if you can draw the flowchart in advance (states, transitions, approvals, compliance), write it as a state machine/durable function. Put the LLM in a single Task state with a strict JSON output schema, validate the output deterministically in the next state, and let only workflow code perform writes (DB, Jira, payments).
- Anything with side effects (send email, update ticket, charge card, deploy) should be a deterministic, idempotent step gated by validation or human approval, never an unconstrained agent tool call.

### Gaps
- Could not fetch the full text of the GenAI Lens "agentic" sections; exact best-practice IDs beyond GENSEC05-BP01 and AGENTSEC03 not verified.

## 2. AWS orchestration building blocks: Step Functions, Lambda (incl. durable functions), EventBridge, SQS

### Takeaway
Step Functions Standard (exactly-once, up to 1 year, supports waitForTaskToken) is the default for agent workflows with side effects or human approval; Express (up to 5 min, at-least-once async) only for short idempotent high-volume steps. Lambda durable functions (Dec 2025, GA) are the code-first alternative. Use SQS + DLQ for buffering and rate-limiting LLM calls, EventBridge for routing/scheduling.

### Cited Findings
**Step Functions**
- Standard: exactly-once workflow execution, up to one year; suited to non-idempotent actions (e.g., payments). Express: up to five minutes; asynchronous Express is at-least-once, synchronous Express is at-most-once; suited to idempotent actions — [Choosing workflow type](https://docs.aws.amazon.com/step-functions/latest/dg/choosing-workflow-type.html); [Serverless Lens: Express workflows](https://docs.aws.amazon.com/wellarchitected/latest/serverless-applications-lens/step-functions-workflows.html)
- `.waitForTaskToken` (callback) pattern is available in Standard workflows (not Express); Request-Response works in both — [Service integration patterns](https://docs.aws.amazon.com/step-functions/latest/dg/connect-to-resource.html)
- Bedrock optimized integration (since Nov 26, 2023): InvokeModel (and model customization) from a state; you must supply `Body`, Step Functions doesn't validate it; body up to 256 KiB, larger payloads via S3 `Input` location — [Invoke and customize Bedrock models with Step Functions](https://docs.aws.amazon.com/step-functions/latest/dg/connect-bedrock.html); [What's New Nov 2023](https://aws.amazon.com/about-aws/whats-new/2023/11/aws-step-functions-optimized-integration-bedrock); [AWS News Blog](https://aws.amazon.com/blogs/aws/build-generative-ai-apps-using-aws-step-functions-and-amazon-bedrock)
- No source confirmed `InvokeModel.waitForTaskToken`; the common human-approval pattern is: call the model in one state, then pause on a separate `.waitForTaskToken` state (Lambda/SQS/SNS) — [Builder Center: HITL for AI agents with Step Functions](https://builder.aws.com/content/3LagE3arOY9weEwVDIgPJuS2GWD/human-in-the-loop-for-ai-agents-with-step-functions)
- Retry fields: `BackoffRate` (default 2.0), `MaxDelaySeconds` (caps the interval; no cap if omitted), `JitterStrategy` (`FULL` or `NONE`, default `NONE`). Example: 3 s interval, rate 2, cap 5 s → 2nd and 3rd retries wait 5 s (vs 6 s and 12 s uncapped). Catchers work on Task, Parallel and Map states — [Handling errors in Step Functions](https://docs.aws.amazon.com/step-functions/latest/dg/concepts-error-handling.html)
- Distributed Map fails with `States.ExceedToleratedFailureThreshold` when failed items exceed the configured threshold — [Handling errors](https://docs.aws.amazon.com/step-functions/latest/dg/concepts-error-handling.html); overview — [Distributed Map](https://docs.aws.amazon.com/step-functions/latest/dg/distributed-map.html)
- Step Functions can save failed state runs to a DLQ; suited to multi-step dependent flows needing explicit retries, branching, timeouts and compensation — [Serverless Lens: Failure management](https://docs.aws.amazon.com/wellarchitected/latest/serverless-applications-lens/failure-management.html)

**Lambda durable functions (GA, announced Dec 2, 2025)**
- Checkpoint-and-replay "durable execution" in ordinary Lambda code; `steps` and `waits` (waits pause without compute charges); a logical workflow can run up to one year; after a crash the handler replays and skips completed steps — [Lambda durable functions docs](https://docs.aws.amazon.com/lambda/latest/dg/durable-functions.html); [What's New Dec 2025](https://aws.amazon.com/about-aws/whats-new/2025/12/lambda-durable-multi-step-applications-ai-workflows); [AWS News Blog](https://aws.amazon.com/blogs/aws/build-multi-step-applications-and-ai-workflows-with-aws-lambda-durable-functions/)
- At launch: US East (Ohio) only, Python and Node.js runtimes (Java via container images); durable setting chosen at function creation and cannot be changed on existing functions (region list may have expanded since; verify) — [Lambda durable functions docs](https://docs.aws.amazon.com/lambda/latest/dg/durable-functions.html); [product page](https://aws.amazon.com/lambda/lambda-durable-functions)
- AWS positions durable functions for code-first orchestration; Step Functions for JSON/visual definitions with broader service integrations — [AWS Compute Blog: fault-tolerant long-running apps with durable functions](https://aws.amazon.com/blogs/compute/building-fault-tolerant-long-running-application-with-aws-lambda-durable-functions); [Basic concepts](https://docs.aws.amazon.com/lambda/latest/dg/durable-basic-concepts.html); [Examples](https://docs.aws.amazon.com/lambda/latest/dg/durable-examples.html)

**SQS / EventBridge**
- Lambda + SQS partial batch responses (`ReportBatchItemFailures`) retry only failed messages; without it one failure re-queues the whole batch. Pair with a DLQ via the source queue's redrive policy (the Lambda async-invoke DLQ is a different thing and doesn't replace it) — [Lambda: SQS error handling](https://docs.aws.amazon.com/lambda/latest/operatorguide/sqs-retries.html); [Prescriptive Guidance: partial batch responses best practices](https://docs.aws.amazon.com/prescriptive-guidance/latest/lambda-event-filtering-partial-batch-responses-for-sqs/best-practices-partial-batch-responses.html); [Powertools batch utility](https://docs.aws.amazon.com/powertools/typescript/latest/features/batch/)
- EventBridge Pipes supports partial batch failure for SQS/stream sources with Lambda/Step Functions targets (`batchItemFailures`); enrichment steps do not support partial batch failure — [EventBridge Pipes batching and concurrency](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-pipes-batching-concurrency.html)

### Inferences
- Default choice for a course app: Step Functions Standard for any flow that has an LLM call + side effect + approval. Express only for sub-5-minute fan-out preprocessing where each step is idempotent.
- Put an SQS queue in front of LLM-calling consumers to absorb bursts and stay under Bedrock throughput quotas; set Lambda reserved concurrency to cap parallel model calls; retries with jitter (`JitterStrategy: FULL`) avoid retry storms on throttling.
- Plain Lambda max timeout is 15 minutes (900 s) — [Lambda quotas](https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html) (well-known, not re-fetched this session). Long agent loops therefore belong in Step Functions, durable functions, or AgentCore Runtime, not a single plain Lambda invocation.

### Gaps
- Exact Distributed Map `ToleratedFailurePercentage`/`MaxConcurrency` semantics and EventBridge Scheduler retry/DLQ settings not retrieved.
- Current durable-functions region/runtime list as of Dec 2026 not verified.

## 3. Amazon Bedrock AgentCore vs Bedrock Agents; running Claude on Bedrock and Claude Code with Bedrock

### Takeaway
AgentCore is AWS's modular, framework-agnostic agent platform (GA Oct 13, 2025): Runtime, Gateway (MCP tools), Memory, Identity, Observability, Code Interpreter, Browser; Policy and Evaluations went GA in March 2026. Bedrock Agents is now "Agents Classic," closed to new customers from July 30, 2026; AWS recommends migrating to AgentCore. Claude Code uses Bedrock via `CLAUDE_CODE_USE_BEDROCK=1` with pinned inference profile IDs.

### Cited Findings
**AgentCore status**
- AgentCore GA on Oct 13, 2025 — [What's New Oct 2025](https://aws.amazon.com/about-aws/whats-new/2025/10/amazon-bedrock-agentcore-available); [ML Blog: AgentCore GA](https://aws.amazon.com/blogs/machine-learning/amazon-bedrock-agentcore-is-now-generally-available/)
- Policy (preview Dec 2, 2025) intercepts every tool call through Gateway; Cedar-based — [What's New Dec 2025: Policy & Evaluations preview](https://aws.amazon.com/about-aws/whats-new/2025/12/amazon-bedrock-agentcore-policy-evaluations-preview)
- **Policy GA March 3, 2026**; **Evaluations GA March 31, 2026** (13 built-in evaluators for quality, safety, task completion, tool use; online on live traces and on-demand for CI/CD; nine regions at GA) — [AWS News Blog](https://aws.amazon.com/blogs/aws/amazon-bedrock-agentcore-adds-quality-evaluations-and-policy-controls-for-deploying-trusted-ai-agents/); [What's New Mar 2026: Evaluations GA](https://aws.amazon.com/about-aws/whats-new/2026/03/agentcore-evaluations-generally-available)
- Release notes also list later GA items: AgentCore Harness GA, Batch Evaluations GA; plus VPC egress for Identity/Gateway/Runtime and Memory `IngestData` for direct long-term memory ingestion. A June 2026 CDK note says the CDK Policy submodule is still alpha (CDK construct maturity, not service status) — [AgentCore release notes](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/release-notes.html)
- Gateway uses MCP so agents discover and call enterprise APIs, databases and SaaS tools through one secure endpoint — [Prescriptive Guidance: AgentCore](https://docs.aws.amazon.com/prescriptive-guidance/latest/agentic-ai-frameworks/amazon-bedrock-agentcore.html); [AgentCore FAQs](https://aws.amazon.com/bedrock/agentcore/faqs/)
- Identity: token vault for OAuth 2.0 tokens, client credentials and API keys, bound to the specific agent+user that obtained them, KMS-encrypted (CMK supported); auto-creates a Secrets Manager secret per outbound credential provider, or references your existing secret; supports client-credentials (M2M), authorization-code (3LO), and token-exchange (OBO) grants; refreshes expired tokens — [AgentCore Identity features](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/key-features-and-benefits.html); [Outbound credential provider](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/identity-outbound-credential-provider.md); [ML Blog: Introducing AgentCore Identity](https://aws.amazon.com/blogs/machine-learning/introducing-amazon-bedrock-agentcore-identity-securing-agentic-ai-at-scale); [ML Blog: reference your own Secrets Manager secrets](https://aws.amazon.com/blogs/machine-learning/reference-your-own-aws-secrets-manager-secrets-in-amazon-bedrock-agentcore-identity/); [Security Blog](https://aws.amazon.com/blogs/security/securing-ai-agents-with-amazon-bedrock-agentcore-identity); [Gateway outbound auth](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/gateway-outbound-auth.html)

**Bedrock Agents vs AgentCore**
- Amazon Bedrock Agents (Nov 2023) is now "Agents Classic," **not open to new customers from July 30, 2026**; AWS recommends migrating to AgentCore — [Bedrock User Guide: Agents Classic maintenance mode](https://docs.aws.amazon.com/bedrock/latest/userguide/agents-classic-maintenance-mode.html)
- AWS describes AgentCore as a serverless platform for custom, modular agents "when managed Bedrock Agents or direct model invocations are not sufficient," usable with any framework — [Prescriptive Guidance: AgentCore](https://docs.aws.amazon.com/prescriptive-guidance/latest/agentic-ai-frameworks/amazon-bedrock-agentcore.html); comparison — [Builder Center: managed vs modular](https://builder.aws.com/content/3BfYvUNKt1db2KOxfT2j9SOPVsX/choosing-between-managed-vs-modular-ai-agents-amazon-bedrock-agents-vs-amazon-bedrock-agentcore)

**Claude on Bedrock**
- Global cross-Region inference profiles exist for Claude Opus 4.6 / Sonnet 4.6 (e.g., `global.anthropic.claude-opus-4-6-v1`, `global.anthropic.claude-sonnet-4-6`) and 4.5-family models; rollout expanded region by region — [ML Blog: India global CRIS](https://aws.amazon.com/blogs/machine-learning/access-anthropic-claude-models-in-india-on-amazon-bedrock-with-global-cross-region-inference); [ML Blog: SE Asia](https://aws.amazon.com/blogs/machine-learning/global-cross-region-inference-for-latest-anthropic-claude-opus-sonnet-and-haiku-models-on-amazon-bedrock-in-thailand-malaysia-singapore-indonesia-and-taiwan); authoritative table — [Supported Regions and models for inference profiles](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-profiles-support.html); [Global cross-Region inference](https://docs.aws.amazon.com/bedrock/latest/userguide/global-cross-region-inference.html)
- Claude Code docs reference newer IDs (Opus 4.8, Opus 5.5 as default `opus` on Bedrock; Sonnet 5 on Mantle), e.g., `us.anthropic.claude-opus-4-8`, `us.anthropic.claude-sonnet-4-6`, `us.anthropic.claude-haiku-4-5-20251001-v1:0` — [Claude Code on Amazon Bedrock](https://code.claude.com/docs/en/amazon-bedrock)

**Claude Code with Bedrock (code.claude.com)** — all from [Claude Code on Amazon Bedrock](https://code.claude.com/docs/en/amazon-bedrock)
- One-time: submit Anthropic use-case form in Bedrock Model catalog (or `PutUseCaseForModelAccess` from the Org management account; extends to child accounts).
- Easiest: run `claude`, choose 3rd-party platform > Amazon Bedrock, or `/setup-bedrock`; wizard writes `env` to `~/.claude/settings.json`.
- Manual: `CLAUDE_CODE_USE_BEDROCK=1`, `AWS_REGION` (falls back to `AWS_DEFAULT_REGION`, profile region, then `us-east-1`); optional `ANTHROPIC_BEDROCK_BASE_URL`, `ANTHROPIC_SMALL_FAST_MODEL_AWS_REGION`.
- Credentials: default AWS SDK chain (SSO profile via `aws sso login` + `AWS_PROFILE`, `aws login` console creds, env keys, instance/task roles) or Bedrock API key `AWS_BEARER_TOKEN_BEDROCK` (short-term keys up to 12 h preferred for production). `awsAuthRefresh` / `awsCredentialExport` settings for SSO refresh.
- **Pin models** for teams: `ANTHROPIC_DEFAULT_OPUS_MODEL`, `ANTHROPIC_DEFAULT_SONNET_MODEL`, `ANTHROPIC_DEFAULT_HAIKU_MODEL` (or `ANTHROPIC_MODEL`, incl. application inference profile ARNs; `modelOverrides` for per-version ARNs). Unpinned, `opus` resolves to Opus 5.5 and you pay Opus rates. `ANTHROPIC_BEDROCK_REGION_PREFIX` = us/eu/apac/jp/au/global.
- Minimum IAM: `bedrock:InvokeModel`, `bedrock:InvokeModelWithResponseStream`, `bedrock:ListInferenceProfiles`, `bedrock:GetInferenceProfile` on inference-profile / application-inference-profile / foundation-model ARNs, plus `aws-marketplace:ViewSubscriptions/Subscribe` conditioned on `aws:CalledViaLast = bedrock.amazonaws.com`. Docs recommend a dedicated AWS account for Claude Code.
- Caveats: WebSearch tool not available on Bedrock; `/logout` unavailable; "on-demand throughput isn't supported" error means use an inference profile ID; Guardrails via `ANTHROPIC_CUSTOM_HEADERS` (`X-Amzn-Bedrock-GuardrailIdentifier`/`Version`); service tiers via `ANTHROPIC_BEDROCK_SERVICE_TIER` (default/flex/priority); Mantle endpoint (`CLAUDE_CODE_USE_MANTLE=1`, Anthropic-API shape, separate `bedrock-mantle:` IAM actions, allowlisted models).

### Inferences
- For a course app: use AgentCore Runtime only when you truly need a long-running, tool-using agent session; use Gateway to expose your app's APIs/Jira as MCP tools with Policy (Cedar) enforcing which tools an agent may call; use Identity rather than handing tokens to the model. For one-shot classification/extraction, a direct Bedrock InvokeModel/Converse call from Step Functions is simpler and cheaper.
- Do not start new projects on Bedrock Agents Classic.

### Gaps
- AgentCore Memory (short- vs long-term strategies) and Observability details not retrieved beyond release-note mentions.
- GA dates for Harness and Batch Evaluations not captured.
- Exact list of Claude models on Bedrock in Dec 2026 (e.g., Opus 4.8 / 5.5 Bedrock regions) not verified against the AWS table.

## 4. Idempotency, retries, partial failures, DLQs, saga/compensation

### Takeaway
Every step that an LLM workflow can re-run (retries, at-least-once delivery, Express, replay) must be idempotent: use Powertools idempotency (DynamoDB-backed) keyed on a stable business ID; use partial batch responses + DLQs on SQS; model multi-step side effects as a saga with explicit compensation states in Step Functions.

### Cited Findings
- Powertools idempotency utility: stores records in DynamoDB with `status`, `expiry_timestamp`, and `in_progress_expiry_timestamp`; expires in-progress records if the Lambda times out mid-run; TTL attribute conventionally `expiration`; role needs `dynamodb:GetItem/PutItem/UpdateItem/DeleteItem`; one table can serve many functions; ~2 DynamoDB requests per invocation; for responses >400 KB use Redis persistence — [Powertools Python idempotency](https://docs.aws.amazon.com/powertools/python/2.30.1/utilities/idempotency/); [Powertools TypeScript idempotency](https://docs.aws.amazon.com/powertools/typescript/main/features/idempotency/)
- Express async workflows are at-least-once, so steps can run more than once; Standard is exactly-once for workflow steps (the Lambdas they invoke can still be retried by your Retry config) — [Choosing workflow type](https://docs.aws.amazon.com/step-functions/latest/dg/choosing-workflow-type.html)
- SQS partial batch responses + DLQ redrive policy (see section 2) — [Prescriptive Guidance: partial batch responses](https://docs.aws.amazon.com/prescriptive-guidance/latest/lambda-event-filtering-partial-batch-responses-for-sqs/best-practices-partial-batch-responses.html)
- Saga: failure-management pattern where failed transactions trigger compensating steps that reverse earlier changes; Step Functions implementation in Prescriptive Guidance; caveat that compensations add programming complexity — [Implement the serverless saga pattern using Step Functions](https://docs.aws.amazon.com/prescriptive-guidance/latest/patterns/implement-the-serverless-saga-pattern-by-using-aws-step-functions); [Saga orchestration pattern](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/saga-orchestration.html); [Saga pattern (data persistence)](https://docs.aws.amazon.com/prescriptive-guidance/latest/modernization-data-persistence/saga-pattern.html); [Compute Blog: saga orchestration](https://aws.amazon.com/blogs/compute/building-a-serverless-distributed-application-using-a-saga-orchestration-pattern)
- Stable correlation IDs prevent duplicate Jira issues on retries (EventBridge → Lambda → Jira REST, DynamoDB mapping table, Secrets Manager for Jira creds) — [AWS DevOps Blog: integrate DevOps Agent with third-party tools via EventBridge](https://aws.amazon.com/blogs/devops/integrate-aws-devops-agent-with-third-party-tools-using-amazon-eventbridge/)
- Bound compensation retries and alert a human after a limit (community advice) — [Pluralsight: saga with Lambda and Step Functions](https://www.pluralsight.com/resources/blog/cloud/how-the-saga-pattern-manages-failures-with-aws-lambda-and-step-functions)

### Inferences
- Idempotency key choice: use a business key (e.g., `jira_issue_key + action + version`, or Step Functions `$$.Execution.Id` + state name), never the LLM's output text, since LLM output differs per retry.
- LLM calls themselves are not idempotent (non-deterministic output): cache/persist the model result once (S3/DynamoDB) and have downstream steps read the stored result, so retries of downstream writes don't re-call the model and get a different answer. Durable functions' step checkpointing gives this automatically.
- Throttling (`ThrottlingException` from Bedrock) should get Retry with backoff + FULL jitter; validation/schema failures of LLM output should Catch to a "repair or escalate to human" branch rather than infinite retry.

### Gaps
- Could not retrieve the current Powertools default expiry (believed 1 hour) or payload-validation details; verify on the live Powertools page.

## 5. Least-privilege IAM and secrets for agents

### Takeaway
Give each agent/step its own narrowly scoped role (start from zero, add per-task permissions, split read vs write), generate/refine policies with IAM Access Analyzer from CloudTrail, use short-lived credentials and AgentCore Identity/Secrets Manager for third-party tokens, and never put secrets in prompts.

### Cited Findings
- GenAI Lens GENSEC05-BP01: implement least privilege and permission boundaries for agentic workflows; Bedrock agents have execution roles and Flows have service roles, both should be least-privilege with explicit resource ARNs per action; risk of not doing it: High — [GENSEC05-BP01](https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/gensec05-bp01.html); [GenAI Lens: Security](https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/security.html)
- Agentic AI Lens AGENTSEC03-BP03: start agent roles with no permissions, add only what each task needs, use IAM Access Analyzer to generate policies from CloudTrail activity — [AGENTSEC03-BP03](https://docs.aws.amazon.com/wellarchitected/latest/agentic-ai-lens/agentsec03-bp03.html)
- AGENTSEC03 maturity model: from shared API keys/reused roles (low) to short-lived credentials, permission boundaries on every agent role, just-in-time elevation for high-risk operations, continuous validation against CloudTrail (high) — [AGENTSEC03](https://docs.aws.amazon.com/wellarchitected/latest/agentic-ai-lens/agentsec03.html)
- AgentCore Identity token vault + Secrets Manager integration; credentials bound to agent+user; OBO token exchange — see section 3 — [AgentCore Identity features](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/key-features-and-benefits.html)
- AgentCore Policy (Cedar, GA Mar 2026) enforces tool-call authorization at Gateway — [AWS News Blog](https://aws.amazon.com/blogs/aws/amazon-bedrock-agentcore-adds-quality-evaluations-and-policy-controls-for-deploying-trusted-ai-agents/)
- Jira integration example stores Jira API creds in Secrets Manager, not code — [AWS DevOps Blog](https://aws.amazon.com/blogs/devops/integrate-aws-devops-agent-with-third-party-tools-using-amazon-eventbridge/)
- Claude Code docs: AWS warns against IAM user access keys for real workloads; prefer SSO/temporary creds; dedicated AWS account for Claude Code; restrict Resource to specific inference profile ARNs — [Claude Code on Amazon Bedrock](https://code.claude.com/docs/en/amazon-bedrock)

### Inferences
- Concrete pattern: `agent-read-role` (Get/Query/Describe only, used by LLM-driven tool steps) and `workflow-write-role` (Put/Update, used only by deterministic post-validation/post-approval states). The model never holds the write role.
- Secrets: Lambda fetches from Secrets Manager at runtime (or via AgentCore Identity); tool results returned to the model should be redacted; the prompt contains IDs, never keys.

### Gaps
- No AWS page found specifically prescribing "separate read and write roles for agents" by that name; it is an inference from the least-privilege BPs above.

## 6. Human-in-the-loop approval on AWS

### Takeaway
Canonical pattern: Step Functions Standard state with `.waitForTaskToken` → Lambda stores the token (DynamoDB) and notifies (SNS/Slack/email/Jira) with an approval ID → reviewer hits an authenticated API Gateway endpoint → Lambda calls `SendTaskSuccess`/`SendTaskFailure`; add `HeartbeatSeconds`/`TimeoutSeconds` for deadlines and route rejection/timeout to compensation.

### Cited Findings
- Serverless manual approval: Lambda acquires the task token, application returns it via API Gateway — [Compute Blog: manual approval steps in Step Functions + API Gateway](https://aws.amazon.com/blogs/compute/implementing-serverless-manual-approval-steps-in-aws-step-functions-and-amazon-api-gateway/)
- Approval handler "authenticates the reviewer, checks that the request is still pending, retrieves the associated task token, and calls the Step Functions SendTaskSuccess API"; workflow pauses instead of polling — [Builder Center: Pause the AI, not the user](https://builder.aws.com/content/3LbXRvv6K6fog2q4fhbGi11eBw8/pause-the-ai-not-the-user-building-human-in-the-loop-workflows-with-aws-step-functions)
- Deadlines, escalation and four-eyes check with `waitForTaskToken`; token stored in DynamoDB, SNS message carries only an approval ID (not the token) — [Builder Center: HITL for AI agents](https://builder.aws.com/content/3LagE3arOY9weEwVDIgPJuS2GWD/human-in-the-loop-for-ai-agents-with-step-functions)
- Token available as `$$.Task.Token` in the state's parameters — [Medium (SSENSE): Sagas with Step Functions advanced](https://medium.com/ssense-tech/implementing-sagas-using-aws-step-functions-advanced-concepts-56b95891124a)
- Callback pattern requires Standard workflows — [Service integration patterns](https://docs.aws.amazon.com/step-functions/latest/dg/connect-to-resource.html)
- Lambda durable functions also support pausing for external events/waits without compute charges (code-first alternative) — [Lambda durable functions](https://docs.aws.amazon.com/lambda/latest/dg/durable-functions.html)

### Inferences
- With Jira as the human surface: the waiting Lambda creates/updates a Jira issue with the approval ID; a Jira Automation webhook on transition (Approved/Rejected) calls API Gateway, which looks up the token and resumes the workflow. Keep the token server-side only.

### Gaps
- No official AWS reference architecture found that uses Jira specifically as the approval UI.

## 7. Jira as human-work state vs app runtime state (DynamoDB)

### Takeaway
No official AWS guidance on a Jira-as-source-of-truth sync was found. Available patterns: keep runtime/workflow state in DynamoDB/Step Functions, treat Jira as the human-facing projection, link them with a DynamoDB mapping table (internal ID ↔ Jira key), push changes via EventBridge → idempotent Lambda → Jira REST, and pull Jira changes via webhooks (or Atlassian's EventBridge integration for JSM).

### Cited Findings
- AWS pattern: EventBridge rule → Lambda → Jira Cloud REST API, Secrets Manager for creds, DynamoDB for task-to-issue mapping — [AWS DevOps Blog](https://aws.amazon.com/blogs/devops/integrate-aws-devops-agent-with-third-party-tools-using-amazon-eventbridge/)
- Stable investigation ID used to correlate retries and prevent duplicate Jira issues — [re:Post: Closing the Jira incident loop](https://www.repost.aws/articles/ARLsVl2Y7tSLi7AdWHUDeT-Q/closing-the-jira-incident-loop-with-aws-devops-agent)
- Jira automation webhook → AWS as a trigger (bidirectional example) — [re:Post: Bidirectional Jira ↔ AWS DevOps Agent](https://www.repost.aws/articles/ARuA3qtQjoSkOHidkTpP0Wng/bidirectional-jira-%E2%86%94-aws-dev-ops-agent-integration)
- Jira Service Management Cloud has a native Amazon EventBridge integration — [Atlassian: integrate with Amazon EventBridge](https://support.atlassian.com/jira-service-management-cloud/docs/integrate-with-amazon-eventbridge)
- Polling sync (Jira → DynamoDB on a loop) is an alternative, non-event-driven — [Tines story](https://www.tines.com/library/stories/1229869/routinely-sync-jira-issue-details-with-dynamodb)
- Vendor two-way sync using DynamoDB Streams (marketing claims, unverified) — [Stacksync](https://www.stacksync.com/integrations/dynamo-db-and-jira)

### Inferences
- Recommended split for the course: DynamoDB (+ Step Functions execution history) = authoritative machine state (status enums, idempotency records, LLM outputs, approvals with timestamps). Jira = authoritative for human decisions/assignment/comments. Each field has exactly one owner system; sync is one-way per field to avoid conflicts. Use DynamoDB Streams or workflow states to emit changes to Jira, and Jira webhooks (verified with a shared secret) to feed decisions back.
- Store the Jira issue key on the DynamoDB item and the internal ID in a Jira custom field/label for two-way lookup.

### Gaps
- No AWS-authored guidance on conflict resolution when both Jira and DynamoDB change the same field; none found from Atlassian either.
