---
title: Subagents (task tool, SubAgent, CompiledSubAgent)
id: subagents
type: api
status: code
product: sdk
keywords: subagent, sub-agent, sub agent, task tool, SubAgent, CompiledSubAgent, general-purpose subagent, context quarantine, delegate to specialist, fork mode, subagent_type, SubAgentMiddleware, parallel fan-out, model refusal, ModelRefusalError, lc_subagent_tool_call_id, checkpoint_ns, ToolMessage artifact, BackendConsumer, bind_backend
read_when: Read when a subagent can't see parent middleware/memory, when adding a specialist agent, when a task call is rejected, or when a subagent's model refuses.
updated: 2026-12-21
sources_hash: d192296f8312
---

# Subagents (task tool, SubAgent, CompiledSubAgent)

One-line truth: synchronous subagents are child agents that the main agent calls through a single `task(description, subagent_type)` tool. The call blocks until the child finishes, and only the child's final text (or structured JSON) comes back as one `ToolMessage`. Use them for context quarantine, specialist prompts/tools/models, and parallel fan-out (several `task` calls in one turn).

## Quick reference

- `task(description, subagent_type)` blocks; only the child's final text (or structured JSON) returns as one `ToolMessage`.
- Unknown keys such as `prompt`, `name`, `task` are rejected; unknown `subagent_type` returns a string error.
- A `general-purpose` subagent is auto-added unless you pass one with that name or the profile disables it.
- Declarative `SubAgent`: `name`, `description` required; `system_prompt` is optional in code (default `""`), so always write one.
- Omitting `tools` inherits ALL the parent's custom tools; setting `tools=[...]` replaces them.
- Parent `middleware=` (TodoListMiddleware, RubricMiddleware) does NOT reach isolated declarative children, and they get no `task` tool. A `mode="fork"` child does get the parent's `middleware=`, merged with its own by name.
- No child, forks included, sees the parent's `todos`: isolated children have the key excluded, and `todos` is `OmitFromInput` on `TodoListMiddleware`'s state, so a fork's input drops it too.
- Children share the parent `backend`, so files are visible both ways; the child is stateless across calls.
- `CompiledSubAgent(name, description, runnable)` inherits nothing and its state must have `messages`.
- `mode="fork"` (beta, >=0.7.13) inherits parent history; `skills` on a fork raises `ValueError`.
- Subagent HITL interrupts need a checkpointer on the parent.
- A child's model refusal comes back as a short refusal notice string, not an error (since 0.7.33).
- The `task` `ToolMessage` carries `artifact={"checkpoint_ns": ...}` naming where the child saved its checkpoints (since 0.7.36). The model never sees it.
- A fork's own `system_prompt` goes into its task message, not its system prompt (since 0.7.35).

## Mental model

- `create_deep_agent(subagents=[...])` sorts the specs into three kinds:
  - dict with `graph_id` → `AsyncSubAgent`, which goes to `AsyncSubAgentMiddleware` ([[async-subagents]])
  - dict with `runnable` → `CompiledSubAgent`, used as-is
  - anything else → declarative `SubAgent`, compiled with `create_agent`
- `SubAgentMiddleware` exposes **one** `task` tool. The tool description lists every sync subagent as `- {name}: {description}`. That listing is the only way the model learns which subagents exist.
- A `general-purpose` subagent is auto-added (inserted first) unless you pass one with that name or the harness profile disables it.
- There is no `task` tool (and no `SubAgentMiddleware`) only when there are zero sync subagents: none passed **and** GP disabled.
- An isolated child receives `[HumanMessage(description)]` plus the parent's non-excluded state keys. It never sees the parent's messages.

## The `task` tool (exact schema)

```python
class TaskToolSchema(BaseModel):
    description: str      # full instructions + expected output format
    subagent_type: str    # must be a listed subagent name
```

- Unknown keys are **rejected** with a validation error: "Unexpected argument 'prompt'; put all instructions for the subagent in `description`." This stops models from hiding the real instructions under an invented key.
- An unknown `subagent_type` returns a string error that lists the allowed types. It does not raise.
- The tool has both a sync and an async implementation (`task` / `atask`). The child runs with config `{"configurable": {"ls_agent_type": "subagent"}, "metadata": {"lc_subagent_tool_call_id": <task call id>}}`. The metadata key is new in 0.7.33: checkpointers copy config metadata into each checkpoint, so a subagent's stored checkpoints name the `task` call that ran them. The parent's callbacks, tags, configurable and metadata propagate through LangGraph config merging.
- How the child runs (since 0.7.36, `_run_subagent` / `_arun_subagent`): a compiled graph (a `Pregel`, or a `RunnableBinding` around one, such as every `create_agent` / `create_deep_agent` result) is **streamed** with `stream_mode=["values", "checkpoints"]` and `output_keys=graph.output_channels`; the last `values` chunk is the result. Any other runnable is still `invoke`d / `ainvoke`d.
- The checkpoint namespace (since 0.7.36): the first `checkpoints` event gives the namespace the child saved under, and the `task` `ToolMessage` gets `artifact={"checkpoint_ns": "<ns>"}`, so a client can load the child's history from the checkpointer. The model never sees `artifact`. No checkpoint event (no checkpointer) means `artifact` is `None`. A non-graph runnable gets the `task` call's own namespace as a guess. Known limit (code comment): a `.with_retry()` subagent is invoked, not streamed, so after a retry the recorded namespace is the failed run's; retry `task` with `ToolRetryMiddleware` instead. Probe on 0.7.39 on 2026-11-18 (fake model, `InMemorySaver`): the `task` result had `artifact={'checkpoint_ns': 'tools:<uuid>'}`; with no checkpointer it was `None`.
- Result extraction (`_return_command_with_state_update`):
  1. If the child state has a non-None `structured_response`, it is JSON-serialized (`model_dump_json`, `dataclasses.asdict`, or `json.dumps`).
  2. Otherwise, if the child's last message holds a `refusal` content block, the content is the refusal notice (see Model refusals below; since 0.7.33).
  3. Otherwise the content is the text of the **last `AIMessage` with non-empty text**. It walks backwards, which skips Anthropic's trailing empty `end_turn` messages.
  4. Other child state keys flow back as a `Command(update=...)`, **except** `messages`, `todos`, `structured_response`, `skills_metadata`, `pinned_skills`, `_skill_tools_disclosed`, `rubric`, the fork marker, and private (`PrivateStateAttr`) keys. A key the child returns exactly as it received it is also dropped (`_is_unchanged`, seen in 0.7.39), so an untouched key without a reducer no longer conflicts across parallel `task` calls and an additive reducer doesn't add the inherited value twice.
  5. A key the children really change, in parallel `task` calls, still needs a reducer in your `state_schema`, or the step fails with `InvalidUpdateError`.
- A `CompiledSubAgent` whose output lacks a `messages` key raises `ValueError`.

### Model refusals (since 0.7.33)

- `create_deep_agent` appends LangChain's `ModelRefusalMiddleware` to the main agent's tail (after `UnsupportedContentMiddleware`), to every declarative child and to GP. It raises `ModelRefusalError` when a model response has a `refusal` content block, so a refusal no longer ends a run as if it succeeded. Because it sits after your `middleware=`, a `ModelFallbackMiddleware` you pass catches the refusal first ([[fault-tolerance]]).
- `task`/`atask` catch `ModelRefusalError`, and a `StructuredOutputValidationError` whose AI message holds a refusal, and return a plain string instead of a `Command`:

```txt
The subagent stopped because a model refused the request. Category: <category>. Explanation: "<text>" Retrying the same request is unlikely to succeed; rephrase it or continue without it.
```

- `Category:` appears only when the refusal block has `extras["category"]` (the docs say Anthropic sets it); `Explanation:` only when the block has `refusal` text. Other errors still raise.
- When the child raises, none of its state changes reach the parent (the tool returns a string, not a state update).
- Async subagents report the same notice in `check_async_task` and notifications ([[async-subagents]]).

## Declarative `SubAgent` (TypedDict, `from deepagents import SubAgent`)

| key | req | default when omitted (via `create_deep_agent`) |
| - | - | - |
| `name` | yes | must be unique across sync subagents (`ValueError` on a duplicate) |
| `description` | yes | shown in the `task` tool description |
| `system_prompt` | no | `""` plus profile overlays. **Does not inherit the parent's prompt** |
| `tools` | no | **inherits the parent's `tools=`**. If you set it, it replaces them entirely (`[]` means no custom tools) |
| `model` | no | the parent's model. Accepts a `"provider:model"` string or a `BaseChatModel` |
| `middleware` | no | merged into the default child stack by `.name` (see below) |
| `interrupt_on` | no | inherits the top-level `interrupt_on`. If set, it overrides |
| `skills` | no | none for an isolated child (unless the spec's own `middleware` holds a `SkillsMiddleware`). GP and `mode="fork"` children inherit the parent's `skills`; a fork may not set its own |
| `permissions` | no | inherits the parent's `permissions`. If set, it **replaces** them |
| `response_format` | no | none. Accepts a Pydantic model, dataclass, TypedDict, JSON-schema dict, `ToolStrategy`, `ProviderStrategy` or `AutoStrategy` |
| `mode` | no | `"isolated"`. Can be `"fork"` (beta, >=0.7.13). Any other value raises `ValueError`. The old name `"handoff"` was renamed to `"isolated"` in 0.7.13 (changelog) and is rejected in 0.7.40 |

The default child middleware stack (for `create_deep_agent`) is built in `graph.py`:
`FilesystemMiddleware(backend, permissions)` → `SummarizationMiddleware` → `PatchToolCallsMiddleware` → *spec `middleware` (new names)* → profile `extra_middleware` → `SkillsMiddleware` (only if the spec has `skills`) → prompt caching → `MemoryMiddleware` (forks only, if `memory`) → `ModelRefusalMiddleware` (since 0.7.33) → `_ToolExclusionMiddleware` (if the profile excludes tools) → `HumanInTheLoopMiddleware` (if `interrupt_on`) → `UnsupportedContentMiddleware`. (Order seen in 0.7.39 `graph.py`; captured again on 0.7.54, see [[middleware]], where a fork also shows `_ForkTaskToolMiddleware` and the parent's `AsyncSubAgentMiddleware`.)
- Spec `middleware` entries whose `.name` matches a default **replace it in place**. For example, `FilesystemMiddleware(backend=..., tools=["read_file","ls"])` restricts the child's file tools. New entries land after the core entries and before the profile, Skills, caching and memory tail.
- Since 0.7.36, any middleware in the spec's `middleware` (and, for a fork, the inherited parent `middleware=`) that has a `bind_backend` method (the `BackendConsumer` protocol, `from deepagents.backends import BackendConsumer`) gets `bind_backend(backend)` with the parent's backend before the child is built (`_bind_backend` in `graph.py`). See [[middleware]].
- An isolated child **does not inherit** the parent's `middleware=`. That includes `TodoListMiddleware` ([[planning]]) and `RubricMiddleware`. A fork does (see Forked subagents).
- The child gets **no** `SubAgentMiddleware`. An isolated declarative child therefore has no `task` tool and cannot delegate further.
- The child **does** share the parent's `backend`, so its files are visible to the parent ([[filesystem-tools]]). It is compiled with the parent's `state_schema` as well.

```python
from deepagents import create_deep_agent
from pydantic import BaseModel

class Findings(BaseModel):
    summary: str
    confidence: float

researcher = {
    "name": "researcher",
    "description": "In-depth web research needing many searches; returns findings.",
    "system_prompt": "Research thoroughly. Return <300 words. No raw tool output.",
    "tools": [internet_search],
    "model": "openai:gpt-5.5",
    "response_format": Findings,   # parent gets '{"summary": ..., "confidence": ...}'
}
agent = create_deep_agent(model="anthropic:claude-sonnet-5", subagents=[researcher])
```

## `CompiledSubAgent` (`from deepagents import CompiledSubAgent`)

```python
from langchain.agents import create_agent
from deepagents import CompiledSubAgent

analyzer = CompiledSubAgent(
    name="data-analyzer",
    description="Complex data analysis",
    runnable=create_agent("openai:gpt-5.5", tools=[...], system_prompt="..."),
    # mode="fork"  # optional: receive parent history; keeps its own prompt
)
```

- Fields: `name`, `description`, `runnable`, and optionally `mode`. The runnable's state **must** have `messages`.
- Used as-is. It does **not** inherit `tools`, `model`, `middleware`, `interrupt_on`, `permissions`, `skills` or `state_schema`, so configure HITL inside the graph yourself.
- It gets `run_name` / `lc_agent_name` metadata set to its `name`.
- To return structured output, set `response_format` on `create_agent`, or have a custom graph write `structured_response`.

## General-purpose subagent

- `name="general-purpose"`. The description says it has "access to all tools as the main agent". The prompt is `DEFAULT_SUBAGENT_PROMPT` plus profile overlays, and it tells the child that only its final message reaches the caller.
- It uses the parent's `model`, `tools`, `permissions`, `interrupt_on` and `skills` (forks also inherit skills; isolated declarative children do not). It gets its own Filesystem, Summarization and PatchToolCalls middleware.
- From the parent's `middleware=`, it inherits only instances whose `.name` overrides a default GP slot.
- To **replace** it, pass a spec named `"general-purpose"`. Yours fully replaces the default, with no merge.
- To **rename or re-prompt** it, or **disable** it: `HarnessProfile(general_purpose_subagent=GeneralPurposeSubagentProfile(enabled=False | description=... | system_prompt=...))` registered via `register_harness_profile("provider:model", ...)` ([[customization]]).
- Listing `SubAgentMiddleware` in `excluded_middleware` raises `ValueError`, because it is required scaffolding. Disable GP instead.

## Forked subagents (`mode="fork"`, beta)

What each kind of declarative child gets (0.7.54, `graph.py` and `middleware/subagents.py`):

| | isolated (default) | `mode="fork"` |
| - | - | - |
| messages | one `HumanMessage(description)` | the parent's effective history, then a task message |
| system prompt | its own `system_prompt` plus profile overlays; with neither, no system message at all since 0.7.52 (`spec.get("system_prompt") or None`) | the parent's system prompt, byte-identical; its own `system_prompt` goes into the task message |
| `skills` | none unless its spec sets `skills` | the parent's `skills`; setting `skills` raises `ValueError` |
| parent `middleware=` | not inherited | merged by `.name` with the spec's `middleware` (spec entry wins) |
| `MemoryMiddleware` | none | added when the parent has `memory=` |
| parent state | non-excluded, non-private keys | full state, private keys included, minus the keys listed below |
| parent `todos` | no | no (`OmitFromInput`) |
| parent's async subagent tools | no | yes since 0.7.54, so the tool list matches the parent's; but it cannot start, check, update or cancel tasks (below) |
| parent `response_format` | no | no: only the spec's own `response_format` |

- The child receives the parent's **effective** history, meaning the summarization event is applied ([[summarization]]). The trailing AIMessage that holds the `task` call is dropped, and a `HumanMessage` is appended containing a continuation preamble, then the fork's own `system_prompt` if it has one, then the `description` (`f"{preamble}{instructions}\n\n{description}"` in `_fork_messages`).
- A declarative fork inherits the full parent state, including private keys, except `structured_response`, the summarization event/session id, `rubric`, `pinned_skills`, `_skill_tools_disclosed` and, since 0.7.54, `async_tasks` (the rubric grades the parent's goal, pending pins and disclosed skill tools belong to the parent). It also mirrors the parent's system prompt and prompt-producing middleware (Skills with the parent's `skills`, Memory, and the parent `middleware=`), which is good for prompt-cache reuse.
- A fork inherits the parent's `tools=` unless it sets `tools`, which replaces them. Its spec `middleware` replaces inherited entries with the same `.name` and adds the rest. Middleware that rewrites the inherited system-prompt prefix or changes tool definitions shortens the shared cache prefix.
- Since 0.7.35 a declarative fork keeps the parent's system prompt **byte-identical**, so it reuses the parent's cached prefix. Its own `system_prompt` is moved to a private spec key (`_FORK_INSTRUCTIONS_KEY`) and delivered in the task message after the inherited history. Probe on 0.7.39 on 2026-11-18: `_fork_messages([...], None, "DESC", instructions="INSTR")` ends the task message with `"...Your actual task is below.]\n\nINSTR\n\nDESC"`. On 0.7.34 it was appended to the system prompt, which broke the cache. Since the 2026-11-25 fetch the docs agree everywhere: the field table, the fork section and the comparison table say an optional `system_prompt` "is delivered with the task message to preserve cache reuse", and a note says this needs `deepagents>=0.7.35`. `skills` on a fork raises `ValueError`.
- A fork does not inherit the parent's `response_format`. The fork's spec is built from `**spec` plus model, tools, middleware and prompt, with no parent `response_format` (`../sources/package/deepagents/graph.py:899-904`), and the child agent gets the per-call or spec format only (`selected_response_format`, `../sources/package/deepagents/middleware/subagents.py:671`). This was already so before 0.7.42; the 0.7.42 docstrings now say it (`graph.py:488-492`, `middleware/subagents.py:232-235`). If the fork should also return structured data, set the same format on its spec: the result then comes back as JSON instead of the final message, and the request is closer to the parent's for prompt caching (a cache hit is not guaranteed). The docs do not mention this.
- The fork *does* carry a `task` tool (so tool lists match the parent's for caching), but any call returns the refusal "You are a subagent and cannot delegate to another subagent...".
- Async subagents and forks (0.7.54): when the parent has `AsyncSubAgent` specs, the fork gets the same `AsyncSubAgentMiddleware` instance, so its tools match the parent's and the cached prefix is reused (before 0.7.54 the fork lacked those tools, which changed the tool list). The tools do nothing useful inside a fork: `start_async_task` returns the same "cannot delegate" refusal, the parent's `async_tasks` are not copied into the fork, and any `async_tasks` the fork returns are not merged back. Probe on 0.7.54 (2026-12-21): inside a fork, `check_async_task("abc")` returned "No tracked task found for task_id: 'abc'. Tasks started before this fork belong to the agent that started you; you can't check, update, or cancel them from here." A fork spec that lists its own `AsyncSubAgentMiddleware` in `middleware` raises `ValueError` ("cannot set its own `AsyncSubAgentMiddleware` under mode='fork'"); listing the instance the parent also passes is allowed ([[async-subagents]]).
- The `task` listing appends "(inherits your full conversation and system prompt — no need to restate context here)" to fork entries.
- A compiled fork gets the parent's messages but keeps its own prompt, and it gets only the non-private state.

## Context, state and tracing

- Runtime `context=` (with `context_schema`) propagates to every subagent's tools unchanged. For per-subagent settings, use namespaced fields.
- Every run carries `metadata["lc_agent_name"] = <subagent name>`, and the subagent tracing context sets `ls_agent_type="subagent"`. Inside a shared tool, branch on `runtime.config["metadata"]["lc_agent_name"]`.
- Streaming: pass `subgraphs=True` to `agent.stream(...)`. With `stream_mode="messages"` each token's metadata names its agent in `lc_agent_name` and, for a subagent, the `task` call in `lc_subagent_tool_call_id`. `lc_agent_name` does not set the `name` of the subagent's `AIMessage`s; for a `CompiledSubAgent` pass the same `name=` to `create_agent` if you want both (docs of 2026-12-21). `stream_events(version="v3")` with `stream.subagents` is deprecated ([[streaming]]).
- `SubAgentMiddleware.subagent_names` (a frozenset) is public so streamers can discover the names.

## Using `SubAgentMiddleware` directly (without `create_deep_agent`)

```python
from deepagents.middleware import SubAgentMiddleware
SubAgentMiddleware(
    backend=backend,
    subagents=[{"name": "x", "description": "...", "system_prompt": "...",
                "model": "openai:gpt-5.5", "tools": []}],
    system_prompt=None,        # default: no prose injected (0.7)
    task_description=None,     # custom template; include {available_agents}
)
```

In this path each raw `SubAgent` **must** specify `model` and `tools` (`create_sub_agent` raises otherwise). No default child middleware is added apart from HITL (if `interrupt_on`) and `UnsupportedContentMiddleware`.

## Gotchas

- Docs call `system_prompt` "Required" for isolated subagents. In code it is optional and defaults to `""` (no instructions), so always write one.
- Omitting `tools` gives the child **all of the parent's custom tools**, not none. Set `tools=[...]` to scope it down.
- The docs' GP example shows `task(name="general-purpose", task="...")`. Those are **not** the real args, and they would be rejected. The real args are `description` and `subagent_type`.
- The docs' comparison table says forks "cannot use `task`". In code the tool is present but refuses at call time.
- Since 0.7.35 a fork's own `system_prompt` rides in the task message and its system prompt is unchanged (the docs say so too since 2026-11-25). Middleware that reads the fork's instructions from `request.system_message` will not find them there.
- The child's report is not shown to the user, so the parent must relay it. The child is stateless across calls: each `task` is a fresh run.
- Parent `middleware=` (for example `TodoListMiddleware`, `RubricMiddleware` or custom logging) does not reach declarative isolated children, GP excepted for slot overrides. Forks get all of it, merged by name.
- The parent's `rubric` is not passed to children, so a child running its own `RubricMiddleware` is not graded against the parent's whole goal (changelog 0.7.24: "Preserve the parent rubric during parallel subagent calls"; seen in 0.7.39).
- Custom `state_schema` fields are written back to the parent. If parallel `task` calls may change the same field, give it a reducer, or the step fails with `InvalidUpdateError`.
- Subagent HITL interrupts need a checkpointer on the **parent** ([[human-in-the-loop]]).
- Dynamic `response_format` per call (used by interpreter `task()` with `responseSchema`) works only on declarative specs. A compiled one raises `ValueError` ([[dynamic-subagents]]).

## Sources

- `../sources/docs/oss/python/deepagents/subagents.md`
- `../sources/docs/oss/python/deepagents/overview.md`
- `../sources/docs/oss/python/deepagents/profiles.md`
- `../sources/package/deepagents/middleware/subagents.py`
- `../sources/package/deepagents/graph.py`
- `../sources/package/deepagents/profiles/harness/harness_profiles.py`
- `../sources/package/deepagents/__init__.py`

## See also

- [[index]]
- [[create-deep-agent]]
- [[middleware]]
- [[customization]]
- [[models]]
- [[tools]]
- [[context-engineering]]
- [[dynamic-subagents]]
- [[async-subagents]]
- [[human-in-the-loop]]
- [[permissions]]
- [[skills]]
- [[memory]]
- [[planning]]
- [[summarization]]
- [[filesystem-tools]]
- [[streaming]]
