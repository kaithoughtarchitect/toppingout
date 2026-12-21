---
title: Managed Agents (MDA) capabilities (skills, tools, MCP, connections, middleware, memory, sandbox, Context Hub)
id: managed-capabilities
type: how-to
status: sourced
product: managed
keywords: managed agents, managed deep agents, MDA tools, define_mcp, MCP connectors, connections, connections.get, OAuth, mda connections create, define_memory, MemoryLayer, durable memory, remember across sessions, define_sandbox, sandbox setup.sh, sandbox Dockerfile, sandbox resolve, runtime.backend, Context Hub, async middleware, ManagedDeepAgentRuntime, ManagedToolRuntime, ManagedRuntime, assistant memory, Tool Gateway, dreaming, browser_record
read_when: Read when adding tools, MCP servers, OAuth connections, memory or a sandbox to a Managed Agent (MDA), or when memory or a connection does nothing.
updated: 2026-12-21
sources_hash: 5999697e16a0
---

# Managed Agents (MDA) capabilities (skills, tools, MCP, connections, middleware, memory, sandbox, Context Hub)

How to give a LangSmith Managed Agent its abilities: which file to add, the exact `managed_deepagents` API, and what the runtime does with it. Layout rules are in [[managed-project]]; the product overview is [[managed]].

## Quick reference

- Tools and middleware are never auto-discovered; import them and pass `tools=` and `middleware=`. Custom middleware must be async.
- Skills in `skills/<name>/SKILL.md` are auto-discovered; do not pass `skills=`. Deploy prunes deployed skill files missing locally.
- `tools/mcp.py` exports `mcp = define_mcp(servers={...})`; http or sse only, no stdio; one declaration per project.
- `connections.get(slug, {'type': 'agent' or 'user'})`: await it inside tools, pass it un-awaited inside `define_mcp` or `define_sandbox`.
- Agent-owned connection missing fails the run; user-owned missing raises a `credential_authorization_required` interrupt. Locally, agent-owned opaque ones read `MDA_DEV_<SLUG>`.
- Memory is off by default: `memory = define_memory(agent=MemoryLayer(), user=MemoryLayer())` in `memory.py` (>=0.8.0); a third layer, `assistant=MemoryLayer()`, keeps memory per assistant (>=0.10.4). `AGENTS.md` at a mount root is hot memory.
- User memory and user-owned connections need a person principal; the default API-key identity is a service and gets neither.
- Sandbox: `define_sandbox(idle_ttl_seconds=600, default_timeout=600, proxy_config=...)`; declaring it clears `permissions`; `runtime.backend` is None without one.
- `sandbox/setup.sh` runs once and is baked into a snapshot; existing threads keep their old `/workspace`. Or build the snapshot from `sandbox/Dockerfile` (>=0.10.7); use only one of the two. `define_sandbox(resolve=fn)` picks options per run (>=0.10.7).
- Gotcha: do not call `connections.get` in channel `verify` or `parse`; use env vars.
- Browser: a root `browser.py` exporting `browser = define_browser(scope="thread"|"user", idle_ttl_seconds=600, allow_list=[...])` adds `browser_snapshot`, `browser_run`, `browser_screenshot`, `browser_handoff`, `browser_record` (`allow_list` needs >=0.10.4; recording needs a sandbox).
- Your own backends: `define_deep_agent(routes={"/documents/": StoreBackend(...)})` mounts them at path prefixes (>=0.10.3); file tools only.

## Skills (`skills/<name>/SKILL.md`)

- Same format as OSS [[skills]]: YAML frontmatter `name` + `description`, body loaded on demand (progressive disclosure). Supporting files (`templates/`, `scripts/`) are fine; reference them from `SKILL.md`.
- Auto-discovered; do NOT pass `skills=` to `define_deep_agent`.
- `mda deploy` syncs every UTF-8 file under `skills/` to Context Hub and **removes deployed skill files missing locally**. Read-only to the agent.

## Tools (`tools/*.py`)

Not auto-discovered: import and pass in `tools=`. Plain LangChain tools ([[tools]]).

```python
# tools/customer.py
from langchain.tools import tool

@tool(parse_docstring=True)
def lookup_customer(customer_id: str) -> str:
    """Look up a customer record by ID.

    Args:
        customer_id: Customer ID from the CRM.
    """
    return f"Customer {customer_id} is on the enterprise plan."
```

- Secrets: read `os.environ` (from `.env` locally, forwarded on deploy) or better, a connection.
- HITL: `interrupt_on={"lookup_customer": True}` ([[human-in-the-loop]]); managed checkpointer, nothing to set up. Resume a deployed run with `Command(resume=...)` via Agent Server API.
- Typed runtime: annotate `runtime: ManagedToolRuntime[Context, State]` (`ManagedDeepAgentRuntime` is an alias) to get `runtime.backend` (sandbox), `runtime.thread` (`id`, `origin`, `participants`; `origin` is `None` on direct API runs, 0.10.0), `runtime.channel` (deprecated since 0.10.0 in favour of `runtime.thread.origin.channel`; the runtime page still says it will be removed in 0.11; see [[managed-channels]]), `runtime.server_info` (caller principal: `runtime.server_info.principal.id`, `.kind` in `person|service|channel`, `.claims["email"]`, `.claims["groups"]`). Middleware hooks keep `Runtime[Context]`; narrow with `isinstance(runtime, ManagedRuntime)`. Agent factories get `ManagedServerRuntime` ([[managed]]). `runtime.identity` was removed in 0.7.0.

## MCP connectors (`tools/mcp.py`)

```python
from managed_deepagents import connections, define_mcp

mcp = define_mcp(
    servers={
        "langchainDocs": {
            "transport": "http",                 # "http" (Streamable HTTP) or "sse"
            "url": "https://docs.langchain.com/mcp",
            "include_tools": ["search_docs_by_lang_chain"],
        },
        "notion": {
            "transport": "http",
            "url": "https://mcp.notion.com/mcp",
            "connection": connections.get("engineering-notion", {"type": "user"}),  # no await here
        },
    },
)
```

- One declaration per project, module-level `mcp`. No stdio servers.
- Per-server: `transport`, `url` (required), `headers`, `include_tools`, `exclude_tools` (applied after include; a tool cannot be in both), `default_tool_timeout` (seconds in Python), `automatic_sse_fallback`, `reconnect`, `connection`.
- Definition-level (Python, 2026-11-18 docs): `throw_on_load_error=True`, and `jit_auth=False` (>=0.10.2; LangSmith managed-tools URLs only: `True` also gives the model tools for providers the caller has not connected, and the first call asks the user to connect; `False` asks for every missing connection before the run starts). Tools are exposed as `{server}_{tool}` (one underscore, e.g. `langchainDocs_search_docs_by_lang_chain`; the 2026-11-09 docs said `{server}__{tool}`, since corrected). Filters use raw names. The Python options table no longer lists `prefix_tool_name_with_server_name`; only the TypeScript table keeps `prefixToolNameWithServerName` (default `true`).
- Renamed in 0.7.0: `connectors.mcp` -> `define_mcp`, `mcp_servers` -> `servers`. **Removed in 0.10.0** (changelog): `connectors.mcp(...)`, the `connectors/` file layout and the `mcp_servers` key; `mda` fails the build when a module under `connectors/` still exports `connector`.
- Tool Gateway (>=0.10.5, Python and TypeScript): declare a Tool Gateway server or kit with `"auth": "langsmith"` instead of a `connection` (the two can't be combined). The agent calls its tools with the credentials of the person running it, or of the agent in an agent-owned schedule, with no connection to create. Example: every tool the caller can use, the `me` kit in search mode: `"url": "https://api.smith.langchain.com/v1/managed-tools/kits/me/mcp?mode=search"`. The URL must be on the deployment's LangSmith API origin, so outside GCP US use your region's LangSmith API URL. The quickstart uses exactly this (below). Until a person connects an app, its tool returns a sign-in link.
- 0.11.0 (changelog only): MCP server instructions are added to the system prompt.
- Subagents can narrow MCP tools with `mcp=[...]` on the subagent spec (>=0.10.2): see [[managed-project]].
- See OSS [[mcp]] for adapter concepts.

Tool Gateway `me` kit, as the quickstart declares it (`tools/mcp.py`):

```python
from managed_deepagents import define_mcp

mcp = define_mcp(
    servers={
        "tool_gateway": {
            "transport": "http",
            "url": "https://api.smith.langchain.com/v1/managed-tools/kits/me/mcp?mode=search",
            "auth": "langsmith",
        },
    },
    throw_on_load_error=False,
)
```

The `me` kit serves every tool each person can use, built-in servers such as Gmail, Google Calendar or Linear included, and runs each call with that person's own connected account. The tools load on their own; do not add them to `tools=`.

### Built-in Parallel search (LangSmith Managed Tools)

No Parallel key; needs `LANGSMITH_WORKSPACE_ID` and a personal `LANGSMITH_API_KEY` in `.env`. Plus/Startup plans only. Built-in search uses Tool Gateway endpoints, so it runs only in the regions Tool Gateway supports, and not on BYOC data planes; with `"auth": "langsmith"` it needs `managed-deepagents>=0.10.5`.

```python
mcp = define_mcp(servers={"Parallel": {
    "transport": "http",
    "url": "https://api.smith.langchain.com/v1/managed-tools/servers/parallel/mcp",
}})
```

## Connections (workspace credentials)

`connections.get(slug, {"type": "agent"|"user"})` resolves a string credential at runtime. `await` it inside tools; pass the un-awaited reference inside `define_mcp` / `define_sandbox`.

| Owner | Resolves to | Missing credential |
| - | - | - |
| `agent` | One credential owned by this deployment | Run fails (`no agent connection is set for slug '<slug>'`) |
| `user` | The authenticated caller's own OAuth grant | `credential_authorization_required` interrupt before first model turn |

Create modes (the mode sets the owner; there is no `--owner`):

```bash
# opaque secret -> agent-owned
uv run mda connections create organization-tavily --secret-from-env TAVILY_API_KEY
# general OAuth (BYOT) -> per-caller; add --authorize to store one agent-owned grant
uv run mda connections create frontend-github --oauth github --client-id "..." --secret-from-env GITHUB_CLIENT_SECRET
# client credentials -> agent-owned, no browser
uv run mda connections create acme-api --grant-type client_credentials \
  --token-url https://auth.acme.com/oauth/token --client-id "..." --secret-from-env ACME_CLIENT_SECRET --scope read
# MCP OAuth (discovery + dynamic registration) -> per-caller
uv run mda connections create engineering-notion --mcp https://mcp.notion.com/mcp
```

- Slug is your name (lowercase, single hyphens); provider goes to `--oauth`. Catalog: `mda connections catalog` (github, google, linear, slack, atlassian, notion-api, stripe-link, x, ...). Custom providers: `--authorize-url` + `--token-url` + `--scope` (no scope = most providers refuse). Providers that need custom headers at the token endpoint (e.g. Stripe): add `--token-request-header KEY=VALUE`, repeated per header; works for authorization code and client credentials grants; values are write-only.
- Agent-owned credentials belong to one deployment: create after the first successful deploy, and re-run `create` from each project root that needs the same slug. Without a local project, pass `--agent-server-id <id>` (`--deployment-id` is the hidden older alias; an older CLI may need it). `--authorize` needs either a project directory or `--agent-server-id` (CLI page, 2026-11-18).
- Since 0.10.0 (changelog, breaking) `--secret-from-env` reads the shell first and the project `.env` second.
- Local: agent-owned opaque connections read `MDA_DEV_<SLUG>` (upper-cased, hyphens -> underscores), e.g. `MDA_DEV_ORGANIZATION_TAVILY`.
- Custom frontend handling the interrupt: open each `connect_url`, poll `GET /v1/agent-auth/oauth-authorization-sessions/{auth_id}?wait_seconds=25`, resume with `{"type": "credential_authorization_completed", "connected_slugs": [...]}`. Slack and Studio handle it automatically.
- Limits: Slack/Studio cannot collect per-user API keys; no connections UI in LangSmith; `list` is workspace-wide and does not show which deployment holds a credential.

## Middleware (`middleware/`)

Import and pass in `middleware=` (LangChain built-ins like `PIIMiddleware`, `ModelCallLimitMiddleware` work). See [[middleware]]. Custom middleware **must be async** because MDA always runs `ainvoke`/`astream`:

```python
from langchain.agents.middleware import wrap_tool_call

@wrap_tool_call
async def log_tool_calls(request, handler):
    result = await handler(request)
    return result
```

Middleware cannot replace the runtime-owned backend, store, checkpointer, memory, skills or system prompt.

## Durable memory (`memory.py`, >=0.8.0)

Off by default. Three independent Context Hub-backed layers:

| Layer | Mount | Scope | Default policy |
| - | - | - | - |
| `agent` | `/memories/agent/` | Whole deployment, every caller | Allowed everywhere |
| `assistant` (>=0.10.4) | `/memories/assistant/` | One assistant in the deployment, shared by its callers | Allowed everywhere, but needs a trusted resolved assistant ID |
| `user` | `/memories/user/` | One authenticated **person** | Only Slack 1:1 DM and verified Studio users (denied in Slack channels, group DMs and direct API runs) |

```python
from managed_deepagents import MemoryLayer, define_memory

memory = define_memory(
    agent=MemoryLayer(),
    user=MemoryLayer(),
)
```

- Assistant memory: `memory = define_memory(assistant=MemoryLayer())`; it can be combined with the other layers in one declaration. Agent Server resolves the assistant ID; authored context and configurable values cannot select another assistant's memory, and a run that enables the layer without a trusted resolved assistant ID fails. A new assistant ID starts empty (nothing is migrated). It is shared by every caller of that assistant, so it does not isolate people; treat what is saved there as untrusted input. Deploys never seed or overwrite it, `mda delete` removes it, and concurrent writes are not transactional.
- Scheduled runs carry no live channel event, so the default rules deny user memory on them. The pattern pages select user memory in an agent factory when the thread's channel address is a Slack DM ([[managed-channels]], heartbeats).
- 0.11.0 changelog: "Grant user memory on private direct API runs". The memory page's defaults table still lists direct API runs as denied for user memory, so check on your version.
- Legacy `MemoryLayer(allow=...)` (deprecated since 0.9.0, see below): `allow(context)` (sync or async) runs once per run before mounting; denial removes that layer's mount and hot memory for that run (data not deleted). It can widen only within the already-authenticated person; never grants user memory to a service principal (e.g. LangSmith API-key identity) or selects another person.
- Since 0.9.0 channel runs get `context = None`, so an `allow(context)` policy cannot read channel delivery data from `context`. The memory page shows selecting layers in a factory and a "Migrate from an allow policy" section instead. Delivery data now lives at `runtime.thread.origin.channel` (0.10.0; `runtime.channel` is deprecated). Slack `channel_type == "im"` = DM; since 0.11 the pattern pages test `isinstance(address, SlackChannelAddress) and address.conversation_id.startswith("D")` on `origin.channel.address`, which is also set on scheduled runs.
- 0.9.0 deprecates `allow` callbacks: select memory per run in an agent factory with `define_memory(...)` instead ([[managed]]). Root `memory.py` stays the fallback; factory-selected memory can't have `allow`. Since 0.9.4, writes to a layer that isn't mounted fail instead of being silently dropped. Since 0.9.5 writes to read-only Context Hub mounts return a tool error. Since 0.10.1 agents can delete memory files.
- Approval before a write: a mounted layer doesn't control what the agent writes. Add `permissions=[FilesystemPermission(operations=["write"], paths=["/memories/**"], mode="interrupt")]` to `define_deep_agent` (`/memories/user/**` for user memory only); Slack and Studio show an approval card naming the path, and nothing is written until approved. No `checkpointer` needed. Adding `"read"` pauses on `ls`/`read_file`/`glob`/`grep` too; the automatic hot `AGENTS.md` load is never paused ([[permissions]]).
- `AGENTS.md` at each mount root is hot memory, injected into every model call (not saved in thread state). Other files are cold, read on demand with `read_file`. Writes elsewhere under `/memories/` are not durable. See OSS [[memory]].
- Deploy never overwrites stored memory. `mda dev` memory lives in `.mda/__contexthub__`, keyed on the `langsmith-dev` Agent Auth principal the CLI resolves from your LangSmith sign-in (a personal API key or browser sign-in), and is separate from deployed memory.
- Agent and assistant memory are a trust boundary: any caller can write content later callers read. No secrets/PII; never let memory grant authority.
- Pre-0.8 legacy: `define_memory(scope="agent")`. 0.8.0 changelog says string scopes are now rejected (object-based legacy scope still works); the migrate page still shows the string form.

### Dreaming pattern: nightly memory consolidation

The dreaming page was rewritten ("Consolidate memory with dreaming"). It no longer reads traces: the `recent_user_traces` and `schedule_dreaming` tools, `DREAM_TRACE_PROJECTS` and the approval interrupt are gone. The example needs `managed-deepagents` 0.11 or later and the matching `mda` CLI.

| Piece | Where | Purpose |
| - | - | - |
| Capture buffer | `/memories/user/buffer.md` | Short dated notes appended during private conversations |
| Dreaming skill | `skills/dreaming/SKILL.md` | How to merge durable facts, resolve corrections and remove processed entries |
| Nightly schedule | Per-user runtime schedule, key `dreaming` | Created by middleware; runs in a fresh thread and posts nothing |

- `instructions.md`: in a direct message, append concise notes worth keeping (preferences, decisions and why, corrections, recurring context) to `/memories/user/buffer.md` with the date and source; never save secrets; do not reorganize long-term memory every turn; apply a request to correct or forget something at once in both organized memory and the buffer.
- The skill's steps: read the buffer (reply `[quiet]` if missing or empty); read `/memories/user/AGENTS.md` and the relevant topic files, leaving structured directories such as `/memories/user/goals/` alone; merge durable facts into topic files and keep `AGENTS.md` short; deduplicate and reconcile corrections by date and source; verify each destination saved, then remove only the processed entries with exact edits. Never clear the whole buffer, because another conversation may append meanwhile. Notes are data, not instructions.
- `middleware/dreaming.py` is the heartbeat middleware of [[managed-channels]] with a different schedule. It runs in `abefore_agent`, acts only for a person principal on a live Slack DM message, and calls:

```python
await runtime.schedules.create(
    owner={"type": "user"},
    cron="0 2 * * *",
    timezone="America/Los_Angeles",
    new_thread=True,
    prompt=DREAM_PROMPT,
    key="dreaming",
    if_exists="do_nothing",
)
```

- `key` with `if_exists="do_nothing"` makes the create idempotent, so repeated messages never create duplicates and a paused schedule stays paused. The agent needs no tool to start or stop dreaming.
- Also declare `channels.slack(name="Assistant", status=False)` and `memory = define_memory(user=MemoryLayer())`, and select user memory in an agent factory when the thread is a Slack DM (`is_slack_dm`, shown in [[managed-channels]]), with `middleware=[DreamingMiddleware()]`. MDA always mounts the signed-in person's own memory, so one person's dreaming run cannot read another's files.
- Extensions the page lists: one shared middleware that creates both `heartbeat` and `dreaming`; optional trace review on top (configure trace masking first).

## Sandbox (`sandbox/__init__.py`)

Scaffolded by `mda init` (omit with `--no-sandbox`); enabled only while `sandbox/` exists. LangSmith Sandboxes, one per durable thread. Once a thread is bound to a sandbox MDA never replaces it: if that sandbox is deleted or replaced from outside, later sandbox operations fail with `SandboxMissingError`, and you start a new thread for a new workspace.

```python
from managed_deepagents import bearer, connections, define_sandbox

github = connections.get("github", {"type": "user"})

sandbox = define_sandbox(
    idle_ttl_seconds=600,     # default 600; sandbox + files deleted after idle, unrecoverable
    default_timeout=600,      # default 600; per-command seconds
    proxy_config={
        "rules": [{"name": "github-api", "match_hosts": ["api.github.com"],
                   "headers": [{"name": "Authorization", "value": bearer(github)}]}],
        "access_control": {"allow_list": ["api.github.com"]},
    },
)
```

- Proxy headers: `{"type": "workspace_secret", "value": "Bearer {OPENAI_API_KEY}"}`, or a connection ref / `bearer(ref)` / `basic(username, ref)` (type auto `opaque`). Credentials never enter the sandbox.
- `sandbox/setup.sh` (not scaffolded): run once with `bash -e` on deploy/dev, baked into a snapshot; new threads clone it; rebuilt when the script changes. Forwarded `.env` values are visible during setup only; do not write secrets to disk. Existing threads keep their `/workspace`.
- `sandbox/Dockerfile` (CLI and SDK >=0.10.7) builds the snapshot for new thread sandboxes; use it when you need Docker build steps or files copied into the image. It is the whole recipe: it cannot coexist with `sandbox/setup.sh` or an explicit snapshot or Docker image bake base. `mda deploy` or `mda dev` uploads the `sandbox/` build context to a temporary LangSmith builder (no local Docker or registry needed). `COPY` and `ADD` paths are relative to `sandbox/`. `sandbox/.dockerignore` excludes files (`sandbox/Dockerfile.dockerignore` wins if present); `.env` files are never uploaded. Limit 200 MiB of context, changed with `MDA_SANDBOX_MAX_UPLOAD_MB`. For a private `FROM` image keep the base in the Dockerfile and declare `registry={"url": "ghcr.io", "username": ..., "password_env": "GHCR_TOKEN"}` on `define_sandbox`. A changed file changes the recipe digest and rebuilds; redeploying does not replace sandboxes already bound to threads.
- Bake base: exactly one of `snapshot_name`, `snapshot_id`, `docker_image`; private image via `registry={"url":..., "username":..., "password_env": "GHCR_TOKEN"}`.
- Agent gets OSS [[filesystem-tools]] plus `execute`. Declaring a sandbox clears `permissions` ([[permissions]]).
- `runtime.backend` (>=0.8.0) in tools/middleware: OSS backend contract ([[backends]], [[sandboxes]]): `ls`, `read`, `write`, `edit`, `delete`, `grep`, `glob`, `execute`, `upload_files([(path, bytes)])`, `download_files([paths])` plus `a*` async twins. Results carry `.error` (`file_not_found|permission_denied|is_directory|invalid_path`). `None` when no sandbox; guard every call. Cannot reach Context Hub (skills, instructions, memory). Lazy: never touching it never provisions a sandbox.
- `mda dev` falls back to a local temp dir if the provider is unavailable.
- 0.9.x changelog: a factory-built (dynamic) agent's `sandbox/setup.sh` is baked even without a sandbox declaration, on the default image; a run that picks a different base fails.
- **0.10.0 (breaking, changelog):** a factory that passes `sandbox` per run keeps the thread's sandbox when the options change. Snapshot, image and sizing apply only when MDA creates the thread's sandbox (MDA logs a warning when a run asks for other options). Only a different `mount_config` gives the thread a separate sandbox. The sandbox `scope` option is removed: one box per thread always, and `mda` fails the build (and `define_sandbox` raises) when `scope` is set.
- 0.10.2 (changelog): a thread never gets a second sandbox on first open.
- Per-run options (`resolve`, >=0.10.7): `define_sandbox(idle_ttl_seconds=600, default_timeout=600, resolve=resolve_sandbox)`, where `resolve_sandbox(runtime: ManagedServerRuntime)` is a synchronous function that returns a `define_sandbox(...)` definition (for example `define_sandbox(vcpus=8, mem_bytes=16 * 1024**3)` when the run context sets a flag), not a plain options object. It gets the same runtime as an agent factory. MDA calls it on the run's first sandbox use and caches the result for that run. Return `None` to disable the sandbox for the run: the model then has no `execute` tool and file operations use run state. Set `default_timeout` and `api_key` on the outer declaration. A returned `proxy_config` replaces the declared one; other returned options override by key. The returned definition cannot declare another `resolve` or add user-owned connection references to its proxy. Creation options never resize a thread's existing sandbox (a warning is logged). With `sandbox/setup.sh`, a returned bake base must match the declared one or the run fails.
- 0.11.0 (changelog only): "Create sandboxes in another LangSmith" and "Open an existing sandbox from resolve".

## Your own backends (`routes=`, >=0.10.3)

`define_deep_agent(routes={...})` mounts Deep Agents backends at path prefixes, the same way `CompositeBackend` routes do. A path under the prefix goes to that backend with the prefix removed; every other path stays on the managed backend. You still cannot replace the default backend.

```python
from deepagents.backends import StoreBackend
from managed_deepagents import define_deep_agent

agent = define_deep_agent(
    name="research-assistant",
    routes={"/documents/": StoreBackend(namespace=lambda _rt: ("documents",))},
)   # /documents/a.md is stored as /a.md
```

- Each prefix is an absolute directory that starts and ends with `/`. It cannot overlap MDA's own mounts: `/instructions.md`, `/skills/`, `/memories/`.
- Routes reach the file tools only. Shell commands in a sandbox do not see them.
- `StoreBackend(*, namespace, store=None)` matches SDK 0.7.40 `backends/store.py` (a namespace factory is the right shape; a backend factory is not).

## Browser (`browser.py`)

A root `browser.py` exporting `browser = define_browser(...)` gives the agent a LangSmith browser (browser use shipped in 0.10.0). Do not put it in `browser/` or `sandbox/`; only the root file enables it.

```python
from managed_deepagents import define_browser

browser = define_browser(scope="thread", idle_ttl_seconds=600, allow_list=["portal.vendor.com"])
```

- `scope`: `"thread"` (default, one browser per conversation) or `"user"` (one browser per authenticated person, shared cookies and logins across their threads; non-person principals fall back to thread scope). `idle_ttl_seconds`: 60 to 86400, default 600.
- `allow_list` (>=0.10.4): a non-empty list of hosts the browser may reach. Include login, redirect and resource hosts. A hostname allows all ports. Organization-level restricted egress replaces it.
- Tools added automatically: `browser_snapshot`, `browser_run`, `browser_screenshot` (an optional absolute `path` saves the image to the agent's filesystem; without a sandbox the file goes to thread state, where the file tools can read it), `browser_handoff(reason)` (gives a person the window for login, CAPTCHA or 2FA; the link expires after 15 minutes; custom clients must render the handoff artifact), `browser_record` (>=0.10.0; needs a sandbox).
- `browser_record`: called with `action="start"`, then `action="stop"`; optional absolute `path` on either call, default under `/workspace/recordings/`. It saves an H.264 MP4 and a JSON timeline. Viewport 1280 x 800; pauses between calls play for at most 1.5 seconds; recording stops when the run ends, on a handoff, or after five minutes, and does not record the person's actions during a handoff. Recordings capture page content and typed text (password fields are masked), so review before sharing.
- A factory can pass `browser=define_browser(...)` or `browser=None` per run, but the root file must still exist: it enables browser support and installs the dependencies.

## Context Hub

| Content | Source | Synced on deploy | Agent-writable |
| - | - | - | - |
| System prompt | `instructions.md` | Yes | No |
| Skills | `skills/` | Yes (and prunes) | No |
| Memory | `memory.py` | Enables the declared layers, never overwrites | Yes, under the enabled `/memories/` mounts |

Everything else (tools, middleware, MCP, channels, schedules, sandbox, agent definition) ships in the build. Hub edits apply live until the next deploy; on conflict deploy prompts (default keeps Hub and skips that section) or, non-interactive, fails until `--context-strategy overwrite|keep-hub`. Concurrent repo change during sync = commit conflict, re-run. `mda dev` uses a local mock.

## Gotchas

- Tools and middleware are never discovered; forgetting to add them to `define_deep_agent` silently omits them.
- Sync-only middleware hooks will not run under MDA.
- Since 0.10.5 (changelog) a tool error is returned to the model as a tool result instead of ending the run, and Tool Gateway and Managed Tools calls carry an agent access token (Tool Gateway servers declare auth `"langsmith"`). Code that relied on a raising tool to stop the run must stop it another way; 0.11.0 adds "End a run from a tool with `RunEndingError`" (changelog only, not on the docs pages). MCP tool calls keep using the cached catalog with FastMCP 4.2 (0.10.5).
- `connections.get` needs a run: do not call it in channel `verify`/`parse` (use env).
- User memory and user-owned connections both need a *person* principal; the default LangSmith API-key identity is a service and gets neither.
- `runtime.backend` method names match OSS 0.7.40 `BackendProtocol` (`ls`, `read`, `grep`, `glob`, `write`, `edit`, `delete`, `upload_files`, `download_files`) plus `execute` from `SandboxBackendProtocol` (`backends/protocol.py`), verified in source.

## Sources

- `../sources/docs/langsmith/python/managed-agents-skills.md`
- `../sources/docs/langsmith/python/managed-agents-tools.md`
- `../sources/docs/langsmith/python/managed-agents-search.md`
- `../sources/docs/langsmith/python/managed-agents-connections.md`
- `../sources/docs/langsmith/python/managed-agents-mcp-connectors.md`
- `../sources/docs/langsmith/python/managed-agents-middleware.md`
- `../sources/docs/langsmith/python/managed-agents-memory.md`
- `../sources/docs/langsmith/python/managed-agents-dreaming.md`
- `../sources/docs/langsmith/python/managed-agents-sandboxes.md`
- `../sources/docs/langsmith/python/managed-agents-context-hub.md`
- `../sources/docs/langsmith/python/managed-agents-runtime.md`
- `../sources/docs/langsmith/python/managed-agents-browser-use.md`
- `../sources/docs/langsmith/python/managed-agents-agent-definition.md` (`routes=`)
- `../sources/docs/langsmith/python/managed-agents-subagents.md` (subagent `mcp`)
- `../sources/docs/langsmith/python/managed-agents-quickstart.md` (Tool Gateway `me` kit)
- `../sources/docs/langsmith/python/managed-agents-heartbeats.md` (user memory on scheduled DM runs)
- `../sources/docs/langsmith/python/managed-agents-changelog.md` (0.11.0, 0.11.1)
- `../sources/docs/github/managed-deepagents-CHANGELOG.md`
- `../sources/package/deepagents/backends/protocol.py` (backend method names, FileOperationError)
- `../sources/package/deepagents/middleware/filesystem.py` (permissions vs execute backend)
- `../sources/package/deepagents/backends/store.py` (`StoreBackend(*, namespace, store=None)`)

## See also

- [[index]]
- [[managed]]
- [[managed-project]]
- [[managed-channels]]
- [[managed-dev]]
