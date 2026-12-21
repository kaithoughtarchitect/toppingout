---
title: Fault tolerance
id: fault-tolerance
type: how-to
status: code
product: sdk
keywords: fault tolerance, retry, ModelRetryMiddleware, ToolRetryMiddleware, ModelFallbackMiddleware, ModelCallLimitMiddleware, ToolCallLimitMiddleware, ModelRefusalMiddleware, ModelRefusalError, model refusal, rate_limiter, 429, resilience, error handling, timeout, fallback model
read_when: Read when adding retries, fallback models, call limits or rate limiting, when errors kill a run or a subagent, or when a model refusal raises.
updated: 2026-12-21
sources_hash: 3d458679039a
---

# Fault tolerance

One-line truth: resilience is added with LangChain prebuilt middleware passed through `create_deep_agent(middleware=[...])` (retry, fallback, call limits, tool-error conversion) plus a model-level `rate_limiter`. None of those is on by default (the one built-in is `ModelRefusalMiddleware`, since 0.7.33, which raises on refusals), and top-level middleware does **not** reach declarative subagents.

## Strategy by error type

| Error | Who fixes | Tool |
| - | - | - |
| Transient (network, 429, 5xx) | system | `ModelRetryMiddleware`, `ToolRetryMiddleware` |
| LLM-recoverable (bad tool input, parse failure) | model | `ToolErrorMiddleware` -> error `ToolMessage` |
| User-fixable (missing info) | human | `interrupt_on` / `interrupt()` ([[human-in-the-loop]]) |
| Provider outage | system | `ModelFallbackMiddleware` |
| Model refusal (since 0.7.33) | system or developer | `ModelFallbackMiddleware`, then catch `ModelRefusalError` |
| Runaway loops / budget | system | `ModelCallLimitMiddleware`, `ToolCallLimitMiddleware` |
| Unexpected | developer | let it propagate |

All middleware classes import from `langchain.agents.middleware`. Their signatures were checked with `inspect.signature` against the installed `langchain` 1.5.0 (repo `.venv`); `langchain` itself is not vendored in `sources/`.

## Full resilient stack

```python
from deepagents import create_deep_agent
from langchain.agents.middleware import (
    ModelRetryMiddleware, ToolRetryMiddleware, ModelFallbackMiddleware,
    ModelCallLimitMiddleware, ToolCallLimitMiddleware, ToolErrorMiddleware,
)
from langchain.chat_models import init_chat_model
from langchain.rate_limiters import InMemoryRateLimiter

rate_limiter = InMemoryRateLimiter(
    requests_per_second=0.1,     # 1 request / 10 s
    check_every_n_seconds=0.1,
    max_bucket_size=10,          # burst size
)
model = init_chat_model("google_genai:gemini-3.6-flash", rate_limiter=rate_limiter)

def on_error(exc: Exception, request) -> str | None:     # request: ToolCallRequest
    if isinstance(exc, (ValueError, KeyError)):
        return f"Tool `{request.tool_call['name']}` failed: {type(exc).__name__}. Fix the input and retry."
    return None   # anything else propagates and halts the run

resilience = [
    ModelRetryMiddleware(max_retries=3, backoff_factor=2.0, initial_delay=1.0),
    ToolRetryMiddleware(max_retries=2, tools=["search", "fetch_url"], retry_on=(TimeoutError, ConnectionError)),
    ModelFallbackMiddleware("gpt-5.5"),
    ModelCallLimitMiddleware(run_limit=50),
    ToolCallLimitMiddleware(run_limit=200),
    ToolErrorMiddleware(on_error),          # langchain>=1.3.14
]

agent = create_deep_agent(
    model=model,
    tools=[search, fetch_url],
    middleware=resilience,
    subagents=[{
        "name": "researcher",
        "description": "Web research",
        "system_prompt": "...",
        "tools": [search, fetch_url],
        "middleware": resilience,          # must be repeated, see Gotchas
    }],
)
```

## Details per piece

- **Rate limiting**: `rate_limiter=` on the chat model throttles request rate; it is not middleware. It works with `create_deep_agent(model=<BaseChatModel>)`.
- **Retries**: `ModelRetryMiddleware(max_retries, backoff_factor, initial_delay)` uses exponential backoff. Standard LangChain exceptions (`ModelRateLimitError`, `ModelTimeoutError`, `ModelAuthenticationError`, ...) carry `is_retryable`, which the retry middleware respects by default. Scope `ToolRetryMiddleware(tools=[...], retry_on=(...))` to network tools; retrying `read_file` is pointless.
- **Fallback**: `ModelFallbackMiddleware("gpt-5.5")` switches model when the primary fails outright.
- **Refusals** (since 0.7.33, code): `create_deep_agent` appends `ModelRefusalMiddleware()` at the end of the main tail (after `UnsupportedContentMiddleware`, comment: "so a caller's `ModelFallbackMiddleware` catches refusals first"), and to GP and every declarative subagent stack. It raises `ModelRefusalError` when a response has a `refusal` content block (also when structured-output parsing fails on one). Catch it where you invoke the agent; the refused reply is not saved to the thread (code: `ModelRefusalMiddleware` raises inside `wrap_model_call`, before the response reaches the model node, in `langchain/agents/middleware/model_refusal.py`). Model-level `with_fallbacks` does not catch refusals (docs). The 2026-11-18 docs add that raising on refusals by default needs `deepagents>=0.7.33`, matching the changelog. A sync subagent's refusal does not raise in the parent: `task` returns "The subagent stopped because a model refused the request. ..." and the parent continues ([[subagents]]); async subagents report the same notice ([[async-subagents]]).
- **Call limits**: `run_limit` caps per invocation (resets each turn); `thread_limit` caps across a conversation and requires a checkpointer ([[persistence]]).
- **Tool errors**: without `ToolErrorMiddleware` a raising tool halts the run. The handler returns a string or a list of content blocks (sent to the model as an error `ToolMessage`), or `None` (re-raise) (`OnError` in `langchain/agents/middleware/tool_error.py`). Async handlers and composition with retry are covered in LangChain's prebuilt-middleware docs.
- **Durability**: with a durable checkpointer a crashed/timed-out run resumes from the last checkpoint on the same `thread_id` without redoing completed steps.
- **Recursion**: `create_deep_agent` sets `recursion_limit=9_999` via `.with_config`. Use call limits, not the recursion limit, as the budget guard.

## Where user middleware lands (code)

- `_apply_custom_middleware`: a user middleware whose `.name` matches a built-in (e.g. `SummarizationMiddleware`) replaces it in place. Otherwise it is inserted after the core stack (Filesystem, SubAgent, the private `_ParentNotifierMiddleware`, Summarization, PatchToolCalls, AsyncSubAgent) and before the harness-profile / Skills / prompt-caching / `MemoryMiddleware` / `HumanInTheLoopMiddleware` / `UnsupportedContentMiddleware` / `ModelRefusalMiddleware` tail (order re-checked on 0.7.40 `graph.py` and captured again on 0.7.54; [[middleware]] has the full list).
- Replacing a built-in `FilesystemMiddleware` this way (since 0.7.31): an unconfigured replacement inherits the agent's `permissions`; one with different non-empty `permissions` raises `ValueError`.
- Declarative (`mode="isolated"`, the default) subagents get only their spec's `middleware`. Forked subagents (`mode="fork"`, experimental) inherit the parent `middleware` list. The auto-added general-purpose subagent inherits only user middleware whose name overrides one of its default slots, so a new `ModelRetryMiddleware` is **not** inherited by it. `CompiledSubAgent` runnables keep whatever they were built with.
- `create_agent` rejects two middleware with the same `.name`, so you cannot add two `ModelRetryMiddleware` instances with different settings to one stack.

## Gotchas

- Order of the error handler and the tool retry: since 0.7.54 `create_deep_agent`'s docstring carries its own example (`ModelRetryMiddleware`, then `ToolErrorMiddleware(on_tool_error)`, then `ToolRetryMiddleware(..., on_failure="error")`) and says to put `ToolErrorMiddleware` **before** `ToolRetryMiddleware` and set `on_failure="error"`, so the handler sees any exception the retry lets through (`../sources/package/deepagents/graph.py`, read, not run). `ToolRetryMiddleware`'s default is `on_failure="continue"` (langchain 1.7.1 signature), which turns the last failure into an error message itself. The example above puts the handler last, so it sees each exception first and only the ones it returns `None` for reach the retry; both orders work, they differ in who answers after the last retry.
- A user `ModelFallbackMiddleware` in a subagent's spec `middleware` lands before that child's built-in `ModelRefusalMiddleware`, so it also retries refusals there; without it the refusal ends the child and comes back as the refusal notice.
- Top-level `middleware=[...]` protects only the main agent loop. Subagent model calls get no retries, fallback or limits unless you put the middleware in each `SubAgent["middleware"]`. The GP subagent cannot receive them this way; to cover it, override it by declaring a subagent named `general-purpose` ([[subagents]]).
- Doc snippets reference `ToolCallRequest` without importing it; in the handler just annotate loosely or import it from LangChain's agent middleware types.
- The docs' "Transient errors" tab shows `langchain.agents.create_agent`; the same middleware works unchanged with `create_deep_agent(middleware=...)`.
- **Don't add retries to a subagent with `.with_retry()`.** Since 0.7.36 `task` streams a compiled subagent graph to learn its checkpoint namespace, but a `.with_retry()` runnable (`RunnableRetry`) is not recognised as a graph, so it is invoked instead. After a retry the `task` result's `artifact["checkpoint_ns"]` points at the failed run, not the one that finished (code comment above `_SUBAGENT_STREAM_MODES` in `middleware/subagents.py`). Retry the `task` tool with `ToolRetryMiddleware` instead, which records the right namespace ([[subagents]]).
- A call limit hit does not always end the run. `ModelCallLimitMiddleware` defaults to `exit_behavior="end"` (the run stops). `ToolCallLimitMiddleware` defaults to `exit_behavior="continue"`: calls over the limit get error `ToolMessage`s and the model keeps going (`langchain/agents/middleware/tool_call_limit.py`, langchain 1.5.0). Pass `exit_behavior="end"` or `"error"` for a hard stop, and pair it with a clear final message path so users are not left with a silent stop.
- Rate limiter is per model instance and in-memory: separate processes and subagents with a different `model` string do not share it.

## Sources

- `../sources/docs/oss/python/deepagents/fault-tolerance.md`
- `../sources/docs/oss/python/deepagents/going-to-production.md`
- `../sources/package/deepagents/graph.py`
- `../sources/package/deepagents/middleware/subagents.py`
- `../sources/package/deepagents/middleware/async_subagents.py`
- `../sources/docs/oss/python/deepagents/subagents.md`

## See also

- [[index]]
- [[middleware]]
- [[human-in-the-loop]]
- [[subagents]]
- [[models]]
- [[production]]
- [[persistence]]
- [[create-deep-agent]]
