---
title: Summarization and offloading (context compression)
id: summarization
type: api
status: code
product: sdk
keywords: summarizer, summarization, SummarizationMiddleware, context compression, compact_conversation, conversation history, large_tool_results, context overflow, ContextOverflowError, trim history, offload, compaction, artifacts_root, context window full, summarize old messages
read_when: Read when the context fills up, history is summarized or lost, tuning summarization triggers, finding offloaded conversation files, or hitting ContextOverflowError.
updated: 2026-12-21
sources_hash: 89b792e8af73
---

# Summarization and offloading (context compression)

One-line truth: every deep agent (main, general-purpose and declarative subagents) gets Deep Agents' own `SummarizationMiddleware`, which summarizes history near the context limit (and can clip big old `write_file`/`edit_file` args, off by default since 0.7.54), writes the evicted messages to a file on the backend, and never deletes `state["messages"]`; `FilesystemMiddleware` separately offloads oversized tool results to files.

## Quick reference

- Every deep agent gets `SummarizationMiddleware` automatically; it never deletes `state["messages"]`, it keeps a private `_summarization_event`.
- Default trigger 85% of `max_input_tokens`, keep 10%; with no model profile, trigger 170,000 tokens and keep 6 messages.
- Evicted messages are archived to `/conversation_history/<session_id>.md`; the summary message tells the agent that path.
- Tool results over 20,000 tokens (`tool_token_limit_before_evict`) go to `/large_tool_results/<tool_call_id>`; set `None` to disable.
- Customize by passing your own `SummarizationMiddleware` in `middleware=` (replaces the built-in by name); `trigger` list is OR, dict is AND.
- Since 0.7.51 an automatic summary is written as a continuation of the agent's own request (same system prompt, tools and messages, then the summary instructions), so the provider's prompt cache covers the history. Turn it off with `SummarizationMiddleware(..., reuse_agent_prompt=False)`.
- Since 0.7.54 old `write_file`/`edit_file` arguments are no longer shortened by default (`truncate_args_settings={"trigger": None}`); pass your own settings to get that back.
- Cheaper summaries (0.7.26+): `SummarizationMiddleware(..., summarizer="provider:model")` writes summaries with another model; `model` still sets the profile and token counting.
- Disable with a harness profile `excluded_middleware={"SummarizationMiddleware"}`.
- Opt-in `compact_conversation` tool via `create_summarization_tool_middleware(model, backend)`; refuses below ~50% of the trigger.
- `artifacts_root` on `CompositeBackend` relocates archives; `history_path_prefix` was removed (`TypeError`).
- Gotcha: models without a profile use the 170k trigger, which may exceed a small window; set `profile` or your own trigger.
- Gotcha: summarization never touches memory files; save durable facts to memory first.
- 0.7.34: the cutoff is also stored as `cutoff_message_id` and resolved by message id, so it stays right when earlier messages are removed (changelog). Claude reasoning blocks in messages kept from before the summary are dropped from what the model sees (changelog 0.7.30 for reasoning removal; the `created_at_index` form is seen in 0.7.39).

## Pieces and where they live

| Mechanism | Code | Default |
| - | - | - |
| Large tool result offload | `FilesystemMiddleware(tool_token_limit_before_evict=20000)` + `_message_eviction.py` | > 20,000 tokens (`4 * 20000` chars) -> `/large_tool_results/<sanitized tool_call_id>` |
| Large human message offload | `FilesystemMiddleware(human_message_token_limit_before_evict=50000)` | > 50,000 tokens (`4 * 50000` chars), last HumanMessage only |
| Old tool-arg truncation | `SummarizationMiddleware(truncate_args_settings=...)` | **off by default since 0.7.54** (`{"trigger": None}`). When you set a trigger: clip strings > 2000 chars to first 20 chars + `...(argument truncated)` |
| History summarization | `SummarizationMiddleware` | trigger 85% of `max_input_tokens`, keep 10% |
| Evicted-history archive | `_offload_to_backend` | `/conversation_history/<session_id>.md`, appended per event |
| Inline media in evicted msgs | `_offload_inline_media` | `/conversation_history/media/<sha256[:16]>.<ext>` |
| Overflow recovery | `_call_with_budget` | one smaller retry, else `ContextOverflowError` |
| Manual compaction tool | `SummarizationToolMiddleware` (opt-in) | `compact_conversation`, eligible at ~50% of trigger |

All paths are prefixed by `CompositeBackend.artifacts_root` (default `"/"`); non-composite backends use `"/"`. `history_path_prefix` was removed in 0.7 (`TypeError`); set `artifacts_root` instead.

## Defaults (`compute_summarization_defaults(model)`)

Model has `profile["max_input_tokens"]` (int):
- `trigger=("fraction", 0.85)`, `keep=("fraction", 0.10)`
- truncate args: `{"trigger": None}` (off). Through 0.7.53: `trigger=("fraction", 0.85)`, `keep=("fraction", 0.10)`

No profile:
- `trigger=("tokens", 170000)`, `keep=("messages", 6)`
- truncate args: `{"trigger": None}` (off). Through 0.7.53: `trigger=("messages", 20)`, `keep=("messages", 20)`

Ran on 0.7.54 (2026-12-21): `compute_summarization_defaults` returned exactly those two dicts for a fake model with and without `profile={"max_input_tokens": 200000}`. Changelog 0.7.54: "Stop shortening `write_file` and `edit_file` arguments by default." What that means for you: after an upgrade, old file-writing calls stay whole in the request until summarization, so long file-heavy threads reach the summarization trigger sooner; and an agent that re-reads its own earlier `write_file` content from history now can.

`create_summarization_middleware(model, backend)` (what `create_deep_agent` uses) sets `trim_tokens_to_summarize=None` (summarize all selected history). Constructing `SummarizationMiddleware(...)` directly defaults to `trim_tokens_to_summarize=4000`, `keep=("messages", 20)`, `trigger=None`, and truncation off. Token counting defaults to `count_tokens_approximately` and includes system message + tool schemas.

## What happens on a model call (`wrap_model_call`)

1. Rebuild effective messages: if `_summarization_event` exists, `[summary_msg] + messages[cutoff:]`. Since 0.7.34 the cutoff comes from `_resolve_cutoff_index`: the index of the message whose id is `cutoff_message_id`, falling back to the stored `cutoff_index` when the id is missing or no longer in state. Messages from the cutoff up to `created_at_index` (those kept verbatim from before the summary) pass through `_drop_bound_reasoning` (see below).
2. Count tokens once; if `truncate_args_settings` has a trigger (none by default since 0.7.54), clip large string args of tool calls before the truncation keep window.
3. Summarize if the trigger is met or the request exceeds the input budget (`0.95 * max_input_tokens - max output tokens`). Since 0.7.45, when the configured output limit is at least that whole 95% (a provider default that sets `max_tokens` to the model's full window), the reservation is capped at a quarter of `max_input_tokens` instead of leaving no room for input (`_input_budget`).
4. Otherwise call the model; on a recognised context-overflow error (`ContextOverflowError`, or HTTP 400/413/422 with messages like "prompt is too long", "maximum context length") fall through to summarization.
5. Summarize: partition at cutoff, upload inline media, append the evicted messages (XML buffer string, filtered of previous summaries) under `## Summarized at <iso>` to the history file, generate the summary with the same model, or with `summarizer` when set (async path runs these concurrently). Since 0.7.47 the first offload of a thread writes the history file directly instead of first trying to download it (`_resolve_session_id` returns whether the id is new). How the summary is generated changed in 0.7.51; see "Summaries reuse the agent's prompt" below.
6. Summary message is a `HumanMessage` marked with `add_notification_metadata(..., source="summarization")` (seen in 0.7.39; it still sets `additional_kwargs["lc_source"] = "summarization"`). The 2026-11-18 docs now say this too, so a frontend can read it with `get_notification_metadata` to show the summary apart from user messages:

```
You are in the middle of a conversation that has been summarized.

The full conversation history has been saved to /conversation_history/session_<hex>.md should you need to refer back to it for details.

A condensed summary follows:

<summary>
...
</summary>
```

   If the archive write failed: `Here is a summary of the conversation to date:` and a Python warning ("Older messages will not be recoverable").
7. State update: private `_summarization_event` (`cutoff_index`, `cutoff_message_id`, `summary_message`, `file_path`, `created_at_index`) and `_summarization_session_id`. `cutoff_message_id` (id of the message at `cutoff_index`, or `None`) and `created_at_index` (message count when the summary was made) are `NotRequired` (`cutoff_message_id` arrived in 0.7.34 per the changelog; `created_at_index` is seen in 0.7.39); older events without them still work. `state["messages"]` is untouched, unlike LangChain's middleware which `RemoveMessage`s everything. A UI reading thread state still sees the full raw transcript.
8. If still over budget, trailing big tool results are clipped/offloaded once (`_clip_overflow_tail`); if that cannot shrink the request, `ContextOverflowError("Model input still does not fit after recovery...")`.

The session id is reused for the whole thread, so one history file per thread (and per subagent invocation).

### Summaries reuse the agent's prompt (0.7.51+)

Before 0.7.51 every summary was a separate request: the summary prompt plus the evicted messages as text, which no cache covered. Now `reuse_agent_prompt=True` (the default) sends the automatic summary through the agent's own model-call handler: the same system prompt, tools and messages as the call being compacted, plus one `HumanMessage` that says to pause the task, call no tools and reply with only the summary. The provider's cached prefix is reused.

- Inner middleware (anything that wraps the model call after summarization in the stack) sees this request. It is tagged `metadata["lc_source"] == "summarization"` and `TAG_NOSTREAM`, so it is not streamed (`_summary_call_config`).
- It falls back to the old standalone summary when: `summarizer=` is set; the agent's request goes to a different model than the middleware's `model` (`_same_model`: same object, or same class and model name); the request forces a `response_format` or a `tool_choice` other than `auto`/`none`; the request would not fit (a reply limit above the remaining room is lowered to it, and fewer than 8,192 tokens left for the reply, plus any reasoning budget, means fall back); the call raises (logged as "Summary through the agent's prompt failed; summarizing standalone."); the reply calls a tool, is empty, or reached its length limit; or the summary was triggered by a context-overflow error.
- `compact_conversation` and any other call outside a model call always summarize standalone.
- Argument truncation, if you enabled it, is applied to the shared request the way the previous call applied it (`_as_previously_sent`), so the cached prefix still matches.
- Cost: the summary now reads the whole request (mostly from cache) instead of only the evicted messages. With a cheap `summarizer=` model you keep the old standalone behaviour.
- Read from code and the changelog ("Fixed automatic summaries to reuse the agent's cached prompt", 0.7.51); not run against a real provider cache here.

### Reasoning blocks after a summary (seen in 0.7.39)

Claude binds each reasoning block to the conversation before it and can reject a request once that history changes. So `_drop_bound_reasoning` removes those blocks from `AIMessage` list content in the preserved messages of the summarizing call and in messages kept from before the summary on later calls. Which block types go (`_bound_reasoning_types`):

- `response_metadata["model_provider"] == "anthropic"`, or `bedrock` / `bedrock_converse` with `claude` or `anthropic` in `model_name`: `thinking`, `redacted_thinking`, `reasoning_content` and `reasoning`.
- No `model_provider` set: `thinking`, `redacted_thinking`, `reasoning_content`.
- Any other provider (OpenAI, Gemini, non-Claude Bedrock): nothing is dropped.

Only the model request changes; `state["messages"]` keeps the original blocks. Messages added after the summary keep their reasoning.

## Large tool result stub

```
Tool result too large, the result of this tool call <id> was saved in the filesystem at this path: /large_tool_results/<id>
You can read the result from the filesystem by using the read_file tool, but make sure to only read part of the result at a time.
...
Here is a preview showing the head and tail of the result (...):
<first 5 lines> ... [N lines truncated] ... <last 5 lines>
```

Preview lines clip at 1000 chars each. Non-text blocks (images) in the tool message are kept. If the backend write fails the original message is kept. Exempt tools: `ls`, `glob`, `grep`, `read_file`, `edit_file`, `write_file`, `delete` (they self-limit instead). Set `tool_token_limit_before_evict=None` to disable.

## Customizing

Replace the default by passing your own instance: `_apply_custom_middleware` replaces a built-in whose `.name` matches (`SummarizationMiddleware` reports `"SummarizationMiddleware"`), keeping its stack position. The main agent gets it; the GP subagent gets it because the name matches a GP slot; `mode="fork"` subagents get it because a fork inherits the parent's `middleware=` merged by name. Isolated declarative subagents keep their own default.

```python
from deepagents import create_deep_agent
from deepagents.backends import StateBackend
from deepagents.middleware.summarization import SummarizationMiddleware

summ = SummarizationMiddleware(
    model="anthropic:claude-haiku-4-5",          # summarizer model, str or BaseChatModel
    backend=StateBackend(),
    trigger=[("fraction", 0.7), {"messages": 200}],   # list = OR; dict = AND
    keep=("fraction", 0.15),
    trim_tokens_to_summarize=None,
    truncate_args_settings={"trigger": ("fraction", 0.5), "keep": ("messages", 20),   # off unless you pass it (0.7.54)
                            "max_length": 2000, "truncation_text": "...(truncated)"},
    # reuse_agent_prompt=False,                  # 0.7.51+: write summaries as a standalone request again
)
agent = create_deep_agent(model="anthropic:claude-sonnet-4-6", middleware=[summ])
```

### A separate summarizer (0.7.26+)

`summarizer=` replaces the summarization model call, for both automatic summarization and `compact_conversation`. `model` is still used for its profile (the trigger fractions) and token counting, but is no longer called to write summaries.

- A model string or `BaseChatModel`: prompted with `summary_prompt`.
- A `Runnable` or function (sync or async) that takes the messages to summarize and returns the summary text: `summary_prompt` is not used.

```python
summ = SummarizationMiddleware(
    model="openai:gpt-6-sol",          # the agent's model: profile + token counting
    backend=backend,
    trigger=("fraction", 0.85),
    keep=("fraction", 0.10),
    summarizer="openai:gpt-6-luna",    # writes the summaries
)
agent = create_deep_agent(model="openai:gpt-6-sol", backend=backend, middleware=[summ])
```

`create_summarization_middleware(model, backend, summarizer=...)` takes it too and keeps the model-aware defaults. `create_deep_agent` has no `summarizer` argument; pass the middleware. For the tool, build `SummarizationToolMiddleware(summ)` from the same instance; `create_summarization_tool_middleware(model, backend)` has no `summarizer` argument.

Disable entirely via a harness profile `excluded_middleware={"SummarizationMiddleware"}` (the private class reports that public name). See [[middleware]], [[customization]].

Manual compaction tool:

```python
from deepagents.middleware.summarization import create_summarization_tool_middleware
agent = create_deep_agent(model=model, middleware=[create_summarization_tool_middleware(model, StateBackend())])
```

`compact_conversation` takes no args; it refuses until usage is >= ~50% of the auto trigger; shares `_summarization_event` with auto-summarization. If generating the summary raises, it returns `Compaction failed: ...` as a `ToolMessage` with `status="error"` (since 0.7.33; before, the status was the default `success`) and leaves history unchanged. `system_prompt=` adds a nudge (default none). Deep Agents Code wires this tool to a user command ([[dcode]]).

## Gotchas
- `max_input_tokens` comes from the model profile; custom/unknown models fall back to the 170k-token trigger, which can exceed small context windows. Set `profile` or pass your own trigger. See [[models]].
- Summarization uses the agent's model by default (unless `summarizer=` is set). Its tokens do not show up in `stream_mode="messages"` with `langchain>=1.4.10` (docs of 2026-12-21): the summary call is tagged `TAG_NOSTREAM` with `metadata["lc_source"] == "summarization"` (`_summary_call_config` in 0.7.54 for the shared-prompt call). On older langchain, filter on that metadata ([[streaming]]).
- With `CompositeBackend(default=StateBackend())`, archives and offloaded results are per-thread state files. Route `artifacts_root` to a store prefix if you need them after the thread.
- Docs say "preview of the first 10 lines"; code shows head 5 + tail 5.
- Docs' compaction example passes the `StateBackend` class; pass an instance.
- Summarization never touches memory files; durable facts must be written to [[memory]] by the agent before they are summarized away.
- Summaries are lossy; the archive path is the recovery path, and the agent must still `read_file` it.
- Evicted media that fails to upload becomes `<image error="failed_to_offload" />` and is unrecoverable.

## Sources
- `../sources/docs/oss/python/deepagents/context-engineering.md`
- `../sources/package/deepagents/middleware/summarization.py`
- `../sources/package/deepagents/middleware/_message_eviction.py`
- `../sources/package/deepagents/middleware/filesystem.py`
- `../sources/package/deepagents/graph.py`

## See also
- [[index]]
- [[context-engineering]]
- [[filesystem-tools]]
- [[backends]]
- [[multimodal]]
- [[fault-tolerance]]
- [[subagents]]
