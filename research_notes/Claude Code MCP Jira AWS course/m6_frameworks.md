# Module 6: When and which agent frameworks / managed agent platforms to adopt (as of Dec 2026)

Audience: a junior engineer who works without a framework today (Claude Code + MCP + Jira) and builds apps on AWS.

Method note: The research session could not reach the langchain.com, docs.langchain.com, academy.langchain.com or beri.net hosts directly (DNS was blocked by the sandbox network allowlist). So every LangChain claim below comes from search-engine snippets and indexed pages, not from reading the pages. Anthropic pages (anthropic.com, platform.claude.com, code.claude.com) were fetched and read directly. AWS facts come from search snippets of aws.amazon.com and docs.aws.amazon.com.

## 1. Anthropic guidance: "Building effective agents", the Claude Agent SDK, and Claude Managed Agents

### Takeaway
Anthropic's guidance is still "start with the simplest thing; add complexity only when needed". Anthropic now has three tiers above the raw Messages API. (1) The Claude Agent SDK (Python/TS) embeds the Claude Code agent loop in a process you run, so it is the natural next step from a Claude Code workflow. (2) Claude Managed Agents (public beta since April 2026) hosts the harness, sandbox, sessions and cron schedules for you, including on Amazon Bedrock. (3) The Messages API / Client SDK is for fully custom loops.

### Cited Findings
**"Building effective agents" (Dec 19, 2024)**
- Definitions: "Workflows are systems where LLMs and tools are orchestrated through predefined code paths." "Agents ... are systems where LLMs dynamically direct their own processes and tool usage." — [Anthropic Engineering](https://www.anthropic.com/engineering/building-effective-agents)
- "we recommend finding the simplest solution possible, and only increasing complexity when needed." — [Anthropic Engineering](https://www.anthropic.com/engineering/building-effective-agents)
- Agents fit "open-ended problems where it's difficult or impossible to predict the required number of steps." — [Anthropic Engineering](https://www.anthropic.com/engineering/building-effective-agents)
- Three core principles: keep the design simple, make planning transparent, and craft the agent-computer interface (ACI) through tool docs and testing. — [Anthropic Engineering](https://www.anthropic.com/engineering/building-effective-agents)
- The current version of the page names the Claude Agent SDK, the Strands Agents SDK (AWS), Rivet and Vellum as frameworks. Its advice is that frameworks help with routine plumbing, but developers should understand the code underneath, because wrong assumptions about what the framework does are a common source of error. — [Anthropic Engineering](https://www.anthropic.com/engineering/building-effective-agents); summarized in [Simon Willison](https://simonwillison.net/2024/Dec/20/building-effective-agents)
- Anthropic found that the most successful teams used "simple, composable patterns" rather than complex frameworks. — [Anthropic](https://www.anthropic.com/research/building-effective-agents)

**Claude Agent SDK (formerly the Claude Code SDK)**
- "Build production AI agents with Claude Code as a library." It provides "the same tools, agent loop, and context management that power Claude Code, programmable in Python and TypeScript." — [Agent SDK overview](https://code.claude.com/docs/en/agent-sdk/overview) (platform.claude.com/docs/en/agent-sdk/overview now redirects here with a 307)
- Capabilities: built-in tools (file read/write/edit, commands, web search), hooks, subagents, MCP, permissions, sessions (resume or fork), skills/commands/memory loaded from `.claude/`, and plugins. — [Agent SDK overview](https://code.claude.com/docs/en/agent-sdk/overview)
- Anthropic's comparison table:
  - Agent SDK = "Embed Claude Code's agent in your own Python or TypeScript application, in a process you operate".
  - CLI = interactive work and one-off tasks.
  - Client SDK = direct API access; you write the tool loop.
  - Managed Agents = "Have Anthropic host the agent". — [Agent SDK overview](https://code.claude.com/docs/en/agent-sdk/overview)
- Other languages can drive the same loop through `claude -p --output-format json` as a subprocess. — [Agent SDK overview](https://code.claude.com/docs/en/agent-sdk/overview)
- A migration guide covers moving from the old Claude Code SDK packages. The SDKs live at github.com/anthropics/claude-agent-sdk-python and claude-agent-sdk-typescript. — [Agent SDK overview](https://code.claude.com/docs/en/agent-sdk/overview)
- Constraint: third-party products must use API-key auth, not claude.ai login or rate limits, unless previously approved. The SDK is governed by Anthropic's Commercial Terms. — [Agent SDK overview](https://code.claude.com/docs/en/agent-sdk/overview)

**Claude Managed Agents (public beta)**
- "Pre-built, configurable agent harness that runs in managed infrastructure. Best for long-running tasks and asynchronous work." — [Managed Agents overview](https://platform.claude.com/docs/en/managed-agents/overview)
- Concepts:
  - Agent: model, system prompt, tools, MCP servers, skills.
  - Environment: an Anthropic-managed cloud sandbox or a self-hosted sandbox.
  - Session: a running agent instance.
  - Events: messages exchanged with the agent, streamed over SSE. You can steer or interrupt a running session. — [Managed Agents overview](https://platform.claude.com/docs/en/managed-agents/overview)
- Recommended for:
  - long-running work (minutes to hours)
  - secure sandboxes
  - self-hosted sandboxes, or the whole service self-hosted
  - stateful sessions with persistent filesystems
  - cron-style "scheduled deployments" — [Managed Agents overview](https://platform.claude.com/docs/en/managed-agents/overview)
- Beta header `managed-agents-2026-04-01`; enabled by default for all API accounts. Endpoints: `/v1/agents`, `/v1/sessions`, `/v1/environments`. — [Managed Agents overview](https://platform.claude.com/docs/en/managed-agents/overview)
- Available on the Claude API, **Amazon Bedrock**, Claude Platform on AWS, and Google Cloud (Anthropic-managed), all in beta. Some features differ by platform. — [Managed Agents overview](https://platform.claude.com/docs/en/managed-agents/overview)
- Not eligible for ZDR or HIPAA. The one exception is self-hosted Managed Agents under Legacy ZDR. — [Managed Agents overview](https://platform.claude.com/docs/en/managed-agents/overview)
- Public beta launched April 2026. — [InfoQ](https://infoq.com/news/2026/04/anthropic-managed-agents); [Claude blog](https://claude.com/blog/claude-managed-agents)
- Pricing reported as token rates plus about $0.08 per session-hour, with no platform or seat fee. This figure comes from secondary search snippets only. — [Better Stack guide](https://betterstack.com/community/guides/ai/claude-managed-agents/) (unverified against Anthropic's pricing page)

### Inferences
- For this engineer, the lowest-friction path from "Claude Code workflow" to "deployable agent" is:
  1. Package the existing `.claude/` skills and MCP config.
  2. Run them via the Agent SDK in a container they operate (e.g. ECS/Lambda/AgentCore Runtime), **or**
  3. Hand hosting to Managed Agents, possibly through Bedrock to stay inside AWS billing and IAM.

  Either path avoids learning a graph framework.
- Managed Agents covers many of the reasons people historically adopted LangGraph Platform: hosted sessions, persistence, scheduling and steering.

### Gaps
- The official Managed Agents per-hour price could not be confirmed on an Anthropic pricing page in this session.
- I did not check whether Managed Agents on Bedrock has feature parity with the Claude API version (for example scheduled deployments or MCP tunnels). The docs only say "some features ... differ".

## 2. The LangChain stack: LangGraph, Deep Agents, LangSmith Deployment, LangSmith Fleet

### Takeaway
- **LangGraph** (v1.0 since Oct 2025): a low-level open-source orchestration library with checkpointed state, `interrupt()`-based human-in-the-loop, and thread-scoped resumption.
- **Deep Agents**: an open-source "harness" on LangChain/LangGraph that provides planning, a virtual filesystem, subagents and memory. It is conceptually LangChain's answer to the Claude Code / Agent SDK harness.
- **LangSmith Deployment** (formerly LangGraph Platform / LangGraph Cloud): paid hosting for agent servers. It now includes "Managed Deep Agents", in public beta since Aug 2026.
- **LangSmith Fleet** (renamed from Agent Builder, Mar 2026): a no-code enterprise workspace for creating and governing agents.
- **Pricing**: seat-based (Developer free / Plus $39 per seat per month) plus usage (deployment runs and uptime). Third-party sources report a metering change in Oct 2026 that I could not verify.

### Cited Findings
**LangGraph**
- LangGraph 1.0 released October 2025 as the stable major release; durable execution, checkpointing and HITL are first-class. — [LangChain blog](https://www.langchain.com/blog/langchain-langgraph-1dot0); [LangGraph v1 release notes](https://docs.langchain.com/oss/javascript/releases/langgraph-v1)
- Durable execution saves each step's state to a durable store, so runs can resume after a failure or a pause for review. — [LangGraph durable execution docs](https://docs.langchain.com/oss/python/langgraph/durable-execution)
- HITL: `interrupt()` pauses a run and `Command` resumes it. It needs a checkpointer ("use a durable checkpointer in production") and a thread ID. — [LangGraph HITL docs](https://docs.langchain.com/oss/python/langgraph/human-in-the-loop); [Checkpointers](https://docs.langchain.com/oss/python/langgraph/checkpointers)
- Counterpoint from a vendor: Temporal argues that checkpoints are not full durable execution, because a LangGraph run lives in one process. Temporal sells a LangGraph plugin to address this. — [Temporal blog](https://temporal.io/blog/temporal-langgraph-plugin-durable-execution)

**Deep Agents**
- A harness built on LangChain and LangGraph that adds planning, a virtual filesystem for context, subagent spawning (subagents "quarantine heavy subtasks and return only final results"), skills and long-term memory. Available in Python and JS. — [Deep Agents overview (Python)](https://docs.langchain.com/oss/python/deepagents/overview); [Deep Agents harness (JS)](https://docs.langchain.com/oss/javascript/deepagents/harness); [deepagentsjs GitHub](https://github.com/langchain-ai/deepagentsjs)
- LangChain explicitly markets a deploy path as "an open alternative to Claude Managed Agents". — [LangChain blog (title only seen in search)](https://langchain.com/blog/deep-agents-deploy-an-open-alternative-to-claude-managed-agents)
- **Managed Deep Agents** (hosted on LangSmith):
  - Public beta announced Aug 2026, updated Nov 2, 2026. — [LangChain blog](https://langchain.com/blog/managed-deep-agents-is-now-in-public-beta)
  - Available on LangSmith Cloud and BYOC; one JS docs page says US region only. — [Managed Deep Agents overview](https://docs.langchain.com/langsmith/managed-deep-agents-overview)
  - CLI: `mda dev` / `mda deploy`. — [Managed Deep Agents deploy](https://docs.langchain.com/langsmith/managed-deep-agents-deploy)
  - Several docs pages still say "private beta". — per search snippets

**LangSmith Deployment (formerly LangGraph Platform)**
- Indirect evidence of the rename: LangChain's support KB article is now titled "...LangSmith Deployments on the Startup plan" but keeps the old URL slug "langgraph-cloud-deployments". — [LangChain KB](https://support.langchain.com/articles/2780309193-what-pricing-and-discounts-are-available-for-langgraph-cloud-deployments-on-the-startup-plan)
- Deployment options: Cloud (SaaS), Hybrid (agent servers in your infrastructure, traces to LangSmith), and self-hosted. Self-hosted Deployment requires an Enterprise plan; observability and evaluation do not need Deployment. — [Self-hosted docs](https://docs.langchain.com/langsmith/self-hosted); [Hybrid](https://docs.langchain.com/langsmith/hybrid); [Enable LangSmith Deployment](https://docs.langchain.com/langsmith/deploy-self-hosted-full-platform)
- Pricing:
  - Developer plan free (1 seat); Plus $39 per seat per month plus pay-as-you-go. Plus includes one free dev-sized deployment. — [LangSmith pricing](https://www.langchain.com/langsmith-pricing); [Pricing](https://www.langchain.com/pricing)
  - Deployment runs reported at $0.005 per end-to-end run. A HITL resume counts as a new run. — [LangSmith billing docs](https://docs.langchain.com/langsmith/billing/index.html)
  - An older page lists uptime at $0.0007/min (dev) and $0.0036/min (prod), possibly outdated. — [LangGraph Platform pricing (legacy)](https://langchain.com/pricing-langgraph-platform)
  - Third parties report a move to "LCU/LSU" metering from Oct 1, 2026. Not confirmed officially. — [ZenML](https://www.zenml.io/blog/langsmith-pricing)
- LangSmith observability and evaluation are framework-agnostic: they cover tracing, offline/online evals and monitoring "whether you're building with LangChain or not". — [What is LangSmith?](https://www.langchain.com/resources/what-is-langsmith); [LangChain on X](https://x.com/LangChain/status/1866898240999686223)

**LangSmith Fleet**
- Launched Mar 19, 2026 as "an enterprise workspace for creating, using, and managing your fleet of agents". Renamed from LangSmith Agent Builder. Features: agent identity and sharing, a credentials/permissions model, and approval before sensitive actions. Positioned as no-code for non-technical teams. — [LangChain blog: Introducing LangSmith Fleet](https://www.langchain.com/blog/introducing-langsmith-fleet); [blockchain.news (secondary)](https://blockchain.news/news/langchain-langsmith-fleet-enterprise-ai-agent-management)
- Later additions (June 2026, secondary only): On-Call Copilot, computer use, Slack notifications. — [developersdigest (secondary)](https://www.developersdigest.tech/blog/langsmith-fleet-agent-on-call)

### Inferences
- Of the LangChain pieces, **LangSmith observability and evals** are the most relevant to this engineer. They work without LangChain code and could trace Agent SDK or Strands agents.
- LangGraph earns its complexity only when the engineer needs explicit graph control and checkpointed resume.
- Fleet targets enterprise or non-technical agent builders, not a junior engineer's app stack.
- Managed Deep Agents and Claude Managed Agents now compete directly as "hosted harness" products. Maturity is similar: both are beta in 2026.

### Gaps
- Official LangSmith pricing for Fleet and Managed Deep Agents could not be read, because langchain.com was blocked.
- The Oct 2026 metering change is unverified.
- I could not confirm the exact date of the "LangGraph Platform" to "LangSmith Deployment" rename from a primary source.

## 3. AWS-native options (Bedrock AgentCore, Strands Agents) and brief context on others

### Takeaway
- **Amazon Bedrock AgentCore** is a set of individually usable, consumption-priced services that work with any framework: Runtime, Memory, Gateway, Identity, Policy, Observability, Evaluations, Browser and Code Interpreter. It fits an engineer already on AWS who needs hosting, auth and memory without adopting a framework.
- **Strands Agents** is AWS's open-source, model-driven SDK (Python, plus TypeScript at v1.0), with first-class deployment to AgentCore.

### Cited Findings
- AgentCore pricing model:
  - Consumption-based with no upfront commitment, and each capability can be used on its own. — [AgentCore pricing](https://aws.amazon.com/bedrock/agentcore/pricing/)
  - Runtime bills active CPU and memory per session. Gateway bills per MCP operation, search query and indexed tool. Memory bills per record/GB. Identity is free through Runtime or Gateway. Observability bills at CloudWatch rates. — [AgentCore pricing](https://aws.amazon.com/bedrock/agentcore/pricing/); [AgentCore FAQs](https://aws.amazon.com/bedrock/agentcore/faqs/); [AWS China pricing](https://www.amazonaws.cn/en/agentcore/pricing/)
  - Third-party reports of "Runtime v2" memory pricing ($0.0169 vs $0.00945 per GB-hour) are unverified. — [FourWeekMBA](https://fourweekmba.com/ai-aws-agentcore-runtime-v2-charges-79-more-per-gb-of-memory/)
- Gateway turns APIs and Lambda functions into MCP-compatible tools and connects to existing MCP servers. — [AgentCore pricing](https://aws.amazon.com/bedrock/agentcore/pricing/); [What is AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html)
- Framework-agnostic: works with CrewAI, LangGraph, LlamaIndex, Google ADK, OpenAI Agents SDK and Strands. — [AgentCore FAQs](https://aws.amazon.com/bedrock/agentcore/faqs/); [VentureBeat](https://venturebeat.com/ai/aws-unveils-bedrock-agentcore-a-new-platform-for-building-enterprise-ai-agents-with-open-source-frameworks-and-tools)
- AgentCore CLI deploys via `agentcore deploy` (a CodeZip package). CodeZip supports arm64 only. — [AgentCore TS CLI quickstart](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-get-started-cli-typescript.html); [Direct code deploy (Node)](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-get-started-code-deploy-node.html)
- Strands Agents TypeScript SDK v1.0:
  - The model-driven approach, with custom tools, plugins and multi-agent orchestration, running in Node and the browser. Bedrock is the default model provider. — [Strands blog](https://strandsagents.com/blog/strands-agents-typescript-v1/)
  - Docs cover deploying to AgentCore Runtime. — [Strands deploy to AgentCore](https://strandsagents.com/docs/user-guide/deploy/deploy_to_bedrock_agentcore/typescript/)
- Anthropic's "Building effective agents" page itself lists Strands Agents SDK as an option. — [Anthropic Engineering](https://www.anthropic.com/engineering/building-effective-agents)
- Claude Managed Agents is also available on Amazon Bedrock (beta), which gives an AWS-billed hosted Claude harness. — [Managed Agents overview](https://platform.claude.com/docs/en/managed-agents/overview); [Managed Agents on Bedrock](https://platform.claude.com/docs/en/managed-agents/amazon-bedrock)
- OpenAI Agents SDK and Google ADK appear here only as frameworks that AgentCore supports. I did not research them further, per scope. — [AgentCore FAQs](https://aws.amazon.com/bedrock/agentcore/faqs/)

### Inferences
- An AWS-native lean stack is possible: an Agent SDK or Strands agent, hosted on AgentCore Runtime, with tools exposed through AgentCore Gateway (MCP), Memory for state, Identity for per-user OAuth (e.g. Jira), and CloudWatch observability.
- That stack keeps infrastructure in an account the engineer already knows, with no LangChain dependency.

### Gaps
- I did not read the current AgentCore list prices in USD, and the AgentCore Policy and Evaluations GA status was not checked.
- I could not confirm a Strands Python 1.0 release.
- I did not verify whether the Claude Agent SDK officially documents AgentCore Runtime as a hosting target.

## 4. Decision criteria: concrete triggers to adopt a framework or platform vs. signals to stay lean

### Takeaway
Stay lean (Claude Code + MCP, then the Agent SDK) until a specific operational need shows up. Each trigger points to the smallest tool that covers it.

### Cited Findings
- Anthropic's baseline: start simple and add complexity only when needed. Frameworks add abstraction that can hide prompts and responses and make debugging harder. — [Anthropic Engineering](https://www.anthropic.com/engineering/building-effective-agents)
- Managed Agents is for long-running, asynchronous, stateful, scheduled or sandboxed work. The Messages API is for custom loops and fine-grained control. — [Managed Agents overview](https://platform.claude.com/docs/en/managed-agents/overview)
- LangGraph HITL resumes from a checkpointed thread, which allows approvals hours or days later. Each resume is billed as a new run on LangSmith Deployment. — [LangGraph HITL](https://docs.langchain.com/oss/python/langgraph/human-in-the-loop); [LangSmith pricing](https://www.langchain.com/langsmith-pricing)
- LangSmith evals and observability work without LangChain code. — [What is LangSmith?](https://www.langchain.com/resources/what-is-langsmith)

### Inferences (decision table, my synthesis)

| Trigger | Smallest adequate option |
|---|---|
| A Claude Code workflow needs to run headless, in CI or on a schedule for one team | `claude -p` or the Agent SDK in a container or Lambda; Managed Agents scheduled deployments |
| Multi-user hosted endpoint with per-user sessions and auth | AgentCore Runtime + Identity (AWS), Managed Agents (Anthropic-hosted), or LangSmith Deployment |
| Long-running tasks (minutes to hours) with a sandboxed filesystem | Managed Agents, Managed Deep Agents, or AgentCore Runtime |
| Human approval that may come days later, with exact resume | LangGraph checkpointer + `interrupt()`, or Managed Agents persistent sessions + events. Temporal if strict durability is required |
| Deterministic multi-step workflow with branches and retries the team must audit | A LangGraph graph (or Step Functions on AWS) rather than a free-form agent |
| Need regression evals across many agents or versions, and production tracing | LangSmith (framework-agnostic), or AgentCore Observability/Evaluations. Adopt evals before adopting an orchestration framework |
| Non-engineers need to build and govern many agents | LangSmith Fleet (enterprise, no-code) |

Signals to stay lean:
- The task is single-user or developer-driven.
- Runs finish in one sitting.
- State fits in Jira or Git.
- A hand-written loop or Claude Code skill is still easy to read.
- There is no requirement for multi-tenant auth or resume across days.

### Gaps
- No independent, vendor-neutral benchmark compares these platforms' reliability or cost. Every source here is a vendor or vendor-adjacent.

## 5. Link check of the course's references, and balance recommendations

### Takeaway
I could not open any of the nine cited LangChain URLs: the sandbox blocks langchain.com, docs.langchain.com and academy.langchain.com, and an earlier curl attempt also failed. Search indexing gives this picture:
- docs.langchain.com and the LangSmith product family (Observability, Evaluation, Deployment, Fleet) clearly exist.
- "Building and Deploying Managed Agents" is a **real, free LangChain Academy course** about deploying Deep Agents on LangSmith's managed runtime. In LangChain's terms "Managed Agents" means **Managed Deep Agents on LangSmith**, not Anthropic's Claude Managed Agents. This naming collision is worth flagging to learners.
- I could not confirm that enroll ID 3936727 maps to that course.
- `/langsmith-platform` returned no index hits.

### Cited Findings (per URL)
1. `https://academy.langchain.com/enroll/3936727?et=free`
   - Host blocked; the exact enroll ID is not indexed. — search for the exact URL returned no match ([search result context: Academy courses](https://academy.langchain.com/courses))
   - LangChain Academy says course content is always free; the paid item is a certification exam. — [LangChain Academy](https://academy.langchain.com/)
   - A third-party catalog describes "Building and Deploying Managed Agents" as a free course on taking a deep agent to production on LangSmith's managed runtime: about 4 modules / 24 lessons / 3 labs, requires a LangSmith Cloud account, Managed Deep Agents beta US-only, CLI-first. — [beri.net catalog (secondary)](https://www.beri.net/learning/langchain-academy-building-deploying-managed-agents)
   - Verdict: the description is plausibly accurate. The "?et=free" query parameter suggests a free enrollment. Needs a manual click-check.
2. `https://www.langchain.com/deep-agents`: not fetched or confirmed. The product exists ([Deep Agents docs](https://docs.langchain.com/oss/python/deepagents/overview)). Verdict: likely a valid product page; verify manually.
3. `https://www.langchain.com/langgraph`: not fetched. The LangGraph product exists ([LangGraph 1.0 blog](https://www.langchain.com/blog/langchain-langgraph-1dot0)). Verdict: likely valid; verify.
4. `https://www.langchain.com/langsmith-platform`: **no index hit** for "langsmith-platform". LangChain's overview content sits at [What is LangSmith?](https://www.langchain.com/resources/what-is-langsmith) and pricing at [langchain.com/pricing](https://www.langchain.com/pricing). Verdict: **highest risk of being a broken or redirected URL**; verify manually.
5. `https://www.langchain.com/langsmith/observability`: not confirmed directly. LangSmith observability exists ([What is LangSmith?](https://www.langchain.com/resources/what-is-langsmith)). Free on the Developer tier. Verify.
6. `https://www.langchain.com/langsmith/evaluation`: not confirmed directly; same as above.
7. `https://www.langchain.com/langsmith/deployment`: not confirmed directly. The product (formerly LangGraph Platform) is paid beyond one free dev deployment on Plus ([LangSmith pricing](https://www.langchain.com/langsmith-pricing)). Verify.
8. `https://www.langchain.com/langsmith/fleet`: not confirmed directly. The product launched Mar 2026 ([Introducing LangSmith Fleet](https://www.langchain.com/blog/introducing-langsmith-fleet)). Verify.
9. `https://docs.langchain.com/`: the host is the canonical LangChain docs site (many indexed pages, e.g. [docs.langchain.com/langsmith/hybrid](https://docs.langchain.com/langsmith/hybrid)). Verdict: valid.

### Suggested additions for balance (vendor-neutral / Anthropic / AWS)
- Anthropic, "Building effective agents" — https://www.anthropic.com/engineering/building-effective-agents
- Claude Agent SDK overview — https://code.claude.com/docs/en/agent-sdk/overview (plus the migration guide from the Claude Code SDK, linked from that page)
- Claude Managed Agents overview — https://platform.claude.com/docs/en/managed-agents/overview, and on Bedrock — https://platform.claude.com/docs/en/managed-agents/amazon-bedrock
- Anthropic engineering post on Managed Agents — https://anthropic.com/engineering/managed-agents (title seen in search; not read)
- Headless Claude Code (`claude -p`) — https://code.claude.com/docs/en/headless.md
- Amazon Bedrock AgentCore developer guide — https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html, and pricing — https://aws.amazon.com/bedrock/agentcore/pricing/
- Strands Agents — https://strandsagents.com/ (deploy-to-AgentCore guide: https://strandsagents.com/docs/user-guide/deploy/deploy_to_bedrock_agentcore/typescript/)
- Vendor-neutral durability perspective: Temporal on LangGraph durability — https://temporal.io/blog/temporal-langgraph-plugin-durable-execution
- Model Context Protocol spec (vendor-neutral tool layer, already in the learner's stack) — https://modelcontextprotocol.io (not checked in this session)

### Inferences
- The course's reading list is 100% LangChain. Its "Managed Agents" wording collides with Anthropic's product of the same name. Rename the item to "Building and Deploying Managed Deep Agents (LangChain Academy, LangSmith)", and pair it with Anthropic's Claude Managed Agents and AWS AgentCore so learners compare hosted-harness options instead of defaulting to one vendor.

### Gaps
- None of the nine URLs could be opened (HTTP status and titles unverified) because the sandbox network blocks LangChain hosts. Someone needs to click-check them manually, or allowlist www.langchain.com, docs.langchain.com and academy.langchain.com and re-run.
