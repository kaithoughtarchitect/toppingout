---
title: Versions, dependencies and public API map
id: versions
type: reference
status: code
product: sdk
keywords: deepagents version, changelog, breaking changes, 0.7.0, upgrade, migration, dependencies, extras, public API, __all__, deprecated, BASE_AGENT_PROMPT, virtual_mode, write_file overwrite, TodoListMiddleware removed, what changed
read_when: Read when upgrading deepagents, code behaves differently after 0.7.x, or you need to know which module exports a class or what a dependency is.
updated: 2026-12-21
sources_hash: 72c8f938327f
---

# Versions, dependencies and public API map

This repo targets `deepagents==0.7.54` (released 2026-12-21; `deepagents.__version__ == "0.7.54"`). Upgraded from 0.7.19 on 2026-09-30, from 0.7.20 on 2026-10-21, from 0.7.29 on 2026-11-09, from 0.7.34 on 2026-11-18, from 0.7.39 on 2026-11-19, from 0.7.40 on 2026-11-25, then from 0.7.41 on 2026-11-26, then from 0.7.42 on 2026-12-02, then from 0.7.44 on 2026-12-21. Use this page to check what changed between versions, which deps you get, and where each public class lives.

## Quick reference

- Target is `deepagents==0.7.54` (2026-12-21); Python `>=3.11,<4.0`.
- **0.7.20** (2026-09-29): one fix: `StateBackend.upload_files` now tags binary content `base64` (it was stored as base64 but tagged `utf-8`). Code diff vs 0.7.19: only `backends/state.py` and `_version.py`. Minimum versions raised: `langchain>=1.4.3`, `langchain-core>=1.6.6`, `langchain-anthropic>=1.7.5`, `langsmith>=0.14.1`, quickjs extra `>=0.3.8`.
- **0.7.21 to 0.7.29** (2026-09-30 to 2026-10-20): `SkillsMiddleware` moved to the tail of the stack, skill tools (`metadata.include_tools`, `SkillsMiddleware(tools=...)`) and `pinned_skills`, async subagents gained `mode="fork"`, a `waiting` status and push notifications to the parent (`TaskEvent`, `_ParentNotifierMiddleware`), permissions also check symlink targets on `FilesystemBackend`, `edit_file` refuses binary files, `SummarizationMiddleware(summarizer=...)`, `FilesystemMiddleware(offload_binary_content=...)`. Details in the 0.7.20 to 0.7.29 table below. Minimum versions raised: `langchain>=1.4.6`, `langchain-core>=1.6.12`, `langchain-anthropic>=1.7.6`, `langchain-google-genai>=4.4.2`, `langsmith>=0.14.11`, aws extra `langchain-aws>=1.9.0`, quickjs extra `>=0.3.9`.
- **0.7.30 to 0.7.34** (2026-10-22 to 2026-11-05): model refusals raise an error by default and a subagent's refusal is reported to the parent; async subagents gained `notify_parent`, `webhook`, queued follow-ups and notification metadata; summaries drop reasoning blocks of the history they replace and anchor the cutoff to a message ID; the Python `grep` fallback searches only the requested file and clips long lines; rubric middleware is out of beta. Details: Changes 0.7.29 to 0.7.34 below. Minimum versions raised: `langchain>=1.4.9`, `langchain-core>=1.7.6`, `langchain-anthropic>=1.7.10`, `langchain-google-genai>=4.4.3`, `langsmith>=0.14.17`; extras by 0.7.34: aws `langchain-aws>=1.9.1`, quickjs `>=0.3.11`.
- **0.7.35 to 0.7.39** (2026-11-09 to 2026-11-16): a fork keeps the parent's system prompt and gets its own `system_prompt` in the task message; middleware with a `bind_backend` method (`BackendConsumer`) receives the agent's backend; the `task` tool message records the subagent's checkpoint namespace; `ls`, `glob` and `grep` drop results that would need approval outside the call's scope; `FilesystemBackend` keeps symlink names and no longer hangs on a FIFO; `StoreBackend` stores uploads with NUL bytes as base64; async subagents on the same deployment stream like an app's own runs. Minimums now `langchain>=1.5.0`, `langchain-core>=1.8.1`; extras aws `langchain-aws>=1.9.3`, quickjs `>=0.3.12` (0.7.34 and 0.7.39 METADATA compared).
- **0.7.40** (2026-11-18): `LocalShellBackend` timeouts keep the output so far and warn when the command may still run; cancelled commands are cleaned up (process group on POSIX, shell only on Windows); one entry-point scan for profile plugins; a thread-safe `warn_deprecated`. Minimums raised: `langchain>=1.5.1`, `langchain-core>=1.8.3`, `langchain-anthropic>=1.7.11`, `langsmith>=0.15.0`.
- **0.7.41** (2026-11-20): the messages reducer comes from LangGraph again (`langgraph.graph.message._messages_delta_reducer`; the private copy `deepagents/_messages_reducer.py` is gone), so `langgraph>=1.2.24` is now a direct requirement; the `edit_file` description no longer claims an unread file is an error (the tool never checked); the `execute` description drops its backend note (the tool is removed from the list when the backend can't execute). Minimums raised: `langchain>=1.5.2`, `langgraph>=1.2.24`.
- **0.7.42** (2026-11-26): `glob` re-raises an interrupt or a parent `Command` from the backend instead of reporting "glob failed"; stored utf-8 file text rejoins split surrogate pairs and replaces lone surrogates with U+FFFD; Baseten's Nemotron 3 Ultra no longer gets the Nemotron harness profile; the mid-conversation tool disclosure moved to `middleware/_tool_disclosure.py` with no change in behaviour; the `create_deep_agent` and subagent docstrings now say a fork's `system_prompt` goes with the task and a fork doesn't inherit `response_format`. Minimums raised: `langchain-core>=1.8.5`, `langchain-anthropic>=1.7.13`, `langsmith>=0.16.2`; extras `aws` -> `langchain-aws>=1.10.0`, `quickjs` -> `langchain-quickjs>=0.4.0`.
- **0.7.43** (2026-11-28): permission rules match hidden paths (`DOTGLOB`), so a `/**` deny now covers `/.env` and `/memories/.x.md`; memory files keep HTML-comment syntax inside Markdown code spans and fenced blocks.
- **0.7.44** (2026-12-01): `read_file` reads 1000 lines by default (was 100); `offload_binary_content` offloads media from every tool's result and from base64 `data:` URLs; `FilesystemPermission` rejects a bad `mode`, a string or empty `operations` and an unknown operation; the skills prompt says to read the whole file instead of passing `limit=1000`; sandbox glob failures log at WARNING. Minimum raised: `langsmith>=0.16.3`.
- **0.7.45 to 0.7.54** (2026-12-06 to 2026-12-21): `grep` gains `ignore_case` (0.7.47); a skill source can be one skill's own directory (0.7.45) and `SkillsMiddleware` has public `format_skills_list` / `format_skills_locations` hooks (0.7.48); automatic summaries continue the agent's own request so the prompt cache covers them (0.7.51, `reuse_agent_prompt`); no system message is sent for an empty system prompt (0.7.52); old `write_file` / `edit_file` arguments are no longer shortened by default, CRLF files stay CRLF on edit, local `grep` searches dot-files and honours ignore files, a fork gets the parent's async subagent tools, an oversized prompt is offloaded even when a notification follows it (0.7.54); selective-delegation profiles for `openai:gpt-6.1-sol` and Kimi K3.1 Pro on Fireworks (0.7.45); prompt caching for Claude through the LangSmith LLM Gateway (0.7.50). Details: Changes 0.7.44 to 0.7.54 below. Minimums raised: `langchain>=1.7.1`, `langchain-core>=1.9.6`, `langchain-anthropic>=1.9.2`, `langgraph>=1.3.5`, `langsmith>=0.18.0`.
- Extras: `aws` (Bedrock caching), `quickjs` (`CodeInterpreterMiddleware`), `video` (frames in `read_file`); `langchain-openai` is not included.
- 0.7.0 removed `TodoListMiddleware` from defaults; restore with `middleware=[TodoListMiddleware()]`.
- 0.7.0 lean prompts: empty base prompt; `BASE_AGENT_PROMPT` deprecated (removal 0.9.0).
- 0.7.0: `FilesystemBackend`/`LocalShellBackend` default `virtual_mode=True`; `StoreBackend` needs explicit `namespace`; backends must be instances.
- 0.7.0: `write_file` overwrites existing files; new recursive `delete` tool.
- 0.7.0: `SummarizationMiddleware(history_path_prefix=...)` raises `TypeError`; use `CompositeBackend(artifacts_root=...)`.
- 0.7.9: `excluded_tools` also blocks execution; 0.7.13: subagent mode `handoff` renamed `isolated`.
- Pending removals: `model=None` (1.0.0), `BASE_AGENT_PROMPT` (0.9.0).
- `deepagents.profiles` is beta and may change in minor releases.

## Package metadata (0.7.54)

- License MIT; "Development Status :: 4 - Beta"; Python `>=3.11,<4.0` (3.11 to 3.14).
- Required: `langchain>=1.7.1,<2`, `langchain-core>=1.9.6,<2`, `langchain-anthropic>=1.9.2,<2`, `langchain-google-genai>=4.4.3,<5`, `langgraph>=1.3.5,<2` (direct since 0.7.41), `langsmith>=0.18.0`, `packaging>=23.2`, `wcmatch>=11.0` (all but the last three raised between 0.7.45 and 0.7.54; 0.7.44 had `langchain>=1.5.2`, `langchain-core>=1.8.5`, `langchain-anthropic>=1.7.13`, `langgraph>=1.2.24`, `langsmith>=0.16.3`).
- Extras: `aws` -> `langchain-aws>=1.10.4,<2` (Bedrock prompt caching); `quickjs` -> `langchain-quickjs>=0.4.3` (`CodeInterpreterMiddleware`; both raised again by 0.7.54); `video` -> `av>=18`, `pillow>=12.3` (video frames in `read_file`; no upper bounds, already so in 0.7.34).
- Not included: `langchain-openai`, `langchain-openrouter` (need `>=0.2.0`), `langchain-fireworks`, sandbox partner packages.
- Traces carry metadata `lc_versions.deepagents` (`"0.7.54"`, or `"0.7.54+editable"` for editable installs; since 0.7.39 the editable check scans only the `deepagents` distribution records).

## Breaking changes in 0.7.0 (2026-07-29)

1. `TodoListMiddleware` removed from defaults: no `write_todos`, `todos` channel, or planning prompt. Restore with `middleware=[TodoListMiddleware()]` (and in each `SubAgent`'s `middleware`) ([[planning]]).
2. Lean prompts: authored base prompt is empty; tool prose trimmed. `BASE_AGENT_PROMPT` deprecated (removal 0.9.0) but importable from `deepagents.graph`; `create_deep_agent(system_prompt=BASE_AGENT_PROMPT)` restores it.
3. Removed constants `TASK_SYSTEM_PROMPT`, `ASYNC_TASK_SYSTEM_PROMPT`, `SUMMARIZATION_SYSTEM_PROMPT`, `FILESYSTEM_SYSTEM_PROMPT`, `EXECUTION_SYSTEM_PROMPT`; `system_prompt` default is `None` on `SubAgentMiddleware`, `AsyncSubAgentMiddleware`, `SummarizationToolMiddleware`, `create_summarization_tool_middleware`.
4. `FilesystemBackend` / `LocalShellBackend` default `virtual_mode=True` (paths anchored under `root_dir`, `..` rejected) ([[backends]]).
5. New recursive `delete` tool whenever backend supports it; permissions treat `delete` as a write ([[permissions]]).
6. `write_file` overwrites existing files (no file-exists error, no read-first requirement).
7. Removed backend shims: backends must be instances (not factories); `StoreBackend` needs explicit `namespace`; removed `ls_info`/`als_info`/`glob_info`/`aglob_info`/`grep_raw`/`agrep_raw`; removed `files_update` from `WriteResult`/`EditResult`.
8. `SummarizationMiddleware(history_path_prefix=...)` raises `TypeError`; use `CompositeBackend(artifacts_root=...)`.
9. Tool output: empty `ls`/`glob` render `No files found`; `read_file` no longer uses `cat -n` gutter; `LINE_NUMBER_WIDTH` removed.

0.7.0 features: middleware override by `.name`; `FilesystemMiddleware(tools=[...])` allowlist + exported `FsToolName`; `grep_max_count` (default 1000) and per-call `max_count`; paginated `read_file` metadata; `truncated` flag on `GrepResult`/`GlobResult`; Fireworks prompt-cache affinity; Nemotron 3 Ultra profile; `RubricMiddleware` accepts any positive `max_iterations`.

## Notable changes 0.7.1 to 0.7.19

| Version | Change |
| - | - |
| 0.7.2 | scrub multimodal blocks unsupported by the model profile |
| 0.7.4 | `execute` exit code exposed in artifacts |
| 0.7.6 | summarization offloads history under a distinct session ID |
| 0.7.8 | `files` state channel only added for state backends |
| 0.7.9 | `excluded_tools` also blocks execution, not just visibility; middleware tracing inputs disabled |
| 0.7.11 | rubric grader integration hooks ([[rubric]]) |
| 0.7.12 | subagent conversation forking (`mode="fork"`, experimental) ([[subagents]]) |
| 0.7.13 | subagent mode renamed `handoff` -> `isolated` |
| 0.7.14 | new `read_file` formatting; `edit_file` rejects empty `old_string` |
| 0.7.15 | colons allowed in model profile keys (e.g. `ollama:glm-5.2:cloud`) |
| 0.7.16 | skills reload when `skills_metadata` reset to `None`; parallel edits to the same file rejected |
| 0.7.18 | `task` rejects unknown argument keys; `FileInfo.size` is bytes; clearer truncation previews |
| 0.7.19 | recover when `read_file` media is rejected; unsupported multimodal filtering moved into `UnsupportedContentMiddleware`; bounded tool-offload paths |

## Changes 0.7.20 to 0.7.29

Code files changed between the 0.7.20 and 0.7.29 wheels: `graph.py`; `backends/composite.py`, `context_hub.py`, `filesystem.py`, `sandbox.py`, `state.py`, `store.py`, `utils.py`; `middleware/__init__.py`, `_fs_interrupt.py`, `_message_eviction.py`, `async_subagents.py`, `filesystem.py`, `rubric.py`, `skills.py`, `subagents.py`, `summarization.py`; new `middleware/_blob_offload.py`, `_parent_notifier.py`, `_skill_tools.py`.

| Version | Change |
| - | - |
| 0.7.21 | `FilesystemMiddleware(offload_binary_content=True)` keeps binary `read_file` results and inline media out of history: payloads go to `blobs/` under the artifacts root and are rehydrated per model call (no effect when `blobs/` routes to a `StateBackend`) |
| 0.7.22 | a skill's tools load only when the skill is read (`metadata.include_tools` + `SkillsMiddleware(tools=...)`, or a `SkillToolResolver`); overwriting a file resets a stale encoding to `utf-8` |
| 0.7.23 | `pinned_skills` state key: named skills' `SKILL.md` is appended as a `HumanMessage` before the next model call; each subagent gets its own `SkillsMiddleware` |
| 0.7.24 | async subagents accept `mode="fork"` (experimental); summary calls recover from context overflow; parallel `task` calls keep the parent's rubric |
| 0.7.25 | permission rules and permission-built interrupts check both the requested and the symlink-resolved path (`FilesystemBackend`, also behind `CompositeBackend`); sandbox `grep` prefers ripgrep and skips `.git` (`BaseSandbox.grep_exclude_dirs`) |
| 0.7.26 | async subagents report `waiting` (paused for a human); their runs nest under the parent's trace; `SummarizationMiddleware(summarizer=...)` |
| 0.7.27 | async subagent status updates reach the main agent as notification messages (`TaskEvent`, `_ParentNotifierMiddleware`, always in the main stack); subagent names are passed to subagents |
| 0.7.28 | `ContextHubBackend.glob` honors `path` |
| 0.7.29 | `CompositeBackend` routes without a trailing slash work; `edit_file` on a binary (base64) file errors; in-memory `grep` skips binary files |

Also in this range: `SkillsMiddleware` now sits after your middleware and profile extras, just before prompt caching, in the main agent, the general-purpose subagent and declarative subagents ([[middleware]]); a `SkillsMiddleware` you pass in `middleware=` replaces the default in place and supplies `skills` when `skills=` is unset; subagents no longer return state keys they did not change, and `rubric`, `pinned_skills` and `_skill_tools_disclosed` are never passed to or from them ([[subagents]]). New exports from `deepagents.middleware`: `SkillToolResolver`, `TaskEvent`.

## Changes 0.7.29 to 0.7.34

Code files changed between the 0.7.29 and 0.7.34 wheels: `graph.py`, `_excluded_middleware.py`; `backends/filesystem.py`, `local_shell.py`, `protocol.py`; `middleware/_prompt_caching.py`, `_skill_tools.py`, `_utils.py`, `async_subagents.py`, `filesystem.py`, `memory.py`, `rubric.py`, `skills.py`, `subagents.py`, `summarization.py`, `unsupported_content.py`. No new files. Rows below are from the upstream changelog; the pages linked in each area were re-checked against the code.

| Version | Change |
| - | - |
| 0.7.30 | async subagent follow-ups can queue without interrupting active work; `AsyncSubAgent` gains `notify_parent` and `webhook`; checks report runs cancelled on the server, omit reasoning and retry when a thread can't be read; summaries remove reasoning blocks tied to the history they replace; `LocalShellBackend` output limits count UTF-8 bytes ([[async-subagents]], [[summarization]], [[sandboxes]]) |
| 0.7.31 | execution output retention metadata in tracing; async task IDs left out of user replies by default; filesystem permissions survive SDK middleware overrides ([[permissions]]) |
| 0.7.32 | `langchain_anthropic` and `langchain_openai` are no longer imported when the SDK is imported |
| 0.7.33 | model refusals raise an error by default and subagent refusals reach the parent; notification metadata on async subagent notifications; the `task` call ID is recorded on subagent checkpoints; the Python `grep` fallback is limited to the requested file and clips long lines around the match; failed compaction reports an error status; rubric middleware leaves beta ([[fault-tolerance]], [[filesystem-tools]], [[rubric]]) |
| 0.7.34 | the summarization cutoff is anchored to a message ID ([[summarization]]) |

## Changes 0.7.34 to 0.7.39

Code files changed between the 0.7.34 and 0.7.39 wheels: `graph.py`, `_version.py`; `backends/__init__.py`, `filesystem.py`, `protocol.py`, `store.py`; `middleware/_prompt_caching.py`, `async_subagents.py`, `filesystem.py`, `subagents.py`; `profiles/harness/_nvidia_nemotron_3_ultra.py`. No new files. Rows below are from the upstream changelog, each checked against the code diff; the pages linked in each area were re-checked against the code.

| Version | Change |
| - | - |
| 0.7.35 | a declarative fork keeps the parent's system prompt unchanged, so it reuses the parent's cached prompt prefix; the fork's own `system_prompt` is now delivered in the task message after the inherited history (`_FORK_INSTRUCTIONS_KEY` in `graph.py` and `middleware/subagents.py`), not appended to the system message; `FilesystemBackend` virtual paths keep the symlink's own name (containment is still checked on the resolved target); `read_file` media messages (source `read_file_media`) and Nemotron nudges (their own `nemotron_*` sources, `profiles/harness/_nvidia_nemotron_3_ultra.py`) carry notification metadata (`add_notification_metadata`) ([[subagents]], [[filesystem-tools]], [[multimodal]]) |
| 0.7.36 | `BackendConsumer` (new in `deepagents.backends`): `create_deep_agent` calls `bind_backend(backend)` on every middleware that has it, a declarative subagent's own middleware included; the `task` tool message carries `artifact={"checkpoint_ns": ...}` (compiled subagents are now streamed with `values` and `checkpoints` to learn it; a `.with_retry()` subagent is still invoked, so after a retry the recorded namespace can be the failed run's); `FilesystemBackend.download_files` returns `file_not_found` for a FIFO or device instead of hanging ([[middleware]], [[subagents]], [[backends]]) |
| 0.7.37 | the optional Bedrock and Fireworks prompt-caching classes are looked up once and cached ([[harness]]) |
| 0.7.38 | `ls`, `glob` and `grep` remove results whose path or resolved target needs `interrupt` approval outside the roots the call was approved for (`_bulk_scope` in `middleware/filesystem.py`): a symlink can no longer list or search past an interrupt rule ([[permissions]], [[filesystem-tools]]) |
| 0.7.39 | `StoreBackend.upload_files` stores content as UTF-8 only when it is valid UTF-8 **and** has no NUL byte, otherwise base64 (a NUL byte can't go in a Postgres JSONB store); async subagents on the same deployment (no `url`) stream `values`, `updates`, `messages-tuple` and `custom` with subgraphs and resumable streams, so an app that joins their runs sees them ([[backends]], [[async-subagents]]) |

## Changes 0.7.39 to 0.7.40

Code files changed between the 0.7.39 and 0.7.40 wheels: `_version.py`, `_api/deprecation.py`, `backends/local_shell.py`, `profiles/_builtin_profiles.py`; new files `backends/_posix_process.py` and `backends/_windows_process.py` (private; the API reference now lists their `PosixProcessReader` and `WindowsProcessReader`, which `deepagents.backends` does not export). Minimum versions raised (METADATA): `langchain>=1.5.1` (was 1.5.0), `langchain-core>=1.8.3` (was 1.8.1), `langchain-anthropic>=1.7.11` (was 1.7.10), `langsmith>=0.15.0` (was 0.14.17). Extras unchanged. Rows below are from the upstream changelog (2026-11-18), each checked against the code diff.

| Version | Change |
| - | - |
| 0.7.40 | `LocalShellBackend.execute` runs the command with `subprocess.Popen` and its own reader instead of `subprocess.run`; a timeout keeps the output printed so far (`Output before the timeout:`) and says when the command may still be running; a timeout, interruption or async cancel kills the process group on POSIX (only the shell on Windows); `aexecute` cancellation cleans up the process within a 1 s grace period; `warn_deprecated` passes `stacklevel` to `langchain_core` instead of re-emitting through `warnings.catch_warnings` (which raced across threads); provider and harness profile plugins come from one entry-point scan ([[backends]], [[models]]) |

## Changes 0.7.44 to 0.7.54

Code files changed between the 0.7.44 and 0.7.54 wheels (`diff -rq`): `_version.py`, `_excluded_middleware.py`, `graph.py`, `backends/composite.py`, `context_hub.py`, `filesystem.py`, `langsmith.py`, `protocol.py`, `sandbox.py`, `state.py`, `store.py`, `utils.py`, `middleware/_blob_offload.py`, `_prompt_caching.py`, `async_subagents.py`, `filesystem.py`, `skills.py`, `subagents.py`, `summarization.py`, `profiles/_builtin_profiles.py`, and two new files, `profiles/harness/_openai_gpt_6_1_sol.py` and `_fireworks_kimi_k3p1_pro.py`. Versions are from the changelog; the wheels in between were not diffed one by one.

| Version | Change |
| - | - |
| 0.7.45 | Built-in harness profiles for `openai:gpt-6.1-sol` and `fireworks:accounts/fireworks/models/kimi-k3p1-pro` rewrite the `task` and general-purpose descriptions for selective delegation ([[models]]) |
| 0.7.45 | A `skills` source that itself holds a `SKILL.md` loads as one skill ([[skills]]) |
| 0.7.45 | The output reservation in the summarization input budget is capped at a quarter of `max_input_tokens` when `max_tokens` fills the whole budget ([[summarization]]) |
| 0.7.45 | A provider's rejection of media is recovered for any tool result, not only `read_file`; offloaded blob references live in the block's `extras` ([[filesystem-tools]], [[backends]]) |
| 0.7.45 | Async subagent task checks read the remote thread with a slim `threads.search` instead of downloading its state ([[async-subagents]]) |
| 0.7.46 | Profile `excluded_middleware` entries shared with the main profile are validated once, against the main stack, not per declarative subagent ([[middleware]]) |
| 0.7.46 | The `read_file` description drops its pagination sentence ([[filesystem-tools]]) |
| 0.7.47 | `grep` gains `ignore_case` on the tool, `BackendProtocol.grep` and every built-in backend; backends without the parameter are searched case-sensitively ([[filesystem-tools]], [[backends]]) |
| 0.7.47 | Blob offload keeps an `image_url` block's `detail`; the first history offload of a thread skips the download of a file that cannot exist yet ([[backends]], [[summarization]]) |
| 0.7.48 | `SkillsMiddleware.format_skills_locations` and `format_skills_list` are public override points ([[skills]]) |
| 0.7.49 | Minimum `langgraph` and `langsmith` raised |
| 0.7.50 | `OpenAIPromptCachingMiddleware` is added when `langchain-openai` provides it; it caches only Claude on the LangSmith LLM Gateway Responses endpoint ([[middleware]]). Minimums raised "to exclude orjson" |
| 0.7.51 | Automatic summaries reuse the agent's request (`SummarizationMiddleware(reuse_agent_prompt=True)`); the skills prompt tells the model to resolve relative paths against the skill's directory and adapts its script line to the backend ([[summarization]], [[skills]]) |
| 0.7.52 | No system message when the final system prompt is empty, for the main agent and for subagents ([[create-deep-agent]]) |
| 0.7.53 | The summary call no longer uses the deprecated `internal_call_metadata()` |
| 0.7.54 | `truncate_args_settings` defaults to `{"trigger": None}`: old `write_file` / `edit_file` arguments are not shortened ([[summarization]]) |
| 0.7.54 | `edit_file` matches LF `old_string` against CRLF files and writes all-CRLF files back as CRLF; grep results drop `\r` ([[filesystem-tools]]) |
| 0.7.54 | A `mode="fork"` subagent gets the parent's `AsyncSubAgentMiddleware`; it cannot start or see async tasks, and its own `AsyncSubAgentMiddleware` raises `ValueError` ([[subagents]]) |
| 0.7.54 | An oversized human message is offloaded even when notification messages follow it ([[filesystem-tools]]) |
| 0.7.54 | Local `grep` with ripgrep searches hidden files and directories, applies ignore files outside git repositories, skips `.git`/`.hg`/`.svn`/`.jj`, and keeps results when some paths are unreadable; the Python fallback walks like `glob` ([[filesystem-tools]]) |
| 0.7.54 | Glob: the sandbox script lets a leading `*` match nothing before a dot (`*.env` matches `.env`); the tool description says the same for every backend, which `FilesystemBackend` did not do in a probe; the local walk skips dot-directories the pattern cannot match ([[filesystem-tools]]) |
| 0.7.54 | The `execute` description no longer forbids shell `find` / `grep`; the `ls` description is one line ([[filesystem-tools]]) |
| 0.7.54 | `validate_path` rejects a NUL character; `LangSmithSandbox` uses `AsyncSandboxes` (`langsmith>=0.18.0`) ([[backends]], [[sandboxes]]) |

Upstream docs in the same period (fetched 2026-12-21): event streaming (`stream_events` v3) is deprecated in favour of `stream()` with `version="v2"` ([[streaming]]); Managed Deep Agents is renamed LangSmith Managed Agents and its pages moved to `managed-agents-*` ([[managed]]); `langsmith.sandbox.Sandboxes` replaces `SandboxClient` in every example ([[sandboxes]]); A2A gains `A2A-Version` negotiation on Agent Server 0.19.0 ([[protocols]]).

## Changes 0.7.42 to 0.7.44

Code files changed between the 0.7.42 and 0.7.43 wheels: `_version.py`, `middleware/filesystem.py` (`_FS_WCMATCH_FLAGS` gains `DOTGLOB`), `middleware/memory.py` (`_strip_html_comments` skips code). Between 0.7.43 and 0.7.44: `_version.py`, `middleware/filesystem.py` (`FilesystemPermission.__post_init__` validation, `DEFAULT_READ_LIMIT = 1000`, every tool result offloaded), `middleware/_blob_offload.py` (`_inline_payload` reads `base64` and `data:` URLs, including OpenAI-style `image_url` blocks), `middleware/skills.py` (prompt text), `backends/sandbox.py` (log levels). Probe on 0.7.44, 2026-12-02: a `/**` write deny returns `deny` for `/.x`, `/memories/.x.md` and `/a/.b/c`; with `allow /memories/**` first, `/memories/.x.md` is allowed and `/.x` denied; `operations="read"` raises `TypeError`, `[]`, `["exec"]` and `mode="block"` raise `ValueError`; `DEFAULT_READ_LIMIT` is 1000; comment syntax inside a code span and a fenced block survives `_strip_html_comments`. Re-run on 0.7.44 / langgraph 1.2.25 / langchain 1.5.2 / langchain-core 1.8.5: `check_recipes.py` PASS 10/10, `check_persistence.py` passes 1 and 2 on SQLite, the starter's tests 6 passed.

| Version | Change |
| - | - |
| 0.7.43 | Permission patterns match leading-dot segments (`BRACE \| GLOBSTAR \| DOTGLOB`) in every check: `_check_fs_permission`, bulk-result filtering, interrupt predicates and recursive `delete`. The `glob` tool's discovery still skips dotfiles unless the pattern names them ([[permissions]]) |
| 0.7.43 | `MemoryMiddleware` keeps `<!-- -->` inside inline code and fenced blocks; an unclosed fence runs to the end of the file ([[memory]]) |
| 0.7.44 | `read_file` default `limit` 1000 lines (video window 1000 s) ([[filesystem-tools]]) |
| 0.7.44 | `offload_binary_content=True` offloads inline media from every tool result as it returns, and treats base64 `data:` URLs as inline media; the missing-blob text no longer names `read_file` ([[backends]]) |
| 0.7.44 | `FilesystemPermission` validates `mode` and `operations` at construction ([[permissions]]) |
| 0.7.44 | The skills system prompt says to read the whole `SKILL.md`, paging with `offset`/`limit` if truncated ([[skills]]) |

## Changes 0.7.41 to 0.7.42

Code files changed between the 0.7.41 and 0.7.42 wheels: `_version.py`, `graph.py` (docstrings only), `backends/utils.py` (surrogates), `middleware/filesystem.py` (`glob`), `middleware/skills.py`, `middleware/_skill_tools.py` and the new `middleware/_tool_disclosure.py` (the disclosure code moved, same order and result), `middleware/subagents.py` (docstring), `profiles/harness/_nvidia_nemotron_3_ultra.py`. Re-run on 0.7.42 / langgraph 1.2.24 / langchain 1.5.2 / langchain-core 1.8.5, 2026-11-26: `check_recipes.py` PASS 10/10, `check_persistence.py` passes 1 and 2 on SQLite, the starter's tests 6 passed.

## Changes 0.7.40 to 0.7.41

Code files changed between the 0.7.40 and 0.7.41 wheels: `_version.py`, `graph.py` (imports `_messages_delta_reducer` from `langgraph.graph.message`), `middleware/filesystem.py` (two tool descriptions); removed `_messages_reducer.py`. No behaviour change in the recipes: `check_recipes.py` PASS 10/10 and `check_persistence.py` passes 1 and 2 on SQLite, on 0.7.41 / langgraph 1.2.24 / langchain 1.5.2 / langchain-core 1.8.4, 2026-11-25.

## Earlier milestones

- 0.5.2: filesystem permissions; `StateBackend.upload_files`.
- 0.5.3: `model=None` deprecated (removal 1.0.0); structured output for subagents.
- 0.5.4: harness + provider profiles API (beta); built-ins for OpenAI Codex and Anthropic; `MemoryMiddleware` cache breakpoint.
- 0.5.7: OpenRouter ignores Azure upstream by default; GP subagent inherits parent permissions.
- 0.6.0: experimental `CodeInterpreterMiddleware` (QuickJS) ([[interpreters]]); `stream_events(version="v3")` ([[streaming]]).
- 0.6.2: `system_prompt` override slot on memory, skills, summarization.
- 0.6.5: `RubricMiddleware`. 0.6.6: `state_schema=` param. 0.6.7: `DeepAgentState` exported.
- 0.6.8: `mode="interrupt"` permissions; dropped public `SubagentRunStream`, `AsyncSubagentRunStream`, `SubagentTransformer`.
- 0.6.9: configurable subagent `response_format`.
- 0.6.12: Bedrock prompt caching (`deepagents[aws]`).

## Deprecations pending

- `model=None` / `get_default_model()` -> removal 1.0.0.
- `deepagents.graph.BASE_AGENT_PROMPT` -> removal 0.9.0.
- Legacy large-result preview templates (0.7.18) on a deprecation path.

## Public API map

Top-level `from deepagents import ...` (`__all__`): `create_deep_agent`, `DeepAgentState`, `SubAgent`, `CompiledSubAgent`, `SubAgentMiddleware`, `AsyncSubAgent`, `AsyncSubAgentMiddleware`, `FilesystemMiddleware`, `FilesystemPermission`, `FsToolName`, `MemoryMiddleware`, `RubricMiddleware`, `HarnessProfile`, `HarnessProfileConfig`, `GeneralPurposeSubagentProfile`, `register_harness_profile`, `ProviderProfile`, `register_provider_profile`, `__version__`.

| Module | Key symbols | Page |
| - | - | - |
| `deepagents.graph` | `create_deep_agent`, `DeepAgentState`, `get_default_model` (deprecated), `BASE_AGENT_PROMPT` (deprecated) | [[create-deep-agent]] |
| `deepagents.middleware` | `FilesystemMiddleware`, `SubAgentMiddleware`, `AsyncSubAgentMiddleware`, `TaskEvent`, `SkillsMiddleware`, `SkillToolResolver`, `MemoryMiddleware`, `SummarizationMiddleware`, `SummarizationToolMiddleware`, `create_summarization_tool_middleware`, `UnsupportedContentMiddleware`, `RubricMiddleware` (+ rubric types), `SkillMetadata`, `DEEPAGENTS_DEFAULT_SUMMARY_PROMPT` | [[middleware]] |
| `deepagents.middleware.summarization` | `create_summarization_middleware`, `compute_summarization_defaults`, `TruncateArgsSettings`, `TriggerClause` | [[summarization]] |
| `deepagents.middleware.patch_tool_calls` | `PatchToolCallsMiddleware` (not re-exported) | [[middleware]] |
| `deepagents.middleware.filesystem` | tool schemas (`ReadFileSchema`, `GrepSchema`, ...), `FilesystemState` | [[filesystem-tools]] |
| `deepagents.middleware.subagents` / `async_subagents` | `SubAgent`, `CompiledSubAgent`, `TaskToolSchema`, `AsyncTask`, async tool schemas | [[subagents]], [[async-subagents]] |
| `deepagents.middleware.skills` / `memory` | `SkillsState`, `MemoryState` | [[skills]], [[memory]] |
| `deepagents.backends` | `StateBackend`, `FilesystemBackend`, `LocalShellBackend`, `StoreBackend`, `CompositeBackend`, `ContextHubBackend`, `LangSmithSandbox`, `BackendProtocol`, `BackendConsumer` (0.7.36), `NamespaceFactory` | [[backends]] |
| `deepagents.backends.protocol` / `sandbox` | `SandboxBackendProtocol`, `BaseSandbox`, `ExecuteResponse`, result types (`ReadResult`, `WriteResult`, `EditResult`, `DeleteResult`, `LsResult`, `GrepResult`, `GlobResult`, `FileInfo`) | [[backends]] |
| `deepagents.backends.utils` | `create_file_data`, `file_data_to_string`, path helpers | [[backends]] |
| `deepagents.profiles` (beta) | profile classes and registrars (`HarnessProfile`, `ProviderProfile`, `register_*`) | [[models]] |
| `deepagents.profiles.provider` (beta) | `apply_provider_profile`, `get_provider_profile` (not exported from `deepagents.profiles`) | [[models]] |
| `deepagents._models` | `resolve_model`, `get_model_identifier`, `get_model_provider`, `model_matches_spec`, `is_bedrock_model` | [[models]] |

Also documented in the reference: the Nemotron middleware classes (`NemotronToolCallShim`, `FinalAnswerGuardMiddleware`, ...) and video helpers (`extract_video_frames`, `VideoExtractionError`) ([[multimodal]]).

## Gotchas

- Code written for <0.7 that relied on `write_todos`, the base prompt, `write_file` refusing overwrites, or `virtual_mode=False` default silently changes behaviour on 0.7.x.
- README/METADATA quickstart uses `model="openai:gpt-6-astra"`; any tool-calling model works but check the provider package is installed (`langchain-openai` is not a dependency).
- `deepagents.profiles` is explicitly beta: minor changes possible in minor releases.
- The changelog's 0.5.4 note mentions Codex `apply_patch`/`shell_command` conventions; the Codex profile (unchanged through 0.7.40) only has a prompt suffix + `TodoListMiddleware`.

## Sources

- `../sources/package/deepagents-0.7.54.dist-info/METADATA`
- `../sources/package/deepagents/backends/protocol.py`
- `../sources/docs/github/deepagents-CHANGELOG.md`
- `../sources/docs/oss/python/reference/deepagents-python.md`
- `../sources/package/deepagents/__init__.py`
- `../sources/package/deepagents/_version.py`
- `../sources/package/deepagents/middleware/__init__.py`
- `../sources/package/deepagents/backends/__init__.py`
- `../sources/package/deepagents/graph.py`
- `../sources/package/deepagents/backends/local_shell.py`
- `../sources/package/deepagents/profiles/_builtin_profiles.py`
- `../sources/package/deepagents/_api/deprecation.py`

## See also

- [[index]]
- [[harness]]
- [[create-deep-agent]]
- [[middleware]]
- [[models]]
