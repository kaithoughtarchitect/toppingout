---
title: Managed Agents (MDA) project structure, agent definition and instructions
id: managed-project
type: reference
status: sourced
product: managed
keywords: managed agents, managed deep agents, MDA project layout, agent.py, instructions.md, define_deep_agent, agent factory, per-run configuration, shared local package, project structure, system prompt, Context Hub, managed context, skills folder, tools folder, middleware folder, interrupt_on, agent name, assistant_id, .env, hatchling, swarm, general-purpose subagent, async subagents
read_when: Read when unsure where a file goes in a Managed Agents (MDA) project, what define_deep_agent accepts, or when the name-is-required error appears.
updated: 2026-12-21
sources_hash: d012d6a6795b
---

# Managed Agents (MDA) project structure, agent definition and instructions

A LangSmith Managed Agents project is a normal Python package with one required file, root `agent.py` exporting `agent = define_deep_agent(...)`; every other capability is switched on by the presence of a specific path. Use this page to know where a thing goes and what `define_deep_agent` accepts. Product overview: [[managed]].

## Quick reference

- Only root `agent.py` is required; it must contain the `define_deep_agent(...)` call itself and export `agent` (a definition or a factory).
- `instructions.md` and `skills/` go to Context Hub; `identity.py`, `memory.py`, `browser.py`, `channels/`, `schedules/`, `sandbox/`, `tools/mcp.py` switch features on by presence; everything else is imported code.
- `define_deep_agent` rejects `system_prompt`, `backend`, `store`, `checkpointer`, `state_schema`; `name` is a required inline literal.
- Every agent has a built-in `general-purpose` subagent that inherits model, tools, MCP servers and skills (not instructions or conversation); fan out with several `task` (or `start_async_task`) calls in one turn.
- Async subagents (`"async": True`) need a static declaration so the build can find them; `mda eval` runs them on a local Agent Server since >=0.10.2.
- `mda init` scaffolds `agent.py`, `instructions.md`, `identity.py`, `sandbox/__init__.py`, `pyproject.toml`, `README.md`, `AGENTS.md`, `.env` and `.gitignore`; `mda init --from <AGENT_ID>` builds the project from a Studio or Fleet agent instead ([[managed]]).

## Layout

```text
my-agent/
├── agent.py              # REQUIRED: agent = define_deep_agent(...)
├── instructions.md       # managed context -> system prompt (Context Hub)
├── skills/<name>/SKILL.md  # managed context (Context Hub)
├── tools/                # application code (you import it)
│   └── mcp.py            # RESERVED: managed MCP declaration, exports `mcp`
├── middleware/           # application code (you import it)
├── channels/<name>.py    # managed config, exports `channel`
├── schedules/<name>.py   # managed config, exports `schedule`
├── sandbox/__init__.py   # managed config, exports `sandbox` (+ optional setup.sh OR Dockerfile, not both)
├── identity.py           # managed config, exports `identity` (scaffolded by mda init: LangSmith API key)
├── memory.py             # managed config, exports `memory`
├── browser.py            # managed config, exports `browser` (0.10.0; root file only)
├── AGENTS.md             # scaffolded by mda init for coding agents (0.10.2); left out of build and deploy
├── pyproject.toml        # deps; [tool.mda] python-version
├── .env                  # local + deploy secrets (never archived)
└── evals/                # Harbor workspace (harbor-job.json, <task>/...)
```

Three classes of path:

| Class | Paths | How it reaches the agent |
| - | - | - |
| Managed context | `instructions.md`, `skills/` | Synced to Context Hub on deploy; read-only to the agent |
| Application code | `tools/*` (except `mcp.py`), `middleware/`, any other module | Ordinary imports from `agent.py`; ships in build, not in Context Hub |
| Managed configuration | `identity.py`, `memory.py`, `channels/<name>.py`, `tools/mcp.py`, `schedules/<name>.py`, `sandbox/__init__.py`, `browser.py` | Discovered by path; presence enables the capability |

Rules:
- One agent entry per project. Export name must be exactly `agent`; the `define_deep_agent(...)` call must be written in `agent.py` itself (re-export fails with a misleading "`name` is required" error). Since 0.9.0 `agent` may also be a sync or async factory function returning `define_deep_agent(...)` per run ([[managed]]); `name` must still be an inline string there.
- For `channels/` and `schedules/` only **direct children** are declarations; nested modules are not. File stem = channel/schedule name.
- Each managed module exports a fixed variable: `agent`, `mcp`, `channel`, `schedule`, `sandbox`, `identity`, `memory`, `browser` (`browser.py` is the browser-use page's file, not listed on the project-structure page; see [[managed-capabilities]]).
- `connectors/` is gone: since 0.10.0 `mda` fails the build when a module under it still exports `connector`. Declare MCP servers in `tools/mcp.py`.
- `src/` layout is fine; keep packages where they are and import them from root `agent.py`.
- Evals-generated files live under `.mda/evals/` and are excluded from the deployed build. `mda build` and `mda deploy` compile into `.mda/build`; `mda dev` compiles into `.mda/dev`.
- The build copies only the project directory. Code from a sibling directory must be its own package (`pyproject.toml` with `[project]` and `[build-system]`) added as a local dependency, e.g. `uv add ../shared`; MDA then copies it into the build, `mda dev` reloads on edits, and `mda deploy` ships it (0.9.2).

Details for each managed file: MCP/memory/sandbox/connections in [[managed-capabilities]]; channels/identity/schedules in [[managed-channels]]; evals in [[managed-dev]].

## `define_deep_agent`

```python
from managed_deepagents import define_deep_agent
from langchain.agents.middleware import ModelCallLimitMiddleware
from tools.customer import lookup_customer

agent = define_deep_agent(
    name="support-agent",                  # required
    model="openai:gpt-6.1-sol",            # or a BaseChatModel instance
    tools=[lookup_customer],
    middleware=[ModelCallLimitMiddleware(run_limit=50)],
    interrupt_on={"lookup_customer": True},
)
```

It returns a definition, not a graph. The runtime compiles it with `create_deep_agent` ([[create-deep-agent]]) and supplies backend, store, checkpointer, system prompt, skills, memory.

| Parameter | Notes |
| - | - |
| `name` | Required. Static string literal matching `[a-zA-Z][a-zA-Z0-9_-]*`. Becomes graph ID, `assistant_id` clients pass, default deployment name (override with `mda deploy --name`), and the tool name on the MCP endpoint. Do not rename after deploying (see Gotchas). |
| `model` | `provider:model` string (key in `.env`) or chat model instance. Gateway: `"langsmith:provider/model"`. See [[models]]. |
| `tools` | Authored tools / provider tool dicts. Not auto-discovered. |
| `middleware` | Runs in list order. Must use async hooks. |
| `subagents` | Same shape as OSS [[subagents]], plus an optional `mcp` list (>=0.10.2): omitted = inherit (sync) or inherit the agent's MCP servers (async); a list of `define_mcp` definitions = only those (a sync subagent's list must also be loaded by the agent); `[]` or `None` = no MCP tools. Sync `mode: "fork"` subagents cannot set `mcp` (0.10.2 changelog). Only a factory can set `mcp` on the agent itself. Async subagents (`async: true`, 0.10.0) run in the background on the same deployment and share the lead agent's sandbox. See [Subagents](#subagents). |
| `permissions` | Filesystem rules ([[permissions]]). Cleared when `sandbox/` exists. |
| `interrupt_on` | Same as OSS [[human-in-the-loop]]. Slack renders only `approve`/`reject`. |
| `response_format` | Structured output. |
| `routes` | `{"/prefix/": backend}` mounts Deep Agents backends at path prefixes, like `CompositeBackend` routes (>=0.10.3). Prefix must start and end with `/` and must not overlap `/instructions.md`, `/skills/`, `/memories/`. File tools only; sandbox shell commands don't see it. See [[managed-capabilities]]. |
| `context_schema`, `cache`, `debug` | Accepted unchanged (migrate page; not in the agent-definition table). |

Not accepted: `system_prompt`, `backend`, `store`, `checkpointer`, `state_schema` (Python); a static definition also can't set `skills` or `memory`. OSS `create_deep_agent` in 0.7.40 has all of these plus an optional `name` (`graph.py`); MDA makes `name` required. `backend` still cannot be replaced, but since 0.10.3 `routes` can mount extra backends under prefixes. A definition returned by an agent factory may also set `instructions`, `skills`, `mcp`, `sandbox`, `memory` and `browser` to override the project files for that run; static definitions can't ([[managed]]). Wrap a factory in `@cached_agent(keyed_by=...)` (>=0.10.2) to reuse compiled graphs.

## Subagents

- Built-in `general-purpose` (subagents page): every agent has it even with no `subagents`. Unlike a custom subagent it inherits the agent's skills as well as its model and tools (the swarm page adds MCP servers to that list). It still gets its own prompt and context window, not the conversation or `instructions.md`, so each task `description` must carry all context, constraints and expected output. Declare a custom subagent only for a different model, a narrower tool set or a reusable system prompt.
- Fan out: the agent issues several `task` calls in one turn (each with `subagent_type` and its own `description`); it gets all results before its next turn. Use several `start_async_task` calls instead to keep working while they run. Steer it from `instructions.md`:

```markdown
When investigating multiple independent projects, delegate one task per project
to the general-purpose subagent in the same turn. Include the project, time
range, symptoms to look for, and expected output in each task description.
Wait for all results, then compare the findings and cite sources.
```

- Async subagents: each is built as its own graph in the same deployment (for example `persistent-agent--researcher`). Declare each one directly in `subagents` (or in a factory that returns the definition directly) with a static `name` and `async` value, because the CLI finds them at build time without running your code. Agents under `mda dev` or a deployment also get an async `general-purpose` subagent and the async task tools. Do not set `graph_id`, `url`, `headers` or `runnable` on an async subagent; `update_strategy`, `notify_parent`, `webhook` and `mode` pass through to Deep Agents ([[async-subagents]]). For an agent on another deployment, omit `async` and pass its `graph_id` (its `name` for an MDA agent) and `url`.
- Async inheritance, sandbox and channels: same inheritance as sync subagents (fork mode copies the conversation but keeps its own prompt, tools, middleware). Runs as the same user on a separate thread, shares the agent's sandbox (separate sandboxes per user with private threads) and nests under the agent's trace. Results go back to the parent, which decides what to post in a channel thread; Slack shows a subagent's approval interrupt in the thread, other channels need a resume in Studio or the API.
- `mda eval` now starts a local Agent Server for agents with async subagents (>=0.10.2) ([[managed-dev]]).
- The page now delegates the async lifecycle, the tool table (`start_async_task`, `check_async_task`, `update_async_task`, `cancel_async_task`, `list_async_tasks`) and option details to the OSS async subagents page.

### Swarm pattern (needs >=0.10.4)

A lead agent hands independent workstreams to parallel async subagents, each in its own context window, and keeps talking to the user. The page ("Coordinate work with a swarm") now starts from the built-in subagent, not from three declared investigators.

Start with no `subagents` at all. Every agent served by `mda dev` or a deployment has an async `general-purpose` subagent that inherits the lead's model, tools, MCP servers and skills:

```python
from managed_deepagents import define_deep_agent

agent = define_deep_agent(
    name="swarm-agent",
    model="openai:gpt-6.1-sol",
)
```

```markdown
# Parallel delegation

Whenever a request splits into independent workstreams (such as multiple
questions, repositories, services, or research angles), launch parallel
`general-purpose` tasks in the same turn with `start_async_task` so you can
keep talking while they run. Use `task` instead when you need every result
before replying.

Each `general-purpose` task starts in a clean context window and does not see
this conversation. Include the scope, relevant facts, constraints, and expected
output in every description. When tasks report back, synthesize their findings
into one clear answer.
```

Each task runs in its own thread, shares the lead's sandbox and notifies the lead when it finishes.

Add custom async subagents when you want a reusable prompt, a fresh-eyes reviewer or the full conversation history:

```python
from managed_deepagents import define_deep_agent

agent = define_deep_agent(
    name="swarm-agent",
    model="openai:gpt-6.1-sol",
    subagents=[
        {
            "name": "worker",
            "description": "Executes one bounded, self-contained task in depth.",
            "system_prompt": "Complete the assigned task thoroughly. Verify claims against primary sources and cite evidence.",
            "async": True,
        },
        {
            "name": "judge",
            "description": "Evaluates a draft, root-cause report, or completed cycle with fresh eyes.",
            "system_prompt": "Check whether the work meets its goal. List gaps, unsupported claims, or whether another cycle is needed.",
            "async": True,
        },
        {
            "name": "clone",
            "description": "A copy of the lead that starts with this conversation.",
            "system_prompt": "Continue the requested work using the conversation context.",
            "async": True,
            "mode": "fork",
        },
    ],
)
```

- Roles: the lead plans non-overlapping tasks and combines results; `worker` or `general-purpose` tasks run isolated in parallel; `judge` checks the combined output and says whether another cycle is needed; `clone` (`"mode": "fork"`) is for background work that depends on the conversation so far.
- `instructions.md` tells the lead to launch `worker` or `general-purpose` tasks in the same turn with `start_async_task`, put all context in each description, use `clone` when the work depends on what was said, and pass the combined output to `judge` before finishing.
- Extensions the page lists: scope `mcp` per subagent to restrict credentials, and give high-volume `worker` tasks a faster or cheaper `model`.

## `instructions.md`

- The always-on system prompt, inserted every run. Agent cannot modify it.
- `mda deploy` syncs it to the deployment's Context Hub repo. You can edit it in the LangSmith UI for a live change without redeploy, but the next deploy re-syncs the project copy (conflict prompt, or `--context-strategy overwrite|keep-hub`).
- Keep the repo copy as source of truth for lasting changes.
- Do not restate memory mechanics here: the runtime injects a memory-policy message on every model call when memory is mounted (changelog 0.5.0). Only say *what* is worth remembering.

```markdown
# Research assistant

You are a careful research assistant. Use internet search to find sources,
keep notes, and return concise answers with citations.
```

## When to use which

| Concept | Role | Loaded |
| - | - | - |
| Instructions | Always-on system prompt | Every run |
| Skills ([[skills]]) | Task procedures, progressive disclosure | When the agent selects them |
| Memory ([[memory]]) | Knowledge the agent can update | When a memory layer is declared and allowed |
| Tools / MCP / middleware | Application logic | Imported or declared |

## Gotchas

- `mda build` does not validate the definition call; a forbidden param (e.g. `backend=`) only fails when `mda dev` loads the graph (0.8.3 notes build-time catching of unsupported settings).
- Syntax errors in authored files are reported as `failed to parse <file>:<line>:<column>` since 0.5.0; before that they surfaced as "agent `name` is required".
- `name` must be a literal; computed names are rejected (static extraction).
- You cannot rename a deployed agent: after a rename, existing threads stop loading, and unless you pass the old name to `mda deploy --name` the next deploy also creates a new Agent Server with empty memory (agent-definition page, 2026-11-26 fetch).
- `mda init` scaffolds `model="openai:gpt-6-luna"` since 0.10.5 (changelog); the docs' pattern examples show `openai:gpt-6.1-sol` and the quickstart sets `langsmith:moonshotai/kimi-k3`. Set the model you pay for. `mda init --from <AGENT_ID>` builds the project from a Studio or Fleet agent instead of the template and writes `FLEET_EXPORT.md`; read it before running ([[managed]]).
- The scaffold's `identity.py` requires a LangSmith API key from callers. The `--identity` flag of `mda init` is no longer on the CLI page.
- `channels/channel.py` is a forbidden declaration name.
- `tools/mcp.py` is reserved; do not put a regular tool there.
- `.env` is loaded locally and non-reserved values are forwarded as deployment secrets; anything else next to `agent.py` ships in the upload (200 MB cap).

## Sources

- `../sources/docs/langsmith/python/managed-agents-project-structure.md`
- `../sources/docs/langsmith/python/managed-agents-agent-definition.md`
- `../sources/docs/langsmith/python/managed-agents-instructions.md`
- `../sources/docs/langsmith/python/managed-agents-migrate.md`
- `../sources/docs/langsmith/python/managed-agents-subagents.md` (subagent `mcp`, general-purpose, fan out, async subagents)
- `../sources/docs/langsmith/python/managed-agents-swarm.md`
- `../sources/docs/langsmith/python/managed-agents-cli.md` (scaffold file list, `.mda/dev`, `--from`)
- `../sources/docs/langsmith/python/managed-agents-sandboxes.md` (`sandbox/Dockerfile`)
- `../sources/docs/langsmith/python/managed-agents-browser-use.md` (`browser.py`)
- `../sources/docs/github/managed-deepagents-CHANGELOG.md`
- `../sources/package/deepagents/graph.py` (create_deep_agent parameters for comparison)

## See also

- [[index]]
- [[managed]]
- [[managed-capabilities]]
- [[managed-channels]]
- [[managed-dev]]
