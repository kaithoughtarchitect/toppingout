---
title: Context engineering in Deep Agents
id: context-engineering
type: concept
status: code
product: all
keywords: context engineering, context window, context management, system prompt assembly, context_schema, runtime context, prompt layers, token limits, compression, offloading, context overflow, five layers, custom state, input context, notification metadata, read_file_media, fork prompt cache
read_when: Read when deciding what goes in the prompt vs files vs state, passing per-run context, debugging how the system prompt is assembled, or context bloat.
updated: 2026-12-21
sources_hash: 2a054877b8e3
---

# Context engineering in Deep Agents

One-line truth: every `create_deep_agent` graph already manages five context layers (prompt inputs, runtime context, compression, subagent isolation, long-term files); your job is choosing what goes in each layer, not re-implementing compression.

## The five layers

| Layer | You control | Lifetime |
| - | - | - |
| Input context | `system_prompt`, `memory=`, `skills=`, tool descriptions | rebuilt every model call |
| Runtime context | `context_schema` + `invoke(..., context=...)` | per run, propagates to subagents |
| Compression | automatic offloading + summarization ([[summarization]]) | kicks in near limits |
| Isolation | [[subagents]] via `task` | per delegated task |
| Long-term memory | files on a persistent route ([[memory]]) | across threads |

## Input context: how the system prompt is assembled (0.7.40 code)

Main-agent middleware order in `graph.py`: Filesystem -> SubAgent -> ParentNotifier -> Summarization -> PatchToolCalls -> AsyncSubAgent (if any) -> your middleware -> harness-profile extras -> Skills (if `skills=`) -> prompt caching -> Memory (if `memory=`) -> HITL (if `interrupt_on`/interrupt permissions) -> UnsupportedContent -> ModelRefusal (0.7.33+, adds no prompt text). Each prompt-producing middleware appends to the system message, so the model sees roughly:

1. your `system_prompt` + the profile base prompt (`base_system_prompt` / `system_prompt_suffix` from a harness profile)
2. filesystem host-path routing note (only for composite/host backends; the long built-in tool prose was dropped in 0.7, tool schemas carry it)
3. fragments from your own middleware
4. skills index (`## Skills System ...`)
5. `<agent_memory>` + `<memory_guidelines>` (last, with its own cache breakpoint so memory edits do not invalidate the cached prefix)

Checked on 0.7.29 with a scripted model that records its input: `system_prompt`, then a custom `wrap_model_call` fragment, then the skills index, then memory. The prompt text has not been re-recorded since.

On 0.7.39 the main stack was captured in the same order (2026-11-19, fake model, see [[middleware]]), again on 0.7.40 the same day, and on 0.7.54 on 2026-12-21.

With no `system_prompt`, no profile text and no prompt-producing middleware, the model gets no system message at all since 0.7.52 ([[create-deep-agent]]).

The docs' list puts memory before skills and includes filesystem/subagent prompt sections; the code order above wins. A skill can also keep related tool schemas out of the prompt until the skill is read (`metadata.include_tools`, [[skills]]). Whether that keeps the prompt cache depends on the model: when it is a `ChatAnthropic` or a `langchain_openai` chat model whose `profile` sets `mid_conversation_tools`, the newly available tools go into the conversation as a `SystemMessage` placed after the skill read, and `request.tools` stays the same, so the cached prefix survives; for any other model they are appended to `request.tools`, which sits at the front of the cached prefix and invalidates it (`disclose_tools` and `inline_block_builder` in `../sources/package/deepagents/middleware/_tool_disclosure.py:72-93`, `:180-189`; the module is new in 0.7.42 and holds the logic `_skill_tools.py` had, unchanged). See [[middleware]], [[customization]], [[harness]].

Guidance:
- `system_prompt` is static. For per-user/role text use a `@dynamic_prompt` or custom middleware reading `request.runtime.context` / `request.runtime.store`.
- Tools that only need context or the store do not need middleware: `ToolRuntime` gives `runtime.context`, `runtime.store`, `runtime.state`.
- Memory = always injected, keep it minimal. Skills = on-demand, keep each focused. See [[memory]], [[skills]].
- Unused built-in tools still ship schemas every turn; remove them with a harness profile `excluded_tools`. Override descriptions with `tool_description_overrides`. See [[tools]].
- Planning (`write_todos`) is opt-in in 0.7 ([[planning]]).

## Runtime context

```python
from dataclasses import dataclass
from langchain.tools import ToolRuntime, tool
from deepagents import create_deep_agent

@dataclass
class Context:
    user_id: str

@tool
def fetch_user_data(query: str, runtime: ToolRuntime[Context]) -> str:
    """Fetch data for the current user."""
    return f"{runtime.context.user_id}: {query}"

agent = create_deep_agent(model="anthropic:claude-sonnet-4-6", tools=[fetch_user_data], context_schema=Context)
agent.invoke({"messages": [{"role": "user", "content": "hi"}]}, context=Context(user_id="u1"))
```

- Not visible to the model unless a tool/middleware surfaces it.
- Propagates to all subagents. The same `rt.context` is what `StoreBackend(namespace=lambda rt: ...)` reads, which is how you scope memory per user/workspace.

## Custom state (`deepagents>=0.6.6`)

Subclass `DeepAgentState` (keeps the `DeltaChannel` messages reducer for linear checkpoint growth) and pass `state_schema=`. Use for mutable, checkpointed values; use runtime context for immutable per-run inputs. Declarative subagents inherit the parent `state_schema`; `CompiledSubAgent` and `AsyncSubAgent` do not.

```python
from deepagents import DeepAgentState, create_deep_agent
class ResearchState(DeepAgentState):
    page_url: str
agent = create_deep_agent(model=..., state_schema=ResearchState)
```

## Compression (automatic)

Always on; details in [[summarization]]. Summary of defaults:
- Tool results > 20,000 tokens (approx `4 * 20000` chars) are written to `/large_tool_results/<tool_call_id>` and replaced by a head/tail preview (5 + 5 lines). `ls`, `glob`, `grep`, `read_file`, `edit_file`, `write_file`, `delete` are exempt.
- Human messages > 50,000 tokens are evicted to a file too.
- Old `write_file` / `edit_file` call args > 2,000 chars are clipped once the history hits the truncation trigger; other tools' args are left alone.
- At 85% of the model's `max_input_tokens` (fallback 170k tokens) history is summarized; the evicted messages go to `/conversation_history/<session>.md`; 10% (fallback 6 messages) kept verbatim.
- A provider context-overflow error triggers summarize-and-retry once.
- After a summary, the cutoff is found by message id (`cutoff_message_id`, 0.7.34), and Claude reasoning blocks in messages kept from before the summary are left out of the model request; state keeps them ([[summarization]]).
- Opt-in `compact_conversation` tool via `create_summarization_tool_middleware`.
- Summaries can be written by a different, cheaper model: `SummarizationMiddleware(..., summarizer="provider:model")` (also a `Runnable` or function), passed in `middleware=` to replace the default. `model` still drives the profile and token counting ([[summarization]]).
- Opt-in `FilesystemMiddleware(backend=..., offload_binary_content=True)` (in `middleware=`) writes inline media from human messages and tool results (every tool since 0.7.44, `read_file` only before; `base64` blocks and base64 `data:` URLs) to `blobs/` under the artifacts root, keeps a reference in history, and rehydrates it for each model call. It has no effect (and warns) when `blobs/` routes to a `StateBackend`.
- Images are never resized or embedded ([[multimodal]]).
- The summary call's tokens are not in `stream_mode="messages"` output with `langchain>=1.4.10` (docs of 2026-12-21; deepagents 0.7.54 requires `langchain>=1.7.1`), so no filter is needed. Older docs told you to skip `metadata.get("lc_source") == "summarization"` ([[streaming]]).
- Messages the harness adds to the history as `HumanMessage`s carry LangChain notification metadata, so a UI can tell them from the user's words with `get_notification_metadata(message)` (`langchain_core.messages`): the summary (source `"summarization"`, also in the 2026-11-18 docs), async task notifications (source `"async_subagent"`, [[async-subagents]]) and, since 0.7.35, the frames message `read_file` adds after reading a video (needs the `deepagents[video]` extra; source `"read_file_media"`, `data={"path", "tool_call_id"}`, `_READ_FILE_MEDIA_SOURCE` in `middleware/filesystem.py`). Images, audio and PDFs get no extra message: `read_file` returns them as content blocks in its `ToolMessage`. The Nemotron harness profile's nudges are marked the same way since 0.7.35 (source = the nudge's name).

## Isolation with subagents

`task` runs a subagent in a fresh context; only its final message returns. A `mode="fork"` subagent instead inherits the parent's history; since 0.7.35 it also keeps the parent's system prompt byte-identical (its own `system_prompt` rides in the task message), so it reuses the parent's prompt-cache prefix ([[subagents]]). Tell subagents to return short summaries, and have them write bulky outputs to files the parent can `read_file`/`grep` selectively. See [[subagents]].

## Long-term memory

The default `StateBackend` is per-thread. Route a prefix to a store for cross-thread files:

```python
from deepagents.backends import CompositeBackend, StateBackend, StoreBackend
backend = CompositeBackend(default=StateBackend(),
                           routes={"/memories/": StoreBackend(namespace=lambda _rt: ("memories",))})
```

The directory can start empty; tell the agent in the prompt what to save where (e.g. `/memories/preferences.md`). See [[memory]], [[backends]], [[persistence]].

## Best practices
1. Minimal memory, focused skills.
2. Delegate output-heavy work to subagents; ask for summaries.
3. Persist big data to files; read fragments with `read_file` offsets and `grep` ([[filesystem-tools]]).
4. Document the `/memories/` layout for the agent.
5. Put ids, keys, flags in runtime context.

## Gotchas
- The docs' compaction example writes `backend = StateBackend` (the class). Pass an instance: `create_summarization_tool_middleware(model, StateBackend())`.
- Docs say the large-result preview is "first 10 lines"; code shows first 5 and last 5 lines (`_create_content_preview(head_lines=5, tail_lines=5)`).
- Offloaded results and conversation history land on the default route (usually per-thread `StateBackend`) unless you set `CompositeBackend(artifacts_root=...)` to a routed prefix.
- Prompt order in the docs (memory before skills) does not match code (memory last).
- Code that treats every `HumanMessage` as the user's words will also pick up summaries, task notifications and (since 0.7.35) `read_file` video-frame messages. Check `get_notification_metadata(message)` first.

## Sources
- `../sources/docs/oss/python/deepagents/context-engineering.md`
- `../sources/package/deepagents/graph.py`
- `../sources/package/deepagents/middleware/summarization.py`
- `../sources/package/deepagents/middleware/filesystem.py`
- `../sources/package/deepagents/middleware/_message_eviction.py`
- `../sources/package/deepagents/middleware/memory.py`
- `../sources/package/deepagents/middleware/skills.py`
- `../sources/package/deepagents/middleware/_tool_disclosure.py`
- `../sources/package/deepagents/middleware/subagents.py`
- `../sources/package/deepagents/profiles/harness/_nvidia_nemotron_3_ultra.py`
- `../sources/docs/github/deepagents-CHANGELOG.md`

## See also
- [[index]]
- [[summarization]]
- [[memory]]
- [[skills]]
- [[subagents]]
- [[middleware]]
- [[backends]]
