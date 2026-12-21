---
title: Managed Agents (MDA) local development and evals
id: managed-dev
type: how-to
status: sourced
product: managed
keywords: managed agents, managed deep agents, mda dev, local development, LangSmith Studio, hot reload, mda evals, Harbor, evals, eval-engineering, langchain-eval-engineering, tutorial, daily digest, daily brief, .mda/dev, .mda/build, langgraph dev, test schedule locally, memory not persisting, MDA_DEV, harbor-job.json
read_when: Read when running or debugging a Managed Agent (MDA) locally, writing Harbor evals, or looking for the removed daily digest tutorial.
updated: 2026-12-21
sources_hash: 3daa2e279d7e
---

# Managed Agents (MDA) local development and evals

The inner loop for a LangSmith Managed Agent: `mda dev` runs it locally in LangSmith Studio and `mda evals init` sets up Harbor evals driven by a coding agent. The daily digest tutorial was removed from the docs; the last section says what replaced it. Overview: [[managed]].

## `mda dev`

```bash
uv sync
uv run mda dev            # --port, --hostname, --no-browser, --no-reload, --no-schedules
```

What it does:
1. Validates and compiles into `.mda/dev`, its own build directory, separate from `mda build` output in `.mda/build` (the older docs said `.mda/build`).
2. Copies project `.env` to `.mda/dev/.env` (only `.env` is staged for the server; a value exported in your shell is not, per migrate page) and adds local-only identity config. For the CLI's own settings, 0.10.0 (changelog, breaking) reads `LANGSMITH_API_KEY`, `LANGSMITH_ENDPOINT`, `LANGSMITH_WORKSPACE_ID` and, in `mda dev`, `LANGSMITH_PROJECT` from the shell first and the project `.env` second, and warns once when the two differ.
3. Creates a local Context Hub mock for instructions, skills, memory (`.mda/__contexthub__`).
4. Starts `uv run --with langgraph-cli[inmem]>=0.4.36 langgraph dev` from the build dir (needs `uv`; you do not install langgraph-cli).
5. Opens Studio (unless `--no-browser`).

Credentials: when the project uses a sandbox, user memory or connections, `mda dev` needs LangSmith credentials. It uses `LANGSMITH_API_KEY` when set; otherwise, in an interactive terminal, it reuses an earlier sign-in or asks you to sign in through the browser (CLI page).

Local behavior that differs from a deployment:

| Area | `mda dev` | Deployed |
| - | - | - |
| Identity | Studio gives a local test user; `/mcp` and all routes need no credential (unscoped local service principal) | Enforced per `identity.py` |
| User principal | `langsmith-dev` Agent Auth principal resolved from your LangSmith sign-in (a personal API key or browser sign-in) | Logged-in LangSmith user (Studio) / resolved caller |
| Sandbox | Tries provider; falls back to a temp dir and prints its path | LangSmith sandbox per thread |
| Memory | On disk in `.mda/__contexthub__`, separate from deployed memory | Context Hub |
| Schedules | Python, >=0.9.3: local crons that fire, recreated when `schedules/` changes (`--no-schedules` turns them off); older versions list them but never fire. The TypeScript dev server only lists them and warns | Crons after deploy |
| Agent-owned connections | Read `MDA_DEV_<SLUG>` env var | Workspace credential |
| Tracing | The agent's **Local** environment, project `{name}-local` (from `define_deep_agent(name=...)`) | Deployment project |

- Hot reload: `mda dev` watches the project sources and by default rebuilds and reloads the agent when you edit its source code. `--no-reload` turns that off. (The older docs said to stop and rerun after every change.)
- Schedules: the local-development page now agrees with the schedules and CLI pages. In Python projects `mda dev` creates a cron job on the local server for each file in `schedules/`, so they fire locally.
- `mda chat [path]` is a terminal client for the local agent (now on the CLI page). It reuses a running dev server or starts one (since 0.8.6; log in `.mda/dev-server.log`). Flags: `--url URL` (must be a local dev server or a tunnel to one, because `mda chat` sends no credentials), `--assistant ID` (defaults to the one `mda dev` staged, then the agent `name`), `-t/--thread ID` (continue a thread), `--env-file PATH` (>=0.10.0; env file used when it starts a dev server). Per-call HITL (`interrupt_mode="per_call"`) needs `langgraph-api` 0.16 or later under `mda dev` (0.9.3).
- Local traces are rejected until the agent record exists. `mda deploy` creates it, `mda dev` does not: create the agent once (UI or API, same identifier) or deploy once. Studio chat still works meanwhile.
- Test identity, sandbox and user-owned OAuth on a deployment, not locally. `mda deploy --agent-server-type serverless|dedicated` (default `serverless`). The 2026-11-18 docs renamed the flag; `--deployment-type` stays a hidden alias, and an older CLI may only know the old spelling (0.10.4 changelog: "Agent Server naming and flags with hidden deployment aliases"). The 0.10.0 changelog says `dev` and `prod` still work as values; the docs list only `serverless|dedicated`. Serverless is available in every LangSmith Cloud region and can scale to zero; use `dedicated` for always-on capacity (deploy page). BYOC data planes do not support Serverless and get Dedicated by default.
- `mda pull [path]` (>=0.10.2) copies `instructions.md` and `skills/` from the deployed agent's Context Hub entry into the local project, so edits made in LangSmith come back to your files. It lists every add, overwrite and delete and asks first; `--dry-run` only shows them, `-y/--yes` is required without a terminal. It never changes agent code or memories and writes nothing remote. Other flags: `-n/--name`, `--workspace-id`, `--agent-environment`, `--env-file`.
- `mda init` scaffolds an `AGENTS.md` for coding agents working in the project (0.10.2; 0.10.4 changelog). It lists the project commands and tells the agent not to run `mda deploy` unless the user asks. Build and deploy leave the root `AGENTS.md` out.

## Evals (Harbor)

MDA evals are [Harbor](https://www.harborframework.com/docs/tasks) tasks authored by a coding agent using the `langchain-eval-engineering` skill (called `eval-engineering` before the December 2026 docs; the `mda evals init` handoff still asks the coding agent to install `eval-engineering`, which points it to `langchain-eval-engineering`). Prereqs: `uv`, Docker, a coding agent (e.g. [[dcode]] or another coding agent the init command detects).

```bash
uvx --from npx-skills skills add langchain-ai/langchain-skills --skill langchain-eval-engineering --yes
uv run mda evals init -i      # -i: pick a detected coding agent or copy the prompt
```

Creates `evals/harbor-job.json` (user-owned, written only if missing) and generated `.mda/evals/runtime.json` + `.mda/evals/harbor-adapter/`. `mda init` no longer creates evals.

Task layout (each direct child of `evals/` with an instruction and tests):

```text
evals/<task>/
├── Task.md            # human-reviewed spec
├── instruction.md     # what the agent is asked to do
├── task.toml
├── environment/Dockerfile
└── tests/test.sh      # writes /logs/verifier/reward.txt (number) or reward.json (metrics)
```

Run (the handoff prints the exact command; PowerShell form on Windows):

```bash
HARBOR_LANGSMITH_DATASET=mda-my-agent-evals \
PYTHONPATH=.mda/evals/harbor-adapter \
uv run --env-file .env --python 3.12 --with 'harbor[langsmith]==0.21.0' harbor run \
  --config evals/harbor-job.json --yes \
  --plugin mda_harbor.job_plugin:MDAJobPlugin \
  --plugin mda_harbor.langsmith_plugin:LangSmithPlugin

uv run --python 3.12 --with 'harbor[langsmith]==0.21.0' harbor view .mda/evals/jobs
```

- `mda evals compile` is internal (run by the job plugin at job start).
- With `LANGSMITH_API_KEY` set, runs are recorded in the `HARBOR_LANGSMITH_DATASET` dataset.
- Trials have no Context Hub: the compiled project is copied in, so `/skills/` is the project's own `skills/` (fixed in 0.7.2). Memory is off and the authored sandbox is not instantiated in eval mode. All shell-exportable `.env` keys are forwarded to trials.
- Edit `harbor-job.json` for datasets, attempts, concurrency, env vars.
- Async subagents: `mda eval` starts a local Agent Server for an agent that declares async subagents (needs `managed-deepagents>=0.10.2` and the matching `mda` CLI; subagents page). The earlier docs said such agents could not be evaluated. Evaluated agents without declared async subagents still get neither the async `general-purpose` subagent nor the async task tools.

## The daily digest tutorial is gone; the quickstart's daily brief replaces it

The December 2026 docs removed the daily digest page (earlier the tutorial "Add a custom search tool, memory, and a schedule"). No page replaces it one for one. What to use now:

- The quickstart ("Get started locally") builds a persistent agent that sends a daily brief from the person's calendar and email. It uses runtime schedule tools and the Tool Gateway `me` kit, not agent memory plus a file in `schedules/`. Summary in [[managed]]; the tools in [[managed-channels]] and [[managed-capabilities]].
- The pieces of the old digest are still documented one by one: `memory = define_memory(agent=MemoryLayer())` in `memory.py` ([[managed-capabilities]]), and a static schedule file. The schedules page still uses `schedules/daily_digest.py` as its example:

```python
from managed_deepagents import define_schedule

schedule = define_schedule(
    cron="0 8 * * 1-5",
    timezone="America/Los_Angeles",
    prompt="Write the daily digest.",
)
```

- Schedule name = module stem. Each scheduled run starts a new thread unless you set a persistent thread ([[managed-channels]]).
- For recurring per-person work the docs now point to the heartbeat, goals and playbooks patterns ([[managed]], Patterns).
- A coding agent can scaffold and deploy with the `langchain-managed-agents` skill ([[managed]], Quickstart).

## Gotchas

- Local and deployed memory never mix; facts taught under `mda dev` are absent after deploy.
- A memory layer that "does nothing" in Studio is usually undeclared; check `memory.py` first.
- User-owned connections cannot be exercised end-to-end locally in general; deploy to test the authorization interrupt (though 0.7.0 made user grants resolve in `mda dev` via your personal key).
- For user memory and user connections `mda dev` needs you as a person: the memory page now says the `langsmith-dev` principal comes from your LangSmith sign-in, a personal API key or browser sign-in (0.8.2 required a personal access token). The built-in search page still asks for a personal `LANGSMITH_API_KEY` for Studio.
- Harbor needs Docker; eval runs pin `harbor[langsmith]==0.21.0` and Python 3.12.
- Before 0.10.5, `mda dev` restarted the server on every save when LangSmith settings were exported in the shell (changelog fix). Since 0.10.5 `mda deploy` prints the agent identity when it finishes, and `mda prepare` lets build runners compile without credentials. Since 0.11.1 deploy also prints a link to Studio chat (the quickstart calls the two links Dashboard and Chat in Studio).

## Sources

- `../sources/docs/langsmith/python/managed-agents-local-development.md`
- `../sources/docs/langsmith/python/managed-agents-evals.md`
- `../sources/docs/langsmith/python/managed-agents-quickstart.md` (daily brief; replaces the removed tutorial)
- `../sources/docs/langsmith/python/managed-agents-changelog.md` (0.11.1)
- `../sources/docs/langsmith/python/managed-agents-cli.md`
- `../sources/docs/langsmith/python/managed-agents-memory.md`
- `../sources/docs/langsmith/python/managed-agents-connections.md`
- `../sources/docs/langsmith/python/managed-agents-schedules.md`
- `../sources/docs/github/managed-deepagents-CHANGELOG.md`

## See also

- [[index]]
- [[managed]]
- [[managed-project]]
- [[managed-capabilities]]
- [[managed-channels]]
