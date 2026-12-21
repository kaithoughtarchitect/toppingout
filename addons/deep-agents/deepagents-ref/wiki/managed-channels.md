---
title: Managed Agents (MDA) channels, identity, schedules and MCP endpoint
id: managed-channels
type: how-to
status: sourced
product: managed
keywords: managed agents, managed deep agents, MDA Slack, channels.slack, channels.http, webhook, HTTP channel, define_identity, identity.py, Supabase, define_schedule, cron, schedules, runtime.schedules, reminders, scheduled agent, Slack reactions, MCP endpoint, /mcp, interrupt_on Slack, attach_file, user_prompt_response, INTERRUPT_CORRELATION_KEY, heartbeat, heartbeats, playbooks, goals, watch mode, SlackChannelAddress, ScheduleExistsError, keyed schedule, if_exists
read_when: Read when wiring a Managed Agent (MDA) to Slack or a webhook, controlling who can call it, adding a cron schedule, a heartbeat, goals or playbooks, or exposing it over MCP.
updated: 2026-12-21
sources_hash: afd89651316f
---

# Managed Agents (MDA) channels, identity, schedules and MCP endpoint

Everything that decides who can start a LangSmith Managed Agent run and how: Slack and HTTP channels (`channels/`), agent-owned Slack interrupts, caller identity (`identity.py`), cron schedules (`schedules/`), and the `/mcp` endpoint that lets other agents call yours. Overview: [[managed]]; file rules: [[managed-project]].

## Quick reference

- Slack: `channel = channels.slack(name=..., description=...)` in `channels/slack.py`; one per deployment; `mda channels init slack` adds it; deploy cannot use `--no-wait`.
- Slack HITL supports only approve and reject; `trigger_mode="mention"|"thread"|"all"` (default `"mention"`) picks which channel messages start runs, DMs always trigger; an exact `[quiet]` answer posts nothing.
- Slack file transfer (>=0.8.0) needs a sandbox; incoming files land in `/workspace/attachments/`, send back with `attach_file(path)`, and say so in `instructions.md`.
- HTTP channel (>=0.8.0): `channels.http(provider=..., verify=..., parse=...)` serves `POST /channels/<name>/events`; `verify` is the only auth, so check a signature on `raw_body`.
- HTTP `thread_id` must be a UUID (map external IDs with `uuid.uuid5`); 202 means accepted, not finished.
- Identity: `define_identity(auth=...)` with `auth.langsmith_api_key()` (default), `auth.supabase(...)`, a JWT provider dict (`issuer`, `audience`, `discover` or `jwks`, `claims`), or 'backend' plus `MDA_INGRESS_SECRET`. Service API-key callers have no private threads; a personal access token counts as a person (0.10.2).
- Channel delivery data: read `runtime.thread.origin.channel` (0.10.0); `runtime.channel` is deprecated (the docs say removal in 0.11). Since 0.11 `origin.channel.address` is a typed address (`SlackChannelAddress`) that is also set on scheduled runs.
- Steering (beta, >=0.10.2): a message from the same user during a run joins that run at its next model call instead of starting a new run.
- Slack, GitHub (experimental) and Linear (experimental) channels; `mda channels setup` (>=0.10.1, experimental) sets up channels of a deployed agent without deploying.
- Schedules: `define_schedule(cron=..., timezone=..., prompt=...)`; 5-field cron only, static literals only, exactly one of `prompt` or `input`.
- Since 0.9.3 `mda dev` creates the schedules on the local server, so they fire locally (`--no-schedules` stops that); on deploy, crons are created only after `DEPLOYED` and recreated on every deploy.
- Runtime schedules (>=0.9.0): tools you write call `runtime.schedules.create(owner=..., cron=... or at=..., prompt=...)`; max 20 per owner per agent by default. Since 0.11: `key=` with `if_exists="do_nothing"` makes a create idempotent, and `list(thread_id=...)` filters to one thread.
- Every deployment serves `<DEPLOYMENT_API_URL>/mcp` with the agent as one tool named after `name`; send an `x-api-key` header, since URL-only clients hit a misleading OAuth error.
- Patterns below: watch mode (Slack `"thread"` or `"all"` + `[quiet]` + thread check-ins), heartbeats (one keyed user-owned schedule per person, created by middleware), goals (goal files in user memory, advanced by the heartbeat) and playbooks (shared skills people adopt on their own schedule).
- Gotcha: agent-owned interrupt tools re-run from the top on resume; guard side effects.

## Channels (`channels/<name>.py`)

- One module per channel, module-level `channel`; file stem = channel name (unique; `channels/channel.py` forbidden). Only direct children of `channels/` count.
- Flow: provider event -> verify/normalize -> resolve identity + thread -> run -> post final reply.
- Runs on a channel thread carry `runtime.thread.origin` (0.10.0): `origin.channel` (name, `provider`, normalized `event`, optional `raw_event`, optional `post`) plus the `sender` of the latest message; `runtime.thread` also has `id` and `participants`. `runtime.channel` (the 0.9.x location) is deprecated; the runtime page still says it "will be removed in 0.11", and the 0.11 changelog entries do not mention the removal. The origin is set in every run on a channel thread (Studio resumes, scheduled runs, async subagent wake-ups), but `event` and `raw_event` are set only in the run the message started, so they can be `None`. `origin.channel.address` (>=0.11) is the typed conversation address, such as `SlackChannelAddress` with `conversation_id` and optional `thread_ts`; it is present on every run of the thread, scheduled runs included, and `None` for providers without a typed address such as `channels.http()`. Event types: `message`, `schedule` (a scheduled run on a channel thread; carries `new_thread`) and `user_prompt_response`. On channel runs `runtime.context` is `None` (since 0.9.0). By default `post` replies to the conversation that started the run (the older docs called the reply target private). Direct API runs keep `context` validated against your `context_schema`; check `runtime.thread.origin` to tell the two apart (a `channel` key in direct-call context does not create an origin).
- `post({"type": "content", "content": "..."})` or `post({"type": "native", "native": {...}})` sends an *additional* message; the final agent reply is still automatic.
- A channel thread is owned by its source conversation (`mda:source-thread:{provider}:{key}`), not by the first sender (0.7.0).
- Channel vs MCP connector: channels start runs; connectors give tools ([[managed-capabilities]]).
- Experimental channels (0.10.0 changelog; `mda dev`, `build` and `deploy` warn when a project declares them): `channels.github()` starts runs from GitHub App events (one thread per issue or PR; 0.10.4 lets it handle its own App's events) and `channels.linear()` answers Linear agent sessions. `mda deploy` creates or reuses the App. The 2026-11-18 Python docs fetched here have no page for either, so their Python arguments are unverified.
- Experimental handler options (0.10.0 changelog, spelled in TypeScript case there): Slack `onEvent`, `multitaskStrategy`, `onFinish`, `status`, `reply: "none"`; HTTP `input`, `onReceived`, `onFinish`, `multitaskStrategy`, `reply`, and `parse` may return `cancel`. `resolveUser` maps a verified channel sender to one of your users. The Python docs document `status` (see Slack below) and an `on_event` `"message"` handler that returns `None` to drop a message before a run (watch-mode page); the other Python names are not in the fetched docs, so check `help(channels.slack)` on your install. The 0.11.0 changelog adds more experimental handler features (several runs from one handler, replying without a run, Slack edits, deletions and reactions, Slack `app` and `ignoreBots` options), also not in the Python pages.

### Steering: messages to a running agent (beta, >=0.10.2)

- When the same user sends a message while the agent runs on that thread, the message waits as a queued run. Before each model call the agent cancels that queued run with reason `taken` and adds its messages to the active run. After the final answer it checks once more, so a late message sends the run back to the model.
- It acts between steps: a tool call or model call already in progress finishes first.
- These queued runs do not join and run after the active run ends: an interrupt response (such as an approval), a message from a different user, or a run that sets a webhook, forks from an earlier checkpoint, or sets input other than messages.
- Only the main agent takes messages; while a subagent runs, messages wait for the main agent's next model call. If the queue cannot be read or cancelled, messages stay queued in order.

### Slack

```bash
uvx --from managed-deepagents mda init my-agent --channel slack   # new project
uv run mda channels init slack                                     # existing project
```

```python
# channels/slack.py
from managed_deepagents import channels

channel = channels.slack(
    name="Support Agent",                  # 1-35 chars
    description="Answers order questions", # <=139 chars
    icon="support-agent.png",              # relative to channels/, 512x512 PNG <=1MB; auto-generated if omitted
    background_color="#1d4ed8",
    trigger_mode="mention",                # "mention" (default) | "thread" | "all"; DMs always trigger
    allow_bot_triggers=False,
)
```

- Run progress (>=0.10.0; Slack page, "Show run progress"): while a run works Slack shows a working status, and apps with Slack's agent view also show a Stop button that cancels the conversation's runs (cancelled runs report `run.cancelled`). Apps LangSmith manages have agent view on; for your own app turn on Agents & AI Apps and add the `assistant:write` scope. `status` (experimental) replaces the default phrases: a string (`status="is on it"`), a list of plan steps (a title string or `{"title": ..., "status": "pending"|"in_progress"|"complete"|"error"}`), or a sync or async function that gets `{"state": ...}` and returns a status or `None` to keep the current one (a function that raises, takes over one second or returns an invalid value also leaves it unchanged). `status=False` (>=0.10.3) hides both the status and the Stop button; final replies, errors and approval requests still appear.
- Reactions (0.9.0): the bot reacts to the message that starts a run with `eyes` by default. `channels.slack(..., reactions=False)` turns it off; a short name picks another emoji; a sync or async callable gets `{"text": ...}` and returns a short name (errors, or more than five seconds, fall back to the default).
- Trigger mode (0.10.0; Python Slack page since 2026-11-25): `trigger_mode` (`str`, default `"mention"`). `"mention"`: only messages that mention the agent. `"thread"`: one mention, then every later reply in that thread. `"all"`: every message in the channels the agent is in. DMs always start runs. `trigger_on_all_messages` (deprecated in 0.10.0) is gone from the Python page; use `trigger_mode="all"`. In `thread` and `all` mode the agent also gets messages not meant for it: if it answers exactly `[quiet]` the run posts nothing, so tell it in `instructions.md` when to answer `[quiet]`. 0.11.0 (changelog) also treats an answer that ends with a `[quiet]` line as quiet.
- One Slack channel per deployment. On the first deploy you choose the Slack app (>=0.10.0; the Slack page now documents this); later deploys reuse it. Options the CLI shows: **Create a new Slack app in <workspace>** (LangSmith creates and manages it; authorize LangSmith in Slack if asked), **Create a new Slack app** from a prepared manifest when app management is unavailable (self-hosted without an authorized workspace included; you install it and enter its bot token and signing secret), or **Use an existing Slack app** (follow the CLI's settings checklist, then enter the `xoxb-` bot token and signing secret). Slack sends an app's events to one URL, so reusing an existing app stops delivery to its previous receiver. The CLI waits for authorization or admin approval (up to one hour) and continues by itself; no Enter needed. Without prompts (CI): set both `MDA_SLACK_BOT_TOKEN` and `MDA_SLACK_SIGNING_SECRET` in the deploy shell or `.env` for your own app; they are CLI-only and are not put in the deployed agent's environment. Without them a non-interactive deploy can use a LangSmith-managed app only if Slack authorization is already done. Since 0.10.1 a Slack deploy with a service key stops and names the key to use. After first deploy the app sends you a welcome message. Cannot use `--no-wait`. For a LangSmith-managed app, redeploy to apply name, description, icon or colour changes; for your own app change them in Slack.
- `mda channels setup [channel]` (>=0.10.1, experimental) runs the deploy's channel setup against the deployed agent without deploying. `--json` (or no terminal) only reports each channel's state and exits non-zero unless all are set up, so it works as a CI check. Flags: `-n/--name`, `--workspace-id`, `--agent-environment`, `--env-file`. `mda deploy` also sets up an existing deployment's channels before uploading; a channel that cannot be set up stops the deploy.
- HITL from `interrupt_on` renders in Slack with **only `approve` and `reject`** ([[human-in-the-loop]]).
- File transfer (>=0.8.0, requires a sandbox): incoming files land in `/workspace/attachments/`; agent sends files via the `attach_file(path)` tool (path under `/workspace`). Never automatic, so say it in `instructions.md`. 200 MiB each way; files scoped to the Slack thread's sandbox; everyone in the thread can reach them. Files in a forwarded Slack message are staged too (>=0.11.1).
- Slack user-owned connections: Slack renders the OAuth connect link and resumes the run.

### Watch mode pattern

A Slack agent that follows a thread (or a whole channel) and decides when to reply. The page now defaults to `"thread"` mode; thread-filtered check-in listing needs `managed-deepagents` 0.11 or later and the matching `mda` CLI.

```python
# channels/slack.py
from managed_deepagents import channels

channel = channels.slack(
    name="Watch Agent",
    trigger_mode="thread",
    reactions=False,
    status=False,
)
```

```markdown
# Slack watch agent

In a channel, join a thread when mentioned and read every later reply. Answer
direct questions and mentions. For other replies, respond only when you can add
something useful. Otherwise, respond with exactly [quiet].
```

- In `"thread"` mode one mention joins a channel thread and every later reply in it starts a run. Use `"all"` when the agent should read every unmentioned top-level message; then every message starts a run and costs usage. Turning off reactions and status keeps the agent invisible when it chooses not to reply. In `"all"` mode, return `None` from an `on_event` `"message"` handler on `channels.slack(...)` to drop a message before a run starts.
- Check-ins: three custom tools schedule, list and cancel one-time runs in the current thread. Shared-channel check-ins are owned by the agent, so any participant in the thread can inspect or cancel them. Check-ins run as the agent and see messages already delivered to that thread. Instructions: call `schedule_check_in` when a later check could help, use the other two when someone asks what is pending or the issue resolves early, and on a check-in reply only if something is new, else `[quiet]`.

```python
# tools/watch.py
from datetime import datetime, timedelta, timezone

from langchain.tools import tool
from managed_deepagents import ManagedDeepAgentRuntime, ScheduleNotFoundError

AGENT = {"type": "agent"}


@tool
async def schedule_check_in(
    prompt: str, minutes: int, runtime: ManagedDeepAgentRuntime
) -> str:
    """Schedule one check-in in the current conversation, 2 to 1440 minutes from now."""
    origin = runtime.thread.origin
    if origin is None or origin.channel.provider != "slack":
        return "A Slack conversation is required to schedule a check-in."
    if not 2 <= minutes <= 1440:
        return "Choose a delay between 2 and 1440 minutes."
    item = await runtime.schedules.create(
        owner=AGENT,
        at=datetime.now(timezone.utc) + timedelta(minutes=minutes),
        new_thread=False,
        prompt=prompt,
    )
    return f"Scheduled check-in {item['id']}."


@tool
async def list_check_ins(runtime: ManagedDeepAgentRuntime) -> str:
    """List pending check-ins for the current thread."""
    page = await runtime.schedules.list(
        owner=AGENT,
        thread_id=runtime.thread.id,     # server-side filter, >=0.11
        limit=100,
    )
    lines = [
        f"{item['id']} at {item.get('at')}: {item.get('prompt', '')}"
        for item in page["items"]
    ]
    return "\n".join(lines) or "No pending check-ins in this thread."


@tool
async def cancel_check_in(
    schedule_id: str, runtime: ManagedDeepAgentRuntime
) -> str:
    """Cancel a pending check-in in the current thread."""
    try:
        found = await runtime.schedules.get(schedule_id, owner=AGENT)
    except ScheduleNotFoundError:
        return f"No check-in {schedule_id} in this thread."
    if found["thread"].get("id") != runtime.thread.id:      # verify the thread before cancelling
        return f"No check-in {schedule_id} in this thread."
    await runtime.schedules.delete(schedule_id, owner=AGENT)
    return f"Cancelled check-in {schedule_id}."
```

- Extensions the page lists: a `reactions` callback for a contextual emoji; `owner={"type": "user"}` in one-on-one DMs (checked with `SlackChannelAddress`) so personal follow-ups stay private.

### Custom (HTTP) webhook channel (>=0.8.0)

The docs renamed this page "Custom (HTTP) channels"; the API is still `channels.http(...)`.

```python
# channels/orders.py  ->  POST https://<deployment-url>/channels/orders/events
import hashlib, hmac, json, os, uuid
from managed_deepagents import HttpChannelParseResult, HttpChannelRequest, channels

NS = uuid.UUID("6f0c9a3e-8f1a-4f5e-9c2b-7d4e1a2b3c4d")

def verify(ctx: HttpChannelRequest) -> bool:        # may be async; False -> 401, raise -> 500
    digest = hmac.new(os.environ["ORDERS_WEBHOOK_SECRET"].encode(), ctx.raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(f"sha256={digest}", ctx.request.headers.get("x-orders-signature", ""))

def parse(ctx: HttpChannelRequest) -> HttpChannelParseResult:
    event = json.loads(ctx.raw_body)
    if event.get("type") != "order.comment":
        return {"type": "ignore"}
    return {"type": "message",
            "message": {"user_id": str(event["actor"]["id"]),
                        "thread_id": str(uuid.uuid5(NS, str(event["order"]["id"]))),  # MUST be a UUID
                        "content": event["comment"]["body"],
                        "target": str(event["order"]["id"])},
            "raw_event": event}

channel = channels.http(provider="orders", verify=verify, parse=parse)  # optional post=, on_error=
```

- `verify` is the only auth on this public route; always check a signature against `raw_body`.
- `provider` namespaces caller IDs for Agent Auth (same provider across channels = same principal).
- Either result shape may include `"response"` (Starlette `Response`), e.g. to answer a verification challenge.
- `post(input: HttpChannelPostInput) -> HttpPostedMessage` (async): `input["type"]` is `"content"` or `"native"`, `input["target"]`; return `{"id": ..., "url"?: ...}`. No reply if the run paused on an interrupt or already delivered its final message. `on_error(error, target)` replaces the default error reply.
- Responses: `202 accepted` (with `deliveryId`) / `202 ignored`; `400` bad payload/shape/message; `401` bad signature; `500` verify raised / runtime not configured / run failed to start. 202 means accepted, not finished.
- Use env vars for channel secrets; `connections.get` needs a run.
- A message to a thread that waits on an interrupt starts nothing (0.10.0; it used to start a new run).
- Reusable adapters: a package can export a factory returning `HttpChannel` (`from managed_deepagents import HttpChannel, channels`; `return channels.http(provider=..., verify=..., parse=..., post=...)`), and a project uses it as `channel = orders_channel()` in `channels/orders.py`. Keep `provider` stable across releases, since it namespaces caller identities.

### Agent-owned interrupts (Slack forms, >=0.8.0)

Your tool posts Block Kit and calls `interrupt()`; the button/modal answer arrives as a `user_prompt_response` event and resumes the run.

```python
from langchain.tools import tool
from langgraph.types import interrupt
from langsmith import uuid7
from managed_deepagents import INTERRUPT_CORRELATION_KEY, ManagedDeepAgentRuntime, connections

@tool(parse_docstring=True)
async def request_approval(amount: str, runtime: ManagedDeepAgentRuntime) -> str:
    """Ask the requester to approve a spend.

    Args:
        amount: The spend, e.g. "$1,200".
    """
    origin = runtime.thread.origin
    if origin is None or origin.channel.provider != "slack":
        return "Approval forms are available only in Slack."
    ch = origin.channel
    cid = str(uuid7())
    if ch.event is not None and ch.event["type"] == "message":   # tool re-runs on resume: post only in the run the message started
        token = await connections.get("mda/slack-bot-token", {"type": "agent"})
        ...  # chat.postMessage into raw_event thread; button value = json.dumps({INTERRUPT_CORRELATION_KEY: cid})
    response = interrupt({INTERRUPT_CORRELATION_KEY: cid, "amount": amount})
    return f"The requester chose {response['action']} for {amount}."
```

- Response fields: `provider`, `action` (button `action_id` / modal `callback_id`), `value`, `correlation_id` (`INTERRUPT_CORRELATION_KEY == "mda_correlation_id"`).
- Matching: one parked + no id -> resumes it; id matches exactly one -> resumes it; several parked + no id, or id matches none/several -> nothing runs; none parked -> fresh run, answer only on `runtime.thread.origin.channel.event`.
- Modal: button `action_id` starting `mda_modal::` with the full view JSON as `value` (<=2000 chars); platform sets `callback_id` and `private_metadata` (setting it yourself blocks the modal). Modals never carry a correlation id.
- Failure modes: dismissed modal leaves interrupt parked forever; replying in thread abandons the checkpoint; two people press the same button: the first press resumes the interrupt, the second starts a fresh turn, and nothing deduplicates them.
- The built-in Slack channel `post` is text-only; use the Web API for blocks. Studio shows the raw interrupt value.

## Identity (`identity.py`)

`mda init` scaffolds the API-key default. `define_identity` takes only `auth=` (scope/credentials/connect were removed in 0.5.0).

| Mode | Declaration | Client sends | Per-user private threads |
| - | - | - | - |
| LangSmith API key (default) | `define_identity(auth=auth.langsmith_api_key())` | `x-api-key` | No (service principal) |
| Supabase | `define_identity(auth=auth.supabase(project_ref="..."))` (or `url=`) | `Authorization: Bearer <access_token>` | Yes |
| Another JWT provider (Auth0, Okta, Clerk, Entra ID) | `define_identity(auth={"issuer": ..., "audience": ..., "discover": True, "claims": {"user": "sub"}})` | `Authorization: Bearer <access_token>` | Yes |
| Your backend | `define_identity(auth="backend")` + `MDA_INGRESS_SECRET` in `.env` | `x-mda-ingress-secret` + `x-mda-user-id` | Yes |

```python
from managed_deepagents import auth, define_identity
identity = define_identity(auth=auth.supabase(project_ref="your-project-ref"))
```

- JWT provider: `issuer` must match `iss`, `audience` must match `aud`; `discover: True` reads `/.well-known/openid-configuration`, otherwise drop it and set `jwks` to the key URL; `claims.user` names the user-ID claim (threads and stored credentials key on it), `claims.groups` and `claims.email` are optional. Tools read verified claims from `principal.claims`.
- No custom LangGraph auth handler is accepted. To scope by organization, pick the user ID: the org ID if the org should share threads and credentials, or the person's ID and check the org in your backend or from `principal.claims`.
- No `identity.py` = no managed auth (`mda dev` shows `Identity none`).
- Backend mode: deploy preflight fails if `MDA_INGRESS_SECRET` is missing; any secret holder can act as any user, so never ship it to clients. Keep `x-mda-user-id` stable.
- Workspace members with LangSmith API access can read/search every thread regardless of mode; privacy is against end users only.
- Adding Supabase to an existing deployment does not back-fill owner metadata on old threads.
- Errors: 401 missing/invalid credential; 403 cross-user thread access.
- 0.11.0 (changelog only): "Scope a trusted backend's threads to a tenant"; the identity page does not describe it.
- Only persons get user memory ([[memory]]) and user-owned connections. Service API keys are services; since 0.10.2 a personal access token through `auth.langsmith_api_key()` resolves to that person.
- Channel senders (0.10.0 changelog): a Slack user runs as their Agent Auth principal; a GitHub user as theirs for `(github, github.com, <id>)` and a Linear user for `(linear, linear.app, <id>)`. Bots and apps run as the channel. Experimental `resolveUser` (on the identity declaration or one channel) maps a sender to one of your users. User memory a GitHub sender kept under `github:<id>` is not carried over.

## Schedules (`schedules/<name>.py`)

```python
from managed_deepagents import define_schedule

schedule = define_schedule(
    cron="0 8 * * 1-5",                    # 5-field only; UTC if no timezone
    timezone="America/Los_Angeles",
    prompt="Write the daily digest.",      # exactly one of prompt= / input=
    # input={"messages": [{"role": "user", "content": "..."}]},
    # thread={"mode": "persistent"},    # >=0.10.2; or add "id": "<uuid>"
    # deliver_to={"channel": "slack", "to": {"type": "provider_conversation", "conversation_id": "C0123456789"}},
)
```

- Values must be static literals or top-level literal constants: no env reads, function calls, `**kwargs`.
- Default threads are ephemeral (new thread, deleted after run). Persistent mode (>=0.10.2; the 2026-11-18 schedules page now agrees with the 0.10.2 changelog): `thread={"mode": "persistent"}` with no `id` makes `mda deploy` create a thread keyed on the agent and schedule names, so renaming the schedule file starts a new thread. An explicit `id` must be a UUID (checked at compile time); deploy creates that thread if missing and refuses one another caller owns. Before 0.10.2 the `id` had to be the UUID of an existing thread.
- Provisioned as LangSmith crons only after `DEPLOYED`; each deploy deletes the crons that earlier `schedules/` files created and recreates them from current files (runtime schedules are untouched). `--no-wait` skips this.
- `mda dev` (>=0.9.3) creates a local cron for each schedule and recreates them when `schedules/` changes; pass `--no-schedules` while iterating. Before 0.9.3 schedules were listed in the banner but never fired locally.
- Errors: `Schedule limit reached`, `must export a named schedule declaration`, `must define exactly one of prompt or input`, `cron must be a standard 5-field expression`, `schedule is not static`, `schedule '<name>' persistent thread id must be a UUID` (before 0.10.2: `Invalid thread ID: must be a UUID (HTTP 422)` from Agent Server).

### Runtime schedules (>=0.9.0)

`runtime.schedules` (on the runtime tools and middleware receive) creates schedules while the agent runs, acting for the current caller. The agent reaches it only through tools you write.

```python
from langchain.tools import tool
from managed_deepagents import ManagedDeepAgentRuntime

@tool
async def remind_me(prompt: str, cron: str, runtime: ManagedDeepAgentRuntime, timezone: str = "UTC") -> str:
    """Run a prompt for the current user on a cron schedule."""
    item = await runtime.schedules.create(owner={"type": "user"}, cron=cron, timezone=timezone, prompt=prompt)
    return f"Created schedule {item['id']}."
```

- `owner`: `{"type": "user"}` (the authenticated person, runs as them) or `{"type": "agent"}` (runs as the agent's service identity).
- Exactly one of `cron` (5-field, with optional `timezone`) or `at` (timezone-aware datetime or ISO 8601 with offset; rounded up to the minute; 1 minute to 365 days ahead). Exactly one of `prompt` or `input`. Also `new_thread` (default `True` for `cron`, `False` for `at`), `paused`, `metadata` (`mda_` keys reserved).
- `key` (>=0.11): a stable key that identifies a schedule once per agent and owner across threads. A repeated create with the same key raises `ScheduleExistsError` unless `if_exists="do_nothing"` (default `"raise"`; requires `key`). With `"do_nothing"` the existing schedule is returned unchanged when both calls target the same thread or both start new threads; otherwise it still raises.
- Created during a channel run, the schedule inherits that channel and posts each answer there. Scheduled runs can't create more schedules (0.9.0 changelog).
- Changelog only (not in the fetched schedules page): `run_as=participant` runs a schedule as another participant of the thread (0.10.0, experimental); authenticated users can create crons that run as themselves, API-key callers can create and update untagged crons, and local `mda dev` callers can manage API crons (0.10.3); agent-owned schedules call Tool Gateway as the agent (0.10.4).
- `list`, `get`, `update` (`cron`, `at`, `timezone`, `prompt`, `input`, `paused`, `metadata`), `delete`, each with `owner=`. Channel and thread choice are fixed at creation. `list` returns a page (`page["items"]`), hides expired one-time schedules unless `include_expired=True`, and filters server-side to one thread with `thread_id=` (>=0.11). For the agent owner, `list` and `get` also return the schedules in `schedules/`. A missing ID raises `ScheduleNotFoundError` (used in the watch-mode and playbooks examples).
- The quickstart's three tools are the minimal set: `schedule` (`runtime.schedules.create(owner={"type": "user"}, cron=cron, timezone=tz, prompt=task)`), `list_schedules` (`runtime.schedules.list(owner=...)`) and `cancel_schedule` (`runtime.schedules.delete(schedule_id, owner=...)`).
- Limit: 20 per owner per agent, paused ones included (expired one-time schedules and files in `schedules/` do not count); override with `MDA_MAX_AGENT_SCHEDULES` / `MDA_MAX_USER_SCHEDULES` (>=0.9.3).

### Heartbeats pattern: one recurring check-in per person (needs >=0.11)

Instead of a schedule per task, each person gets one recurring user-owned schedule. It runs as that person (their memory and tool connections) and stays silent unless there is something to say. Middleware creates it the first time the person sends the agent a Slack DM.

```python
# middleware/heartbeat.py
from langchain.agents.middleware import AgentMiddleware, AgentState
from langgraph.runtime import Runtime
from managed_deepagents import ManagedRuntime, SlackChannelAddress

HEARTBEAT_PROMPT = (
    "Hourly heartbeat: inspect pending work in /memories/user/ and check "
    "connected tools for changes. Report meaningful progress, completion, or "
    "a blocker. Otherwise reply exactly [quiet]."
)


class HeartbeatMiddleware(AgentMiddleware):
    def __init__(self, prompt: str = HEARTBEAT_PROMPT, cron: str = "0 * * * *") -> None:
        super().__init__()
        self.prompt = prompt
        self.cron = cron

    async def abefore_agent(
        self, state: AgentState, runtime: Runtime
    ) -> None:
        if not isinstance(runtime, ManagedRuntime):
            return None
        principal = runtime.server_info.principal if runtime.server_info else None
        origin = runtime.thread.origin
        address = origin.channel.address if origin else None
        event = origin.channel.event if origin else None
        if (
            principal is None
            or principal.kind != "person"
            or not isinstance(address, SlackChannelAddress)
            or not address.conversation_id.startswith("D")
            or event is None
            or event["type"] != "message"
        ):
            return None
        await runtime.schedules.create(
            owner={"type": "user"},
            cron=self.cron,
            timezone="UTC",
            new_thread=True,
            prompt=self.prompt,
            key="heartbeat",
            if_exists="do_nothing",
        )
        return None
```

- `event["type"] == "message"` skips scheduled runs and interrupt resumes. A `conversation_id` that starts with `"D"` is a one-on-one DM; this skips shared channels and group DMs.
- `key` with `if_exists="do_nothing"` makes the create idempotent.
- Also declare `channels.slack(name="Heartbeat Agent", status=False)` so `[quiet]` ticks stay invisible, and `memory = define_memory(user=MemoryLayer())` in `memory.py`.
- Scheduled runs carry no live Slack event, so the default rules deny user memory on them. An agent factory mounts it whenever the thread's channel address is a Slack DM, scheduled runs included:

```python
# agent.py
from managed_deepagents import (
    ManagedServerRuntime,
    MemoryLayer,
    SlackChannelAddress,
    define_deep_agent,
    define_memory,
)

from middleware.heartbeat import HeartbeatMiddleware


def is_slack_dm(runtime: ManagedServerRuntime) -> bool:
    origin = runtime.thread.origin if runtime.thread else None
    address = origin.channel.address if origin else None
    return isinstance(address, SlackChannelAddress) and address.conversation_id.startswith("D")


def agent(runtime: ManagedServerRuntime):
    extra = (
        {"memory": define_memory(user=MemoryLayer())}
        if is_slack_dm(runtime)
        else {}
    )
    return define_deep_agent(
        name="heartbeat-agent",
        model="openai:gpt-6.1-sol",
        middleware=[HeartbeatMiddleware()],
        **extra,
    )
```

- Leaving `memory` out elsewhere keeps the default rules (shared channels denied; verified Studio sessions still get user memory). Factory definitions do not auto-install provider packages: `uv add langchain-openai`.
- `instructions.md`: on a tick, post a short DM only for meaningful progress, a completion or a blocker; otherwise reply exactly `[quiet]`.
- Cost: each tick is a model run, so an hourly heartbeat is 24 runs a day per person who has sent a DM, even when quiet. Lower the cron frequency or create it only when the person opts in.
- The same middleware shape provisions dreaming ([[managed-capabilities]]); the docs suggest one shared middleware for both.

### Goals pattern: goal files in user memory, advanced by the heartbeat (needs >=0.11)

The goals page was rewritten. The agent no longer creates a schedule per goal: the `check_progress` and `stop_checking` tools are gone. Now:

| Piece | Where | Purpose |
| - | - | - |
| Goal files | `/memories/user/goals/<slug>.md` | Written by the agent at runtime: status, desired outcome, current state, next step, optional `next_check` |
| Goals skill | `skills/goals/SKILL.md` | The goal schema, the heartbeat check procedure, quiet-by-default replies, approval rules |
| Enforcement loop | The heartbeat above | One hourly heartbeat per person inspects active goal files and advances them |

- Goal file (from the skill): frontmatter `status` (`active`, `paused`, `completed`, `abandoned`), `created`, `updated`, optional `next_check` (ISO 8601 with UTC offset); sections `Desired outcome`, `Context`, `Current state`, `Next step`, `Last heartbeat`. Keep a short pointer to the directory in `/memories/user/AGENTS.md`.
- Each heartbeat (from the skill): list `/memories/user/goals/` (reply `[quiet]` if empty); read `active` goals whose `next_check` is absent or past; verify the real state with tools; advance only within existing authorization and ask before sending, booking or anything irreversible; update the file and mark verified outcomes `completed`; DM only for progress, completion or a blocker.
- `instructions.md`: finish in the current turn when possible; otherwise follow the `goals` skill. In a shared channel personal memory is unavailable, so ask the person to continue in a DM. Never create a polling schedule per goal; pause or complete a goal in its file, do not cancel the heartbeat.
- `agent.py` is the heartbeat factory with a goals prompt: `tools=[{"type": "web_search"}]` and `middleware=[HeartbeatMiddleware(prompt=GOALS_HEARTBEAT_PROMPT)]`, where the prompt says to follow the goals skill, check active goals in `/memories/user/goals/`, update each file, and otherwise reply exactly `[quiet]`.
- Why one heartbeat: it avoids the schedule limit (20 per owner per agent) and keeps goal state in one directory. For recurring work with no finish line use a schedule or a playbook.

### Playbooks pattern: shared skills people adopt on their own schedule (needs >=0.11)

A playbook is a repeatable job defined once as a shared skill. Anyone can run it on request, or adopt it on their own schedule and timezone. Redeploying an updated skill reaches every adopter on their next run without losing their preferences or state.

| Piece | Where | Purpose |
| - | - | - |
| Playbook skill | `skills/<name>/SKILL.md` | How the job runs and its default cadence. Any skill whose `description` starts with `Playbook:` |
| Settings file | `/memories/user/playbooks/<slug>.md` | One person's `preferences` and `state` (YAML frontmatter with `playbook`, `preferences`, `state`) |
| Personal schedule | User-owned runtime schedule | When it runs for that person; tagged with `metadata` |

- A second skill, `skills/playbooks/SKILL.md`, defines the lifecycle. Adopt (after explicit confirmation): write the settings file, call `schedule_playbook` with the skill's default cron or the person's choice, their IANA timezone and the task `"Run the <playbook> playbook with /memories/user/playbooks/<slug>.md."`, and record it under `## Playbooks` in `/memories/user/AGENTS.md`. Change: edit `preferences`; to change timing cancel the schedule and create a new one. Stop: cancel the schedule, keep the settings file. The schedule is the only record of timing; do not copy crons or schedule IDs into memory.
- Adopt, change or stop only in a DM where `/memories/user/` is mounted. Running a playbook once needs no settings file or schedule.
- The schedule tool (`tools/playbooks.py`; the page also has `list_schedules` and `cancel_schedule`):

```python
item = await runtime.schedules.create(
    owner={"type": "user"},
    cron=cron,
    timezone=tz,
    new_thread=True,
    prompt=task,
    key=f"playbook:{playbook}",
    metadata={"kind": "playbook", "playbook": playbook},
)   # raises ScheduleExistsError when that playbook is already scheduled
```

- The tools refuse outside private conversations: allowed when `runtime.thread.origin is None` (a direct conversation) or the address is a Slack one-on-one DM. The factory mounts user memory under the same test, so scheduled playbook runs get it.
- The page's example is a Watchlist playbook (default schedule `0 9,15 * * 1-5`; preferences `question`, `sources`, `needs_them`; state `last_pass`); each watch uses its own slug `watchlist-<slug>`.

## MCP endpoint (`<DEPLOYMENT_API_URL>/mcp`)

Every deployment serves Agent Server's Streamable HTTP MCP endpoint; the agent appears as one tool named after `define_deep_agent(name=...)`. Opposite direction from MCP connectors ([[mcp]]).

```python
from fastmcp.client import Client
from fastmcp.client.transports import StreamableHttpTransport
from langchain.mcp import MCPAdapter

async with MCPAdapter(Client(StreamableHttpTransport(
    "<DEPLOYMENT_API_URL>/mcp",
    headers={"x-api-key": os.environ["LANGSMITH_API_KEY"]},
))) as adapter:
    tools = await adapter.list_tools()   # the docs use fastmcp + MCPAdapter here ([[mcp]])
```

Any MCP client that can send a custom header works the same way: Streamable HTTP transport, the `/mcp` URL, and an `x-api-key` header.

- Auth follows identity mode. Use the API-key default for MCP clients (they cannot mint Supabase tokens). Key must belong to the deployment's workspace. Errors: 401 `missing x-api-key`, 403 `API key is forbidden`, 403 `API key tenant mismatch`.
- A URL-only client falls back to OAuth and reports a misleading Dynamic Client Registration failure; set the header.
- No sessions: separate tool calls share no thread state (use agent memory for cross-call knowledge), but a tool call that pauses for input keeps its own state until the client answers (Agent Server MCP elicitation).
- `mda dev` serves `/mcp` with no auth (unscoped local service principal).

## Gotchas

- Slack HITL supports only approve/reject; edit decisions are unavailable there.
- `mda init --from` (export a Studio or Fleet agent, [[managed]]) writes a new custom Slack app declaration, separate from Fleet's app; shared Fleet Slack, Gmail, Outlook and Teams channels are left out, and schedules are not exported. A paused source Slack channel exports as active, and the original agent keeps answering until you remove its channel. Read `FLEET_EXPORT.md` before the first deploy.
- HTTP `thread_id` must be a UUID (400 otherwise); map external IDs with `uuid.uuid5`.
- Agent-owned interrupt tools re-execute from the top on resume; guard side effects.
- Upgrading to 0.7.0 orphaned in-flight Slack conversations (thread ownership change).
- Supabase is no longer the only validated-token provider: the current identity page adds a generic JWT provider (Auth0, Okta, Clerk, Entra ID). Older notes that auth0/okta were removed in 0.5.0 are stale.
- The HTTP channel docs' `parse` example imports `uuid7` from `langsmith` but calls `uuid.UUID` and `uuid.uuid5` without `import uuid`, so it fails with `NameError`. Import `uuid` as the example above does.

## Sources

- `../sources/docs/langsmith/python/managed-agents-channels.md`
- `../sources/docs/langsmith/python/managed-agents-channels-slack.md`
- `../sources/docs/langsmith/python/managed-agents-channels-http.md`
- `../sources/docs/langsmith/python/managed-agents-agent-owned-interrupts.md`
- `../sources/docs/langsmith/python/managed-agents-identity.md`
- `../sources/docs/langsmith/python/managed-agents-schedules.md`
- `../sources/docs/langsmith/python/managed-agents-mcp-endpoint.md`
- `../sources/docs/langsmith/python/managed-agents-runtime.md`
- `../sources/docs/langsmith/python/managed-agents-watch-mode.md`
- `../sources/docs/langsmith/python/managed-agents-goal-oriented.md`
- `../sources/docs/langsmith/python/managed-agents-heartbeats.md`
- `../sources/docs/langsmith/python/managed-agents-playbooks.md`
- `../sources/docs/langsmith/python/managed-agents-quickstart.md` (schedule tools)
- `../sources/docs/langsmith/python/managed-agents-export-from-fleet.md` (exported channels)
- `../sources/docs/langsmith/python/managed-agents-changelog.md` (0.11.0, 0.11.1)
- `../sources/docs/github/managed-deepagents-CHANGELOG.md`

## See also

- [[index]]
- [[managed]]
- [[managed-project]]
- [[managed-capabilities]]
- [[managed-dev]]
