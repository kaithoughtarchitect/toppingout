---
title: Streaming (stream modes, subgraphs, the deprecated event streaming)
id: streaming
type: how-to
status: sourced
product: sdk
keywords: streaming, stream, stream_mode, subgraphs=True, version v2, StreamPart, chunk type ns data, tools stream mode, tool-started, tool-error, lc_agent_name, lc_subagent_tool_call_id, stream_events deprecated, astream_events, version v3, stream.subagents, stream.messages, migrate event streaming, subagent events, token streaming, custom stream, get_stream_writer, updates mode, progress events, checkpoint_ns, ToolMessage artifact
read_when: Read when streaming agent output or tokens, seeing no subagent events, or moving off stream_events v3.
updated: 2026-12-21
sources_hash: cc05a73a9dec
---

# Streaming (stream modes, subgraphs, the deprecated event streaming)

One-line truth: a deep agent is a compiled LangGraph graph, so you stream it with `agent.stream(..., stream_mode=..., subgraphs=True)`; subagent (`task`) runs are subgraphs identified by a `("tools:<id>", ...)` namespace. Pass `version="v2"` for one dict per chunk. The typed projection API `agent.stream_events(input, version="v3")` with `stream.subagents` is **deprecated** (the docs of 2026-12-21, and a `LangGraphDeprecatedSinceV13` warning on langgraph 1.3.5): write new code with `stream()`, and move old code with the table under "Event streaming" below.

## Two APIs

| API | Use | Notes |
| - | - | - |
| `agent.stream` / `astream` with `stream_mode` + `subgraphs=True` (+ `version="v2"`) | every new application | branch on `chunk["type"]` and `chunk["ns"]` yourself |
| `agent.stream_events(input, version="v3")` / `await agent.astream_events(...)` | "event streaming" (introduced with Deep Agents v0.6). **Deprecated**; a future release removes it | typed projections: `.messages`, `.tool_calls`, `.values`, `.subagents`, `.subgraphs`, `.output` |

Neither is implemented inside the `deepagents` package; both come from LangGraph/LangChain. Deep Agents' contribution (verified in code): each subagent runnable is compiled with `name=spec["name"]` (declarative) or `.with_config({"metadata": {"lc_agent_name": name}, "run_name": name})` (compiled), and the top-level graph gets `metadata.lc_agent_name=name` and `recursion_limit=9_999`. That metadata is what lets projections label subagents by their `subagent_type`. Since 0.7.36 `task` runs a compiled subagent graph with its own `stream(..., stream_mode=["values", "checkpoints"])` instead of `invoke`, to learn its checkpoint namespace (`_run_subagent` in `middleware/subagents.py`). That inner call does not change what your outer stream shows: probe on 0.7.39 / langgraph 1.2.22 on 2026-11-18 (fake model, `stream_mode="updates", subgraphs=True, version="v2"`) still gave the child's `model` update under `("tools:<id>",)`, and so did a re-run on 0.7.54 / langgraph 1.3.5 on 2026-12-21.

## Stream modes + subgraphs

```python
for namespace, data in agent.stream(
    {"messages": [{"role": "user", "content": "Research quantum computing"}]},
    stream_mode="updates",
    subgraphs=True,            # without this you see no subagent events
):
    source = "main" if not namespace else namespace[0]
    print(source, data)
```

Namespaces:

| Namespace | Source |
| - | - |
| `()` | main agent |
| `("tools:<task_id>",)` | subagent started by a `task` call. `<task_id>` is the id of the `tools` node task that ran the tool, not the tool call id (the docs of 2026-12-21 now say so too) |
| `("tools:<task_id>", "model:<id>")` | node inside that subagent |

Detect subagent: `any(s.startswith("tools:") for s in namespace)`.

Every example in the docs of 2026-12-21 passes `version="v2"`, which yields one dict per chunk instead of a tuple: `chunk["type"]` (the mode), `chunk["ns"]` (the namespace) and `chunk["data"]`. Checked on langgraph 1.2.16, on 1.2.22 (2026-11-19) and on 1.3.5 with 0.7.54 (2026-12-21, subagent chunk `ns` = `('tools:<uuid>',)`, parent `ns` = `()`): `stream(..., stream_mode="updates", subgraphs=True, version="v2")` gives keys `data`, `ns`, `type`. Without `version="v2"` you get the tuples in the table below.

```python
for chunk in agent.stream(inp, stream_mode="updates", subgraphs=True, version="v2"):
    if chunk["type"] == "updates":
        print("subagent" if chunk["ns"] else "main", chunk["data"])
```

Chunk shapes without `version="v2"`:

| `subgraphs` | single mode | multiple modes |
| - | - | - |
| `True` | `(namespace, data)` | `(namespace, mode, data)` |
| `False` | `data` | `(mode, data)` |

Modes:

- `"updates"`: `{node_name: state_delta}` per step. Subagent completion = main-agent `"tools"` node emitting a `ToolMessage` (for `task`, `msg.name == "task"`). Subagent start = main model node emitting an `AIMessage` with a `tool_calls` entry named `"task"` (`args["subagent_type"]`, `args["description"]`).
- `"messages"`: `data = (token, metadata)`; `token` is `AIMessageChunk` (text in `.text`, tool-call deltas in `.tool_call_chunks` with partial `args` strings) or `ToolMessage`, so keep only AI tokens when printing text. `metadata["lc_agent_name"]` names the agent that produced the token: a subagent's `name`, and the main agent's only if you pass `name=` to `create_deep_agent`. A subagent's tokens also carry `metadata["lc_subagent_tool_call_id"]`, the id of the `task` call that started it (since 0.7.33). Probe on 0.7.54 / langgraph 1.3.5 (2026-12-21, fake model, `name="main-agent"`): main tokens `lc_agent_name="main-agent"`, subagent tokens `lc_agent_name="general-purpose"` and `lc_subagent_tool_call_id="call_1"`. With `langchain>=1.4.10` the summarization step's tokens do not appear in this mode (docs; the 0.7.54 code tags that call `TAG_NOSTREAM`), so the old `lc_source == "summarization"` filter is no longer needed.
- `"tools"`: tool progress events (langgraph `>=1.2.25` per the migration guide; it is in `StreamMode` on 1.3.5). `data["event"]` is `tool-started` (`tool_name`, `input`), `tool-output-delta` (`delta`), `tool-finished` (`output`) or `tool-error` (`message`), each with `tool_call_id`. Probe on 1.3.5 (2026-12-21): a `task` call gave `tool-started` then `tool-finished` on the main namespace; a raising tool gave `tool-started` then `tool-error` with message `boom` before the stream raised.
- `"custom"`: whatever a tool writes via `get_stream_writer()`.
- `"values"`: full state after each step (e.g. `files`, `todos` if [[planning]] middleware is on).

Custom progress from a tool (works inside subagents; arrives under the subagent namespace):

```python
from langchain.tools import tool
from langgraph.config import get_stream_writer

@tool
def analyze_data(topic: str) -> str:
    """Run a data analysis."""
    writer = get_stream_writer()
    writer({"status": "starting", "progress": 0})
    ...
    writer({"status": "complete", "progress": 100})
    return "result"

for chunk in agent.stream(inp, stream_mode=["updates", "messages", "custom"], subgraphs=True, version="v2"):
    ...   # chunk["type"], chunk["ns"], chunk["data"]
```

## Human-in-the-loop while streaming

With `interrupt_on` (or interrupt-mode `permissions`) set and a checkpointer + `thread_id` (see [[persistence]]), an `"updates"` chunk may contain `"__interrupt__"`; each item's `.value` holds the action requests. Resume by streaming again with `Command(resume={"decisions": [...]})` on the same `thread_id`, with the same payload as `invoke`. This is the default `interrupt_mode="batched"` that `create_deep_agent` uses; a `HumanInTheLoopMiddleware(interrupt_mode="per_call")` (langchain 1.5.0) raises one interrupt per gated call and is resumed with `Command(resume={interrupt.id: decision})` instead. See [[human-in-the-loop]].

```python
for chunk in agent.stream(inp, stream_mode=["messages", "updates"], config=config, version="v2"):
    if chunk["type"] == "updates" and "__interrupt__" in chunk["data"]:
        for intr in chunk["data"]["__interrupt__"]:
            print("Approval needed:", intr.value)
```

## Event streaming (v3 projections, deprecated)

Deprecated: the docs of 2026-12-21 say a future release removes `stream_events()` / `astream_events()` with `version="v3"` on graphs and agents, the run object's projections and stream transformers (`transformers=`, `StreamTransformer`, `CustomTransformer`). Calling it on 0.7.54 / langgraph 1.3.5 still works and warns `LangGraphDeprecatedSinceV13` (probe 2026-12-21). `stream_events` called directly on a chat model is not deprecated. Every Deep Agents docs page now shows `stream()`.

| Event streaming | `stream()` replacement (`version="v2"`) |
| - | - |
| `stream.values`, `stream.output` | `stream_mode="values"`; the last part is the final state. Or `invoke(inputs, version="v2")`, which returns `.value` and `.interrupts` |
| `stream.messages`, `message.text` | `stream_mode="messages"`, `token, metadata = part["data"]`, keep `AIMessageChunk`, read `token.text` |
| `stream.tool_calls`, `stream.interleave(...)` | `stream_mode=["messages", "tools"]`, branch on `part["type"]` |
| `stream.subagents`, `stream.subgraphs` | `subgraphs=True`; a subagent's parts have a `tools:` segment in `part["ns"]`; name in `lc_agent_name`, `task` call id in `lc_subagent_tool_call_id` |
| `transformers=`, `stream.extensions`, `stream.custom` | `get_stream_writer()` where the data is produced, read with `stream_mode="custom"` |
| `astream_events(..., version="v3")` | `astream(..., version="v2")` |
| the SDK's `client.threads.stream(...)` | `client.runs.stream(thread_id, assistant_id, input=..., stream_mode=[...])`, `"messages-tuple"` for tokens, `stream_subgraphs=True` |

The migration guide flags one behaviour change: with `stream()`, `PIIMiddleware` redacts streamed model replies and tool results only on `langchain>=1.7.0`, and never tool-call arguments or reasoning.

The old API, for reading code that still uses it:

```python
stream = agent.stream_events({"messages": [{"role": "user", "content": "..."}]}, version="v3")

for msg in stream.messages:                  # coordinator only
    print("[coordinator]", msg.text)

for sub in stream.subagents:                 # one handle per task() call
    print(sub.name, sub.path, sub.status)    # name == subagent_type
    for call in sub.tool_calls:
        print(call.tool_name, call.input)
        for delta in call.output_deltas:
            print(delta, end="")
        if call.completed and call.error is None:
            print(call.output)
    for nested in sub.subagents: ...
    final = sub.output                       # raises if the subagent failed
```

Subagent handle fields: `name`, `path` (namespace), `status` (`started` | `completed` | `failed` | `interrupted`), `messages`, `tool_calls`, `values`, `subagents`, `output`. Projections are lazy: message/tool/value streams open only when accessed.

Concurrency:
- async: `stream = await agent.astream_events(inp, version="v3")`, then `asyncio.gather` over `async for` loops; message text is `await message.text`.
- sync: `for name, item in stream.interleave("messages", "subagents"): ...`
- exact arrival order: iterate `for event in stream:` raw protocol events; `event["method"] == "messages"`, payload `event["params"]["data"][0]` with `payload["event"] == "content-block-delta"` and `payload["delta"]["type"] == "text-delta"`; `event["params"]["namespace"]` empty = coordinator.

`stream.subgraphs` = raw graph structure; `stream.subagents` = product-level task delegations.

## Failed turns (for a Trace tab)

Checked with a scripted model on 0.7.20 / langgraph 1.2.12 (2026-09-30), and re-run on 0.7.29 / langgraph 1.2.16 / langchain 1.4.6 on 2026-10-21 with the same results. Re-run on 0.7.34 / langgraph 1.2.20 / langchain 1.4.9 on 2026-11-09: unknown tool, bad args, a raising tool and the fix below gave the same results. Re-run on 0.7.39 / langgraph 1.2.22 / langchain 1.5.0 on 2026-11-18 (the `task` tool now streams compiled children internally): the same four results. Not re-run on 0.7.40 (no streaming or middleware code changed). Re-run on 0.7.54 / langgraph 1.3.5 / langchain 1.7.1 on 2026-12-21 (`stream_mode=["updates", "tools"]`, `version="v2"`): the same four results. The refusal rows are from code, not a run (0.7.33 adds `ModelRefusalMiddleware` to the stack).

| Failure | Default behaviour |
|---|---|
| Model calls an unknown tool, or passes bad args | The stream continues. The `ToolMessage` has `status="error"` and content `Error: nope is not a valid tool, try one of [...]` |
| **A tool raises an exception** | **The whole stream raises**, e.g. `ValueError: boom`. The UI gets no error event, and other tool calls in the same step never appear |
| Model or provider error (e.g. OpenRouter 429) | Raised from the stream. Middleware can't turn it into a tool message |
| Main model refuses (a `refusal` content block; since 0.7.33) | `ModelRefusalMiddleware` in the main tail raises `ModelRefusalError` from the stream, unless a `ModelFallbackMiddleware` you pass gets a non-refusing answer first. Tokens of the refused reply may already have streamed (per the middleware's docstring) |
| A subagent's model refuses | The `task` call returns a refusal notice string as its `ToolMessage`; the stream continues ([[subagents]]) |

Fix for raising tools: convert exceptions into an error `ToolMessage`. The agent sees the error and can recover (**ran**: stream completed with `bad_tool error "Tool error: boom"`, then the final answer):

```python
from langchain.agents.middleware import wrap_tool_call
from langchain.messages import ToolMessage

@wrap_tool_call
def catch_tool_errors(request, handler):
    try:
        return handler(request)
    except Exception as e:
        return ToolMessage(content=f"Tool error: {e}", tool_call_id=request.tool_call["id"],
                           name=request.tool_call["name"], status="error")

agent = create_deep_agent(..., middleware=[catch_tool_errors])   # repeat in each subagent spec
```

For model or provider failures, wrap the stream loop in `try/except` and send the UI a synthetic `{"event": "turn_failed", "error": ...}`. The checkpoint keeps the state up to the failed step, and `PatchToolCallsMiddleware` repairs dangling tool calls on the next turn.

Trace-row recipe with `stream_mode=["updates", "messages", "custom"]`, `subgraphs=True` (chunks are `(namespace, mode, data)`, or dicts with `version="v2"`):
- `updates` from node `model`: an `AIMessage.tool_calls` entry means a pending row, keyed by `id`.
- `updates` from node `tools`: a `ToolMessage` means the outcome. Match it by `tool_call_id`; `status` is `"success"` or `"error"`.
- `messages`: token deltas. Tool-argument deltas are in `.tool_call_chunks`.
- `custom`: whatever a tool emits via `get_stream_writer()`.
- `tools`: Python has a `"tools"` stream mode now (it did not through langgraph 1.2.24). `StreamMode` on langgraph 1.3.5 is `values | updates | checkpoints | tasks | debug | messages | custom | tools`. A raising tool emits `tool-error` there, but the stream still raises afterwards (probe 2026-12-21), so keep the middleware. On a deployment the events are named `on_tool_start`, `on_tool_event`, `on_tool_end`, `on_tool_error` (migration guide).
- The deprecated v3 `stream_events` API also raised on the tool exception in testing (0.7.20 to 0.7.39), and `call.error` didn't surface it.

## Gotchas

- Forgetting `subgraphs=True` silently hides all subagent tokens/steps; you only see the final `task` `ToolMessage`.
- The `tools:<id>` segment is the Pregel task id, **not** the `tool_call_id` of the `task` call; correlate start/finish via main-agent `tool_calls[i]["id"]` ↔ `ToolMessage.tool_call_id`. Since 0.7.36 the `task` `ToolMessage` also carries `artifact={"checkpoint_ns": "tools:<id>"}` (when a checkpointer saved the child), which names the child's namespace directly ([[subagents]]).
- Node names: the loop nodes are `model` and `tools`; middleware with `before_agent`, `before_model`, `after_model` or `after_agent` hooks adds nodes named `{MiddlewareName}.{hook}`. A default agent on 0.7.54 / langchain 1.7.1 has `model`, `tools`, `_ParentNotifierMiddleware.after_agent` and `PatchToolCallsMiddleware.before_agent` (probe 2026-12-21, the same as on 0.7.44). The docs of 2026-12-02 agree and show `print(list(agent.get_graph().nodes))`; older docs printed `model_request`. Print the nodes for your own configuration before filtering.
- `version="v2"` on `stream` gives `StreamPart` dicts (`type`, `ns`, `data`), which every current Deep Agents docs example uses; without it you get tuples. `version="v3"` is a different API, the deprecated `stream_events` projections. Don't mix them up.
- Subagent output returned to the parent is only the last non-empty AI text (or `structured_response` JSON, or since 0.7.33 a refusal notice); the parent never streams subagent tokens unless you subscribe to subgraph/subagent streams.
- Async subagents ([[async-subagents]]) run on a remote deployment; they do not appear as local subgraph namespaces. On an Agent Server their status updates arrive as user-role messages marked with LangChain notification metadata of source `"async_subagent"` (read with `get_notification_metadata`, since 0.7.33) and, deprecated, `additional_kwargs["deepagents_notification"]` (since 0.7.26). Since 0.7.39 the runs they start on the same deployment, and the notification runs on the parent's thread, stream `values`, `updates`, `messages-tuple` and `custom` with subgraphs and are resumable, so an app that joins them gets tokens ([[async-subagents]]).
- Since 0.7.33 each sync subagent run carries `metadata["lc_subagent_tool_call_id"]` (the `task` call id), which checkpointers copy into its checkpoints; that links a subagent's stored namespace to the `tool_call_id`, unlike the `tools:<id>` segment.
- Default recursion limit is `9_999` in 0.7.54 code (frontend docs say "10,000").
- For frontends, prefer `useStream` / AG-UI rather than hand-parsing chunks (see [[frontend]], [[protocols]]).

## Sources
- `../sources/docs/oss/python/deepagents/streaming.md`
- `../sources/docs/oss/python/deepagents/event-streaming.md` (the deprecated API)
- `../sources/docs/oss/python/migrate/event-streaming.md` (the migration table)
- `../sources/package/deepagents/graph.py` (with_config: recursion_limit, lc_agent_name)
- `../sources/package/deepagents/middleware/subagents.py` (subagent naming, result extraction, refusal notice, `lc_subagent_tool_call_id`)
- `../sources/package/deepagents/middleware/async_subagents.py` (notification metadata)

## See also
- [[index]]
- [[subagents]]
- [[async-subagents]]
- [[human-in-the-loop]]
- [[frontend]]
- [[protocols]]
- [[tools]]
- [[create-deep-agent]]
- [[persistence]]
- [[planning]]
