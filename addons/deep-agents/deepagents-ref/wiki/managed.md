---
title: Managed Agents (MDA, formerly Managed Deep Agents)
id: managed
type: product
status: sourced
product: managed
keywords: managed agents, LangSmith Managed Agents, managed deep agents, MDA, mda CLI, managed-deepagents, define_deep_agent, mda deploy, mda dev, mda init, LangSmith deployment, Agent Server, hosted agent, Context Hub, deploy agent to production, migrate from create_deep_agent, self-hosted LangSmith, mda init --from, export from Fleet, persistent agent
read_when: Read when deciding between the OSS SDK and LangSmith Managed Agents, running mda init, build, dev or deploy, or migrating create_deep_agent code to define_deep_agent.
updated: 2026-12-21
sources_hash: afbb6ac4c6ba
---

# Managed Agents (MDA, formerly Managed Deep Agents)

LangSmith Managed Agents is LangSmith-hosted Deep Agents. It was called Managed Deep Agents until the December 2026 docs rename (old doc URLs redirect); this wiki keeps "MDA" as the short name because the CLI is still `mda`. You write a project folder (`agent.py` + `instructions.md` + optional `skills/`, `tools/`, `memory.py`, `sandbox/`, `channels/`, `schedules/` ...) and the `mda` CLI compiles it into a LangGraph app that runs on LangSmith Agent Server. Reach for it when you want the agent in production with Slack/webhooks, OAuth for end users, cron, a managed sandbox and durable memory, without running any of that yourself.

Status: beta on LangSmith Cloud, Bring Your Own Cloud (BYOC; needs CLI and SDK v0.10 or later) and self-hosted LangSmith v0.18 or later (needs CLI and SDK v0.11 or later). `LANGSMITH_ENDPOINT` picks the region: GCP US (default), GCP EU, GCP APAC, AWS US or Azure US (`https://azure.api.smith.langchain.com`); Tool Gateway tools, built-in web search included, run only in the regions Tool Gateway supports. The rename changed the product name and the doc URLs only: the package is still `managed-deepagents` (PyPI and npm), the import is still `managed_deepagents`, the CLI is still `mda`, and `define_deep_agent` and the `MDA_*` environment variables keep their names. Latest version checked: 0.11.1 (2026-12-11), from the docs changelog page; the GitHub changelog file in sources stops at 0.10.7. The CLI page already mentions `mda` 0.11.3, which the changelog page does not list. None of this is in the `deepagents` 0.7.40 source; everything here is docs-only. Since 0.10.0 MDA needs `deepagents>=0.7.30` (PyPI).

Two ways to build (overview page): Studio, the default, where you describe the agent in the UI and Engine drafts its configuration, or code, where you write a project of files and deploy it with the `mda` CLI. Either way you get a regular LangSmith agent with the same traces, dashboards and evaluators. This wiki covers the code path. A Studio or Fleet agent can be exported to a code project with `mda init --from` (see [Export a Studio or Fleet agent](#export-a-studio-or-fleet-agent-mda-init---from)).

## Quick reference

- MDA = LangSmith Managed Agents; beta on LangSmith Cloud, BYOC (v0.10+) and self-hosted LangSmith v0.18+ (v0.11+); region via `LANGSMITH_ENDPOINT`, GCP US default; package `managed-deepagents`, CLI `mda` (latest checked 0.11.1).
- Only required file is root `agent.py` exporting `agent = define_deep_agent(name=..., model=..., tools=[...])`; `name` is required, static, `[a-zA-Z][a-zA-Z0-9_-]*`; never rename a deployed agent (threads stop loading; a deploy without the old `--name` makes a new server with empty memory).
- `define_deep_agent` returns a definition; the runtime supplies backend, store, checkpointer, system prompt, skills and memory.
- `agent` can instead be a sync or async factory `agent(runtime)` that returns a definition per run (0.9.0); only a factory may set `instructions`, `skills`, `mcp`, `sandbox`, `memory`, `browser`. `@cached_agent(keyed_by=...)` (>=0.10.2) reuses compiled graphs.
- `routes={"/prefix/": backend}` (>=0.10.3) mounts your own Deep Agents backends under path prefixes; the default backend still can't be replaced.
- Quickstart: `uvx --from managed-deepagents mda init <name>`, `uv sync`, optionally `uv run mda dev`, then `uv run mda deploy`. The first `mda dev` or `mda deploy` can sign you in through the browser; no API key in `.env` is needed for that.
- Not accepted: `system_prompt`, `backend`, `store`, `checkpointer`, `state_schema`; static definitions also can't set `skills` or `memory` (a factory can). Prompt goes to `instructions.md`, skills to `skills/`, memory to `memory.py`, backend to `sandbox/` or `routes`.
- Middleware must use async hooks; `permissions` is cleared when `sandbox/` exists.
- Deploy from GitHub (2026-11-25 deploy page): **Agent Servers** > **+ Agent Server**, pick the repo, tick **This is a Managed Agent project**, set **Project directory**; optional rebuild on push. Studio also deploys prebuilt templates under **Ready-made agents** (not on BYOC).
- `mda deploy` flags: `--name`, `--agent-server-type serverless|dedicated` (2026-11-18 docs; `--deployment-type` is a hidden alias, and an older CLI may need it; Serverless is the default since 0.10.0), `--context-strategy overwrite|keep-hub`, `--push-to <image-repository>` (BYOC and self-hosted; creates a Dedicated Agent Server), `--no-wait` (not allowed with Slack).
- Put provider keys in `.env` or workspace secrets; `.env` is not archived but non-reserved values are forwarded as deployment secrets.
- Gotcha: `mda build` does not validate the definition call; a forbidden param like `backend=` only fails under `mda dev`.
- `mda dev` compiles into `.mda/dev` (its own directory; `mda build` and `mda deploy` use `.mda/build`).
- New patterns: heartbeats, playbooks, and goals kept in user memory; see [Patterns](#patterns).
- Stay on OSS for a custom backend on every path (not just under a prefix), own store or checkpointer, custom HTTP routes, `state_schema`, or stdio MCP.

## Mental model

- MDA runs the **same OSS harness** ([[harness]]): the managed runtime ultimately calls `create_deep_agent` ([[create-deep-agent]]). Tools, middleware, subagents, filesystem tools, skills behave the same.
- The difference is **who compiles**:
  - `create_deep_agent(...)` returns a compiled graph; you own backend, store, checkpointer, server.
  - `define_deep_agent(...)` returns a *definition* (config, not runnable). `mda dev` / `mda deploy` hand it to the runtime, which injects backend, store, checkpointer, system prompt, skills, memory, then compiles.
- Every `define_*` works this way: declare, let the runtime own lifecycle (`define_deep_agent`, `define_memory`, `define_sandbox`, `define_browser`, `define_mcp`, `define_schedule`, `define_identity`, `channels.slack()` / `channels.http()`).
- Deploy result is a normal Agent Server deployment: threads, runs, streaming, Agent Server API, and an MCP endpoint at `/mcp`.

```python
# agent.py  (only required file; must export a variable named `agent`)
from managed_deepagents import define_deep_agent
from tools.search import internet_search

agent = define_deep_agent(
    name="research-assistant",          # required, static, [a-zA-Z][a-zA-Z0-9_-]*
    model="openai:gpt-6.1-sol",
    tools=[internet_search],
)
```

Project layout and every file's role: [[managed-project]]. Tools/MCP/memory/sandbox/connections: [[managed-capabilities]]. Slack/HTTP/identity/schedules/MCP endpoint: [[managed-channels]]. `mda dev` and evals: [[managed-dev]]. Patterns (watch mode, goals, heartbeats, dreaming, playbooks, swarm): see [Patterns](#patterns) below.

## Quickstart (Python)

The quickstart page is now "Get started locally". It builds a "persistent agent" that sends a daily brief from your calendar and email, not the old research assistant.

```bash
uvx --from managed-deepagents mda init persistent-agent   # creates a NEW dir; fails if it exists
cd persistent-agent
uv sync
uv run mda dev        # optional: local Agent Server + LangSmith Studio
uv run mda channels init slack   # optional: adds a Slack channel declaration
uv run mda deploy     # prints a Dashboard link and a Chat in Studio link
```

What the new quickstart does:

- Sign-in: the first `mda dev` or `mda deploy` opens the browser to sign in to LangSmith. Local runs and the deployment then run as you. It no longer tells you to put `LANGSMITH_API_KEY` in `.env` (a key still works, and CI needs one; see Auth below).
- Model: `model="langsmith:moonshotai/kimi-k3"` through LLM Gateway. With Gateway Credits (paid plans other than Enterprise) this needs no provider key and no `.env`. To call a provider directly, use `provider:model` (for example `anthropic:claude-sonnet-4-6`) and put its key in `.env`.
- Tools: `tools/schedules.py` holds three tools you write on `runtime.schedules` (`schedule`, `list_schedules`, `cancel_schedule`, all with `owner={"type": "user"}`; see [[managed-channels]]). `tools/mcp.py` declares the Tool Gateway `me` kit with `"auth": "langsmith"` and `throw_on_load_error=False` (see [[managed-capabilities]]). Tool Gateway tools load on their own; only the schedule tools go in `tools=`. Outside GCP US, use your region's LangSmith API URL in the kit `url`.
- Until a person connects an app (calendar, email), the Tool Gateway tool returns a sign-in link.
- The quickstart says schedules need a deployment, so the brief is created after deploy. Without Slack each scheduled brief runs in a new thread on the deployment.
- On BYOC or self-hosted LangSmith, add `--push-to <image-repository>` to the deploy command.
- A coding agent can do the setup with the `langchain-managed-agents` skill: `npx skills add langchain-ai/langchain-skills --skill langchain-managed-agents --yes` (the skill was called `managed-agents` in the older docs).

The old quickstart's table of provider web search dicts (OpenAI, Google, Anthropic, Microsoft Foundry) is gone from the docs. The pattern pages still pass `tools=[{"type": "web_search"}]` with `openai:gpt-6.1-sol`. Built-in Parallel search is in [[managed-capabilities]].

## CLI reference (`mda`)

| Command | Purpose |
| - | - |
| `mda init <name>` | Scaffold project. Flags: `--instructions TEXT`, `--instructions-file PATH\|-`, `--memory agent\|none`, `--model provider:model` (or a `langsmith:provider/model` Gateway ID), `--no-sandbox`, `--channel slack` (repeatable; `--channels` is an alias), `--from AGENT_ID` with `--workspace-id ID` and `--env-file PATH` (export a Fleet or Studio agent). The `--identity` and `--gateway` flags are no longer on the CLI page |
| `mda build [path]` | Compile to `<path>/.mda/build` (`--out`); does NOT validate the definition call |
| `mda dev [path]` | Compile into `.mda/dev` + run local LangGraph dev server (`--port`, `--hostname`, `--no-browser`, `--no-reload`, `--no-schedules`; creates `schedules/` on the local server since 0.9.3) |
| `mda chat [path]` | Terminal chat through a local dev server (`--url`, `--assistant`, `-t/--thread`, `--env-file`); see [[managed-dev]] |
| `mda pull [path]` | Copy `instructions.md` + `skills/` from Context Hub into the project (>=0.10.2; `--dry-run`, `-y`); see [[managed-dev]] |
| `mda channels setup [channel]` | Set up channels of a deployed agent without deploying (>=0.10.1, experimental; `--json` for a CI check); see [[managed-channels]] |
| `mda deploy [path]` | Compile, sync Context Hub, upload, deploy |
| `mda logs [path]` | Tail Agent Server logs (`--lines 1000`, `--level`, `--follow/--no-follow`) |
| `mda delete` / `mda destroy` | Delete deployment + tracing project + Context Hub repo + sandboxes/snapshots/registry + crons (`--yes`) |
| `mda connections catalog\|create\|list\|get\|delete` | Workspace credentials, see [[managed-capabilities]] |
| `mda channels init slack` | Add `channels/slack.py` |
| `mda evals init [-i]` | Harbor eval workspace, see [[managed-dev]] |

Scaffold language follows the install channel: PyPI package always writes Python and refuses a TypeScript project. The scaffold creates `agent.py`, `instructions.md`, `identity.py` (callers must present a LangSmith API key), `sandbox/__init__.py` (unless `--no-sandbox`), `pyproject.toml`, `README.md`, `AGENTS.md` for coding agents (left out of build and deploy), `.env` and `.gitignore` (CLI page). Since 0.10.0 `--env-file` picks the env file per environment.

### `mda deploy`

Flags: `--name` (default: agent `name`), `--agent-server-type serverless|dedicated` (only on create; the 2026-11-18 docs renamed it from `--deployment-type`, which stays a hidden alias; since 0.10.0 the default is a Serverless Agent Server that can scale to zero, and `dedicated` gives the old always-on behaviour; existing deployments don't change; the 0.10.0 changelog says `dev` and `prod` still work). Where Serverless runs: the 0.10.0 changelog said a supported GCP SaaS environment only; the 2026-11-18 deploy page says every LangSmith Cloud region, while self-hosted, hybrid and BYOC reject it (BYOC and self-hosted deploy with `--push-to <image-repository>`, which builds the agent image, pushes it to a registry you manage and creates a Dedicated Agent Server). Trust the newer docs, and pass `dedicated` if a create is rejected. `--workspace-id` (overrides `LANGSMITH_WORKSPACE_ID`), `--context-strategy overwrite|keep-hub` (required in non-interactive shells when Hub copy changed), `--no-wait`. The 0.8.6 changelog also adds `--yes` (confirm first-deploy overwrites unattended) and `--agent-environment`; the deploy flag table doesn't list them (the CLI page documents `--agent-environment` only for `mda pull` and `mda channels setup`).

Region: set `LANGSMITH_ENDPOINT` in `.env` or the shell before the first deploy (for example `https://eu.api.smith.langchain.com`). Credentials must belong to that region, and it also picks the region browser sign-in uses. In CI there is no browser sign-in, so set `LANGSMITH_API_KEY` for the target region.

Steps: validate + load entry -> resolve LangSmith key/workspace -> collect non-reserved `.env` values as deployment secrets -> verify model provider key exists (`.env`, shell, or workspace secrets) -> sync `instructions.md` + `skills/` to Context Hub -> compile to `.mda/build`, extract `schedules/` + `channels/` -> create/find deployment by name -> archive + upload + remote build -> poll until `DEPLOYED` -> reconcile crons -> provision Slack.

Routing of inputs:

```text
instructions.md + skills/**  -> Context Hub deploy-owned context
.env                         -> deploy auth + non-reserved hosted secrets, not archived
project source files         -> .mda/build source archive -> hosted deployment
schedules/**                 -> LangSmith cron jobs after the deployment is live
```

Auth: `mda deploy` authenticates with `LANGSMITH_API_KEY`, looked up in the shell environment, then the project `.env`, then a cached browser sign-in (CLI page). With none set, an interactive terminal prompts you to paste a key (saved to `.env`) or press Enter to sign in through the browser. In `mda` 0.11.3 or later (CLI page note) the cached sign-in is your `langsmith auth login` sign-in when you have one, otherwise the CLI's own, and signing in through the browser no longer creates a personal access token. The export page still warns that browser sign-in creates a CLI key that expires after about two hours; which applies depends on your CLI version. `mda dev` needs LangSmith credentials only when the project uses a sandbox, user memory or connections. Shell variables win over `.env` for every setting the CLI reads, including `LANGSMITH_ENDPOINT` and `LANGSMITH_WORKSPACE_ID` (and `LANGSMITH_PROJECT` in `mda dev`, plus `--secret-from-env`, per the 0.10.0 changelog); when the two differ the CLI uses the shell value and prints a warning. The docs and the 0.10.0 changelog (breaking) now agree. Unset a global shell value if the project `.env` should win. Reserved platform vars (`LANGSMITH_API_KEY`, `LANGGRAPH_HOST_API_KEY`, `LANGCHAIN_API_KEY`, `LANGSMITH_WORKSPACE_ID`) are never uploaded as deployment secrets; non-reserved `.env` entries are, and a model provider key found only in the shell is forwarded for that deploy (deploy page).

### Self-hosted LangSmith (v0.18 or later, CLI and SDK v0.11 or later)

Needs Agent Server hosting enabled on the instance. Set in `.env` or the shell:

- `LANGSMITH_ENDPOINT`: the instance URL, such as `https://langsmith.example.com`. The `/api/v1` URL the LangSmith SDKs use also works. Do not end it with `/api` or `/api-host`.
- `LANGSMITH_API_KEY`: a key for a workspace on that instance.
- `LANGSMITH_WORKSPACE_ID`: the target workspace (or pass `--workspace-id`).

Then run `mda deploy --push-to <image-repository>` with a registry the instance can pull from. The CLI creates a Dedicated Agent Server; self-hosted does not support Serverless.

### Ready-made agents from Studio

LangSmith Studio lists prebuilt Managed Agents templates under **Ready-made agents**. The **Start from a template** flow deploys one without the CLI: connect GitHub, add a model key (Anthropic or OpenAI, stored as the workspace secret `ANTHROPIC_API_KEY` or `OPENAI_API_KEY`), add a payment card, deploy. Not available on BYOC. The template repositories the docs name are the design agent and the Persistent Agent (`github.com/langchain-samples/Persistent-Agent`); the paid media agent template page was removed from the docs.

### Export a Studio or Fleet agent (`mda init --from`)

```bash
uvx --from managed-deepagents mda init my-agent --from '<AGENT_ID>' --workspace-id '<WORKSPACE_ID>'
```

- Version: the export page says CLI v0.10.7 or later; the CLI page says v0.10.5 or later, and v0.10.7 or later for self-hosted. Use 0.10.7 or later.
- In Studio the same command is under **Continue in code** > **For you** (needs Edit permission on the agent). `--from` cannot be combined with the scaffold customization flags. Outside GCP US, set `LANGSMITH_ENDPOINT` first.
- The original agent is not changed and stays active. Export is a snapshot, not a live sync.
- Read the generated `FLEET_EXPORT.md` before running the project. It lists omissions, warnings, required connections and post-deploy steps.
- Exported: instructions and agent definition, skills and subagents (linked workspace skills become static copies), tool and connection declarations, a sandbox declaration where supported, a memory declaration plus saved files under `fleet_export_files/memories/`, and a new custom Slack app.
- Not exported: middleware and guardrails, schedules (the report lists them), Fleet built-in tools and built-in runtime skills, and shared Fleet Slack, Gmail, Outlook and Teams channels.
- The new deployment starts with empty memory; `mda deploy` does not upload memory contents. `fleet_export_files/` is excluded from Git because it can hold private data.
- The source workspace and endpoint are not saved in the new `.env`; add `LANGSMITH_ENDPOINT` and `LANGSMITH_WORKSPACE_ID` yourself. Slack deployment needs a user-owned API key.
- Use an unused agent name for the first deploy: deploying an existing name updates that Agent Server. A paused source Slack channel exports as active, so review schedules and channels to avoid duplicate actions.

### Deploy from GitHub (LangSmith Cloud)

The deploy page now also documents a UI path that builds from a GitHub repository, with optional automatic rebuilds on branch pushes. Authorize the LangSmith GitHub app for the repository first.

1. Push the project to GitHub. Do not commit `.env` or `.mda/build/`.
2. In LangSmith open **Agent Servers**, select **+ Agent Server**, pick the repository, name the deployment and set a branch or tag.
3. Select **This is a Managed Agent project** and set **Project directory** to the folder holding `agent.py` (`.` for the repo root).
4. Choose **Serverless** or **Dedicated**, and optionally turn on automatic updates on push.
5. Add model provider keys and other secrets under **Environment Variables**, then **Submit**.

LangSmith compiles the project during the build, syncs `instructions.md` and `skills/` to Context Hub, and sets up declared schedules and channels. The page's prerequisites list is now headed "For CLI deployments".

Python version (needs `managed-deepagents>=0.8.0`): image is 3.11-3.14, newest allowed by `requires-python` unless pinned:

```toml
[tool.mda]
python-version = "3.14"   # quoted major.minor only
```

Per-build override: `MDA_PYTHON_VERSION=3.12 uv run mda deploy`. Affects deployment image only (not `mda dev`, Harbor, or sandboxes).

## Per-run configuration (agent factory, 0.9.0)

Export a function named `agent` instead of a definition. It gets a `ManagedServerRuntime` (the LangGraph `ServerRuntime` plus `thread` and `backend`; `backend` is always `None` in a factory because the factory selects the sandbox, and `runtime.channel` is deprecated: read `runtime.thread.origin.channel`. The runtime page still says it "will be removed in 0.11", and the 0.11.0 and 0.11.1 changelog entries do not mention the removal, so do not rely on it on 0.11 or later) and returns `define_deep_agent(...)`. Read run context from `runtime.execution_runtime.context`; `execution_runtime` is `None` when Agent Server loads the graph for inspection, and context is `None` on channel runs.

```python
from typing import TypedDict
from managed_deepagents import ManagedServerRuntime, define_deep_agent

class AppContext(TypedDict, total=False):
    repository: str

def agent(runtime: ManagedServerRuntime[AppContext]):
    execution = runtime.execution_runtime
    context = execution.context if execution is not None else None
    py = context is not None and context.get("repository") == "payments-service"
    return define_deep_agent(
        name="open-swe",                       # inline string: mda build reads it without calling the factory
        model="openai:gpt-6.1-sol",
        instructions="Follow the payments conventions." if py else "Follow the storefront conventions.",
        skills=["./skills/python-service" if py else "./skills/typescript-web"],
        context_schema=AppContext,
    )
```

- Factory-only fields: `instructions` (omit = `instructions.md`, `""` = none), `skills` (paths ending `skills/<name>`; `[]` = none), `mcp` (`[]` = none), `sandbox` (`None` = off), `memory` (selected layers; `None` = no durable memory), `browser` (`None` = no browser tools). Static definitions can't set them.
- The factory runs at the start of every run and again on resume or retry: no side effects, same definition for the same context, keep any interrupting middleware in every configuration, install the integration package for every model it can return.
- Callers pick the configuration with `client.runs.create(..., context={...})`. Context is not verified identity; authorize in tools against `runtime.server_info.principal`.
- A factory may also set `browser=define_browser(...)` or `browser=None` (the root `browser.py` must still exist; [[managed-capabilities]]).

### Cache compiled graphs (`cached_agent`, >=0.10.2)

Without it a factory compiles a new graph on every run, and each run waits for the compile. `keyed_by` returns the JSON-serializable parameters the graph depends on; MDA compiles one graph per distinct value, and the factory receives only those parameters, so read per-run data such as credentials in tools or middleware.

```python
from managed_deepagents import ManagedServerRuntime, cached_agent, define_deep_agent

PROMPTS = {"support": "Answer support questions.", "sales": "Answer sales questions."}

def agent_params(runtime: ManagedServerRuntime) -> dict:
    execution = runtime.execution_runtime
    context = (execution.context if execution is not None else None) or {}
    return {"mode": context.get("mode", "support")}

@cached_agent(keyed_by=agent_params)
def agent(params: dict):
    return define_deep_agent(name="assistant", model="openai:gpt-6.1-sol", instructions=PROMPTS[params["mode"]])
```

## Patterns

The patterns page lists six worked examples. The daily digest page (the former tutorial) was removed and has no replacement page; the quickstart's daily brief is the closest. The heartbeat, goals, dreaming and playbooks examples need `managed-deepagents` 0.11 or later and the matching `mda` CLI (keyed schedules and `SlackChannelAddress`).

| Pattern | What it combines | Wiki page |
| - | - | - |
| Watch mode | Slack `trigger_mode="thread"` (or `"all"`), `[quiet]` replies, thread-scoped one-time check-ins the agent can list and cancel | [[managed-channels]] |
| Heartbeats | Middleware creates one keyed, user-owned recurring schedule per person on their first Slack DM; ticks stay `[quiet]` unless there is news | [[managed-channels]] |
| Goals | Goal files in user memory (`/memories/user/goals/`), a `goals` skill, and the shared heartbeat. The old `check_progress` / `stop_checking` tools are gone | [[managed-channels]] |
| Dreaming | Notes appended to `/memories/user/buffer.md` in DMs, merged into user memory by a nightly keyed schedule. It no longer reads traces | [[managed-capabilities]] |
| Playbooks | Shared skills whose description starts with `Playbook:`, per-user settings in user memory, per-user keyed schedules | [[managed-channels]] |
| Swarm | Built-in async `general-purpose` tasks, plus custom async workers, a judge and a `mode: "fork"` clone | [[managed-project]] |

Full example: the Persistent Agent sample (`github.com/langchain-samples/Persistent-Agent`) combines Slack thread watching, memory-backed goals on an hourly heartbeat, overnight dreaming, adoptable playbooks, background subagents, a per-person browser and a Tool Gateway kit. The docs page for it only lists these features and points to the repository README for deploy steps.

## Model options

- `provider:model` string (key in `.env`), or a LangChain chat model instance.
- LLM Gateway: `model="langsmith:moonshotai/kimi-k3"` (slash between provider/model; colon for direct providers). LangChain-hosted models bill Gateway Credits; `langsmith:anthropic/...` uses your workspace provider secret. Scaffold it with `mda init my-agent --model langsmith:moonshotai/kimi-k3` (the docs dropped the `--gateway` flag).

## Choose MDA vs the OSS SDK

| Need | OSS `deepagents` | MDA |
| - | - | - |
| Hosting | Your process/container or LangSmith Agent Server | `mda deploy`, Agent Server |
| Filesystem/shell | Any [[backends]] incl. provider [[sandboxes]] | One managed LangSmith sandbox, or thread-scoped state; extra backends under path prefixes via `routes` (>=0.10.3) |
| Cross-thread memory | You wire a store ([[memory]], [[persistence]]) | `memory.py` (Context Hub) |
| End-user third-party creds | You store them | Connections + managed OAuth |
| Chat surfaces / cron | You build them | `channels/`, `schedules/` |
| Custom HTTP routes / app code | Yes | No; use LangSmith Agent Server directly |

Stay on OSS when you need: a custom backend for every path (a backend under a prefix can move with `routes`), your own store/checkpointer, custom HTTP routes/app code, a Python `state_schema` (`define_deep_agent` rejects it; TS `defineDeepAgent` accepts `stateSchema`), or stdio MCP. Hosting is no longer a reason on its own: MDA deploys to LangSmith Cloud (GCP US, EU and APAC, AWS US, Azure US), to BYOC with v0.10+ and to self-hosted LangSmith v0.18+ with v0.11+. Building on OSS first and moving later is the documented path ([[production]], [[products]]).

## Migrating from `create_deep_agent`

Convert in place (not `mda init`). `uv add managed-deepagents`, pin to `mda --version`.

| `create_deep_agent` param | MDA |
| - | - |
| `model`, `tools`, `middleware`, `subagents`, `interrupt_on`, `response_format`, `context_schema`, `cache`, `debug` | Unchanged on `define_deep_agent` |
| `name` | Required, static string (graph ID, `assistant_id`, default deployment name) |
| `system_prompt` | Move to `instructions.md` |
| `skills` | Move to `skills/<name>/SKILL.md` ([[skills]]) |
| `memory` | `memory.py` (new tree is EMPTY; old AGENTS.md content does not transfer) |
| `backend` | `sandbox/__init__.py` with `define_sandbox(...)`, or nothing; `CompositeBackend` routes move to `routes=` on `define_deep_agent` (>=0.10.3) |
| `permissions` | Accepted, but cleared when `sandbox/` exists ([[permissions]]) |
| `store`, `checkpointer` | Delete; runtime owns them |
| `state_schema` | No equivalent |

Other migration rules:
- The `define_deep_agent(...)` call must be physically in root `agent.py`; re-exporting from another module fails with an error that misleadingly names `name`.
- Hatchling projects need `[tool.hatch.metadata] allow-direct-references = true` (`mda build` rewrites the requirement into a path ref; otherwise `mda dev` fails installing with `Dependency #N ... cannot be a direct reference`).
- `.gitignore`: `.env`, `.env.*`, `.mda/`. `mda build` copies the whole project root into `.mda/build` and deploy uploads it; build limit 200 MB.
- A leftover managed param (e.g. `backend=`) passes `mda build` (exit 0) and only fails at graph load under `mda dev` (0.8.3 changelog: "Catch unsupported agent settings during build" may tighten this).

## Recent changelog highlights

- 0.11.1 (2026-12-11; changelog page): `mda deploy` prints a link to Studio chat; files in a forwarded Slack message are staged; `post(new_thread=True, run=...)` runs start in process on hosted workers; the agent is told when to use the browser and what a sign-in page means.
- 0.11.0 (2026-12-08; changelog page): self-hosted support fixes (LangSmith calls routed through self-hosted frontends, sandboxes created in another LangSmith); keyed, idempotent schedule create and server-side thread filtering in `runtime.schedules.list`; a typed `address` on the runtime channel (`SlackChannelAddress`); `RunEndingError` ends a run from a tool; MCP server instructions are added to the system prompt; user memory is granted on private direct API runs; a trusted backend's threads can be scoped to a tenant; an answer that ends with a `[quiet]` line counts as quiet; a run's reply is posted once when Agent Server runs it again; Slack `app` and `ignoreBots` options (TypeScript spelling). Experimental: Slack on the "Channel Service", several runs from one channel handler, replying from a handler without a run, and "require an id on a persistent thread" for channels. Only the items this wiki cites elsewhere are in the Python docs pages; the rest are changelog-only.
- 0.10.6 to 0.10.7 (2026-11-25 to 2026-11-26; the changelog page says 0.10.6 was tagged but never published, so its changes first ship in 0.10.7): the sandbox recipe can be built from `sandbox/Dockerfile` (private `FROM` images pulled); a run's sandbox options are resolved per run; each thread is bound to its sandbox and never gets a new one; blob storage is always on (the flag is gone); the separate organization entitlement gate is removed; Slack forwards unmentioned bot messages to MDA channels; user and assistant memory repos are linked to their agent; Tool Gateway servers load concurrently and are cached per caller; a sandbox opens unbound when the Agent Server host name does not exist (0.10.7).
- 0.10.5 (2026-11-18): `mda init --from` exports an existing Fleet agent into a project (its MCP tools, connections and approval rules, sandbox and access profiles, Slack channel, subagents, skills and memory); new scaffolds default to `openai:gpt-6-luna` (was `openai:gpt-6.1-sol` in the docs' examples); agent access tokens, minted from the pod token, are added to Tool Gateway and Managed Tools calls, and Tool Gateway servers declare auth `"langsmith"`; a tool error is returned to the model instead of ending the run; `mda deploy` prints the agent identity at the end; `mda dev` no longer restarts the server on every save when LangSmith settings are exported; `mda prepare` lets build runners compile without credentials; MCP tool calls stay on the cached catalog with FastMCP 4.2; launched async workers are tagged as subagents in traces; sync subagents get their own credential gate. The changelog is now written by release-please (commit-style entries).
- 0.10.3 to 0.10.4 (2026-11-09 to 2026-11-14): `define_deep_agent(routes=...)` mounts authored backends; Slack `status=False` hides the status and Stop button; authenticated users create crons that run as themselves; browser `allow_list`; a GitHub channel can handle its own App's events; runtime-resolved assistant memory scope (not in the docs yet); `mda init` scaffolds `AGENTS.md` (first in 0.10.2, listed again here); Agent Server naming and flags (`--agent-server-type`, `--agent-server-id`) with hidden `--deployment-*` aliases; recovery from credential outages during tool execution.
- 0.10.1 to 0.10.2 (2026-11-02 to 2026-11-06): steering (channel messages join a running agent at its next model call); `cached_agent`; `mda pull`; `mda channels setup` (experimental); persistent schedules without a thread `id`; subagent `mcp` selection; `jit_auth` for managed-tool connections; a personal access token counts as a person.
- 0.10.0 (2026-10-29): async subagents (`async: true`); browser use (`browser.py`); `runtime.thread` (`id`, `origin`, `participants`) with `runtime.channel` deprecated (the docs say removal in 0.11); runs can be stopped (Slack Stop button, `run.cancelled`); Slack trigger mode; experimental GitHub and Linear channels and channel handler hooks; Serverless is the default deploy type. **Breaking:** shell env wins over project `.env` for LangSmith settings; a factory's per-run `sandbox` keeps the thread's sandbox when options change; `connectors.mcp(...)` and the `connectors/` layout removed; sandbox `scope` option removed; `mda evals init [TASK_NAME]` positional rejected; self-hosted Slack env vars renamed to `MDA_SLACK_BOT_TOKEN` / `MDA_SLACK_SIGNING_SECRET`.
- 0.9.5 (2026-10-24): self-hosted Slack with your own app; Store API requests with an empty or wildcard namespace from ordinary users return 403; writes to read-only Context Hub mounts return tool errors; `instructions.md` mount treated as a file by file tools.
- 0.9.x (2026-10-07 to 2026-10-20): per-run agent factory; runtime `schedules` SDK (create, list, update, delete schedules from tools or middleware; `cron` or `at`); **breaking** channel code reads `runtime.channel.event` / `runtime.channel.raw_event` instead of `runtime.context.channel["event"]`; memory `allow` callbacks deprecated in favour of selecting memory in the factory; Slack `upload_files(paths)` batches and an `eyes` reaction on pickup (`reactions=False` turns it off); per-call HITL (`HumanInTheLoopMiddleware(interrupt_mode="per_call")`, `mda dev` then needs `langgraph-api` 0.16+); `sandbox/setup.sh` for dynamic agents; Agent Auth user-scoped secrets; writes to unmounted memory layers now fail instead of being dropped (0.9.4).

- 0.8.0 (2026-09-24): agent + user memory layers (`define_memory(agent=MemoryLayer(), user=MemoryLayer())`), `runtime.backend` sandbox file API, `[tool.mda].python-version`, HTTP channels, agent-owned prompt responses (`INTERRUPT_CORRELATION_KEY`), Slack file transfer, OAuth client credentials, connections in sandbox proxy headers, LangSmith Managed Tools (e.g. Parallel search via `define_mcp`), telemetry (`MDA_TELEMETRY_DISABLED=1` / `DO_NOT_TRACK=1`). Channel API: `runtime.channel`, `post({"type": "content"|"native", ...})`.
- 0.7.x: `connectors.mcp` -> `define_mcp`, `mcp_servers` -> `servers`; `runtime.identity` removed -> `runtime.server_info.principal`; OAuth catalog, `--authorize`, `--mcp`; channel threads owned by source conversation (in-flight Slack conversations stopped responding after upgrade); MDA default recursion limit removed (0.7.3).
- 0.5.3: `mda deploy` stopped reading deployment secrets from the shell (later docs say shell provider key is forwarded; see Gotchas).
- 0.5.0: durable memory made opt-in; identity reduced to `auth=` only; guest ingress removed.

## Gotchas

- Beta on LangSmith Cloud, BYOC (v0.10+) and self-hosted LangSmith v0.18+ (v0.11+). Tool Gateway tools run only in the regions Tool Gateway supports, and built-in search does not work on BYOC data planes. The runtime page documents direct Agent Server calls (`client.runs.create(thread_id, "<name>", input=..., context=...)`); treat the Agent Server API as the contract.
- `define_deep_agent` has no `backend`/`store`/`checkpointer`/`system_prompt`/`state_schema`; a static definition also can't set `skills`/`memory` (a factory can). Middleware must use **async** hooks: MDA always calls `ainvoke`/`astream`.
- Declaring `sandbox/` clears `permissions`. OSS code agrees with the reason: in 0.7.40 `FilesystemMiddleware._set_permissions` raises `NotImplementedError` for permissions plus an execution-capable backend unless every rule is scoped to CompositeBackend routes (`middleware/filesystem.py`).
- Doc contradiction on memory: migrate page shows `define_memory(scope="agent")`; memory page and 0.8.0 changelog use `MemoryLayer` and say string scopes are rejected. For >=0.8.0 use `define_memory(agent=MemoryLayer())`.
- `mda chat --url` must point at a local dev server or a tunnel to one: it sends no credentials.
- Doc contradiction on secrets: deploy/CLI pages say a provider key only in the shell is forwarded; 0.5.3 changelog says shell values are no longer read for deployment secrets. Put keys in `.env` or workspace secrets to be safe.
- Per-run memory: the 0.9.0 changelog deprecates `allow` callbacks and says to select memory in the factory with `define_memory(...)`; the 2026-11-18 memory page agrees ("Select layers for each run", "Migrate from an allow policy"). A policy in `memory.py` still runs.
- `--no-wait` skips cron reconciliation and is not allowed with a Slack channel.
- mcp-endpoint page says deploy prints the dashboard URL, not the API URL (copy the API URL from the deployment details view); the 0.5.0 changelog says it also prints the Agent Server URL. The quickstart (0.11.1) says deploy prints a Dashboard link and a Chat in Studio link.

## Sources

- `../sources/docs/langsmith/python/managed-agents-overview.md`
- `../sources/docs/langsmith/python/managed-agents-quickstart.md`
- `../sources/docs/langsmith/python/managed-agents-migrate.md`
- `../sources/docs/langsmith/python/managed-agents-deploy.md` (deploy from GitHub)
- `../sources/docs/langsmith/python/managed-agents-patterns.md`
- `../sources/docs/langsmith/python/managed-agents-persistent-agent.md`
- `../sources/docs/langsmith/python/managed-agents-export-from-fleet.md` (`mda init --from`)
- `../sources/docs/langsmith/python/managed-agents-changelog.md` (0.11.0, 0.11.1)
- `../sources/docs/langsmith/python/managed-agents-cli.md`
- `../sources/docs/langsmith/python/managed-agents-runtime.md`
- `../sources/docs/github/managed-deepagents-CHANGELOG.md`
- `../sources/docs/langsmith/python/managed-agents-agent-definition.md`
- `../sources/docs/langsmith/python/managed-agents-memory.md` (per-run memory selection)
- `../sources/package/deepagents/graph.py` (create_deep_agent signature, for param mapping)
- `../sources/package/deepagents/middleware/filesystem.py` (permissions + execute backend check)

## See also

- [[index]]
- [[managed-project]]
- [[managed-capabilities]]
- [[managed-channels]]
- [[managed-dev]]
- [[create-deep-agent]]
- [[products]]
- [[versions]]
