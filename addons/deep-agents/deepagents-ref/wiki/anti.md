---
title: Anti — wrong mental models and stale doc examples
id: anti
type: rule
status: code
product: all
keywords: anti-patterns, wrong mental model, stale docs, doesn't work, TypeError, StoreBackend namespace, backend lambda, write_todos missing, virtual_mode, task args, pre-0.7 docs, common mistakes, breaking changes
read_when: Read when a doc example raises an error or an answer feels off, before recommending any 0.7 API from memory.
updated: 2026-12-21
---

# Anti — wrong mental models and stale doc examples

If an answer does one of these, it has gone wrong. Most come from pre-0.7 docs, the README, or training memory. Checked against 0.7.54 source (the docs-table rows were re-run or re-read on 2026-12-21); code wins.

## Things the docs still show that break in 0.7.54

| Doc shows | Reality | Page |
|---|---|---|
| `backend=lambda rt: CompositeBackend(default=StateBackend(rt), …)` | `TypeError` — factories removed; `StateBackend()` takes no args | [[backends]] |
| `StoreBackend()` with no args, namespace falls back to `assistant_id` | `namespace=` is keyword-required | [[backends]] |
| `FilesystemBackend` `virtual_mode=False` default | Default is `True` (also `LocalShellBackend`) | [[backends]] |
| Prompts that say "use write_todos" with no `TodoListMiddleware` | The tool does not exist | [[planning]] |
| `task(name=…, task=…)` | Args are `description`, `subagent_type` | [[subagents]] |
| `glob` tool description and docstrings (0.7.54): "`*.env` matches `.env` as well as `prod.env`" | True in the sandbox glob script. `FilesystemBackend` returned only `/prod.env` for `*.env` in a probe (Windows, wcmatch 13.0.2, 2026-12-21). Name dot-files exactly: `.env` | [[filesystem-tools]] |
| Frontend sandbox page: `backend=lambda _runtime: get_or_create_sandbox_for_thread(...)` and `LangSmithSandbox.create()` | `TypeError` (factories removed); `create` does not exist. Build the sandbox in an async graph factory | [[frontend]], [[sandboxes]] |
| "`execute` returns an error on non-sandbox backends" (the package's own `execute` tool description, `middleware/filesystem.py`; the 2026-11-18 docs no longer say it) | It is removed from the tool list | [[filesystem-tools]] |
| Prompt order: memory then skills | Your prompt, then your middleware's text, then the skills index, then memory (Skills sits after your middleware since 0.7.29) | [[middleware]] |
| `LangSmithSandbox.create()` | Does not exist; wrap an existing sandbox | [[sandboxes]] |
| Blob offload: "set `artifacts_root` on the middleware" | `FilesystemMiddleware` has no such argument; the `blobs/` root follows `CompositeBackend(artifacts_root=...)` | [[backends]] |
| Customization: a `FilesystemMiddleware` in `middleware=` "won't inherit the ... `permissions=` passed to `create_deep_agent()`" | Since 0.7.31 an unconfigured replacement inherits them, and different non-empty rules raise `ValueError` (it still does not inherit `backend=`). Code wins | [[middleware]] |
| Content-builder pin `deepagents>=0.3.5,<0.4.0` | Stale | [[tutorials]] |
| Backends migration note: the factory pattern "still works at runtime and emits a deprecation warning" | `FilesystemMiddleware.__init__` raises `TypeError` for a factory since 0.7 | [[backends]] |
| `deepagents deploy`, `deepagents.toml`, `agent.json` (upstream `examples/deploy-*`) | **Deprecated.** They come from `deepagents-cli` (last release 0.3.0, 2026-08-24; PyPI: "DEPRECATED … Use Managed Deep Agents", the product now called LangSmith Managed Agents). Use `mda` ([[managed]]) or self-host ([[production]]). Checked 2026-09-30 | [[managed]] |

## Wrong mental models

- **"Use `stream_events(version="v3")` and `stream.subagents` for new code."** Deprecated since the 2026-12-21 docs (it warns on langgraph 1.3.5) and due for removal. Use `agent.stream(..., subgraphs=True, version="v2")`; subagent parts have a `tools:` segment in `chunk["ns"]`, and tool progress is the `"tools"` stream mode: [[streaming]].
- **"`create_deep_agent(model_provider=…, temperature=…)`."** No such parameters; build the model with `init_chat_model`. The customization docs showed it until 2026-12-21: [[models]].
- **"The model always gets a system message."** Not since 0.7.52: with no prompt text from you, a profile, skills or memory, none is sent. Middleware that assumes `request.system_message` is set must handle `None`: [[create-deep-agent]].
- **"Old `write_file` content is clipped out of history."** Not by default since 0.7.54 (`truncate_args_settings={"trigger": None}`); pass your own settings to `SummarizationMiddleware` if you relied on it: [[summarization]].
- **"A summary is a separate cheap request."** Since 0.7.51 an automatic summary continues the agent's own request (same prompt and tools, cached prefix) unless `summarizer=` is set or `reuse_agent_prompt=False`: [[summarization]].
- **"My `SkillsMiddleware` subclass replaces the default."** Only if its `name` is `"SkillsMiddleware"`; a subclass reports its own class name, runs beside the default and fails with `InvalidUpdateError` when `skills=` is also passed: [[skills]].
- **"A fork can start background tasks."** A `mode="fork"` subagent sees the async tools (0.7.54) but `start_async_task` refuses and the parent's tasks are not visible to it: [[subagents]].
- **"A fork's own `system_prompt` is appended to the inherited system prompt."** True before 0.7.35 only. Since 0.7.35 the fork keeps the parent's system prompt unchanged and gets its own instructions in the task message (`_FORK_INSTRUCTIONS_KEY`, `middleware/subagents.py`), so a `wrap_model_call` looking for them in `request.system_message` finds none. The subagents docs say so since the 2026-11-25 fetch, and `create_deep_agent`'s docstring since 0.7.42 ("its own `system_prompt` is sent with the task", `../sources/package/deepagents/graph.py:486-488`); the 0.7.35 to 0.7.41 docstring still said "is appended": [[subagents]].
- **"Wrap a subagent in `.with_retry()` to retry it."** A retried compiled subagent is invoked, not streamed, so after a retry the `task` message's `artifact["checkpoint_ns"]` names the failed run (0.7.36+). Retry `task` with `ToolRetryMiddleware` instead: [[fault-tolerance]].
- **"Seed `/memories/AGENTS.md` in the store."** The agent reads key `/AGENTS.md`: `CompositeBackend` strips the route prefix, so the seed is never found. The memory docs fixed their examples on 2026-11-18; older copies and training memory still show it: [[memory]].
- **"Read async notifications from `additional_kwargs[\"deepagents_notification\"]`."** That key is deprecated (still written in 0.7.40). Read `get_notification_metadata(message)` from `langchain_core.messages`; the 2026-11-18 docs do: [[async-subagents]].
- **"It remembers across restarts."** Only with a durable checkpointer and store. `InMemorySaver` / `InMemoryStore` / nothing = gone — [[persistence]].
- **"Memory edits apply immediately."** `memory=` loads once per thread; setting `memory_contents=None` shows `(No memory loaded)` — [[memory]].
- **"Subagents get my middleware / memory / system prompt."** Isolated subagents don't. Only a `mode="fork"` subagent gets them: memory, the parent's `middleware=`, and the parent's system prompt unchanged (since 0.7.35; its own `system_prompt` goes in the task message). GP subagent inherits skills, custom ones don't — [[subagents]], [[middleware]].
- **"Omit `tools` on a subagent → it gets none."** It gets all parent custom tools; `"tools": []` for none — [[subagents]].
- **"Permissions sandbox the agent."** File tools only; not `execute`, custom or MCP tools — [[permissions]].
- **"`read_file` reads 2000 lines."** Tool default 1000 since 0.7.44 (100 before) — [[filesystem-tools]].
- **"`grep` takes a regex."** Literal substring, 1000-match cap; `ignore_case=True` since 0.7.47 — [[filesystem-tools]].
- **"Local `grep` skips dot-files."** Not since 0.7.54 when ripgrep is installed: it searches hidden files and directories, honours ignore files and skips `.git`, `.hg`, `.svn`, `.jj` — [[filesystem-tools]].
- **"`execute` status success = exit 0."** Check `artifact["exit_code"]` — [[sandboxes]].
- **"`LocalShellBackend` inherits my env."** Empty env, no `PATH` — [[sandboxes]].
- **"A `LocalShellBackend` timeout stops the command."** On Windows it stops only the shell; what the shell started keeps running (0.7.40 says so in the timeout message; probe 2026-11-19). On POSIX the process group is killed, but a `setsid` child escapes. A retry can start a second copy: [[backends]].
- **"`skills=` must point at the parent of the skill folders."** True through 0.7.44 (a skill folder loaded zero skills silently). Since 0.7.45 a source that itself holds a `SKILL.md` loads as that one skill — [[skills]].
- **"My middleware sees the skills."** Since 0.7.29 `SkillsMiddleware` runs after your middleware and profile extras, so your `before_model` / `wrap_model_call` doesn't see freshly loaded `skills_metadata` or the skills prompt section. Replace `SkillsMiddleware` by name instead. See [[middleware]], [[skills]].
- **"`include_tools: [a, b]` works."** It must be a space-separated string; a YAML list matches no tool. See [[skills]].
- **"Swap in my own `SummarizationMiddleware()`."** Loses model-aware defaults (trigger `None`) — [[summarization]].
- **"A replacement `FilesystemMiddleware` keeps my `backend=`."** Overrides replace, not merge. Only `permissions` carry over (0.7.31+): an unconfigured replacement inherits the agent's rules, and different non-empty rules raise `ValueError`. See [[middleware]].
- **"A refusal is just the final answer."** Since 0.7.33 `ModelRefusalMiddleware` raises `ModelRefusalError` on a `refusal` block; a subagent refusal comes back to the parent as a `task` notice. Catch it, add `ModelFallbackMiddleware`, or exclude `"ModelRefusalMiddleware"`. See [[middleware]].
- **"`interrupt_on={'task': True}` gates all delegation."** Interpreter `task()` bypasses it; gate `eval` — [[dynamic-subagents]].
- **"Stream shows subagents."** Only with `subgraphs=True` — [[streaming]].
- **"Use `langchain-mcp-adapters`."** Docs now use `langchain.mcp.MCPAdapter` — [[mcp]].
- **"Model name without provider is fine."** Works, but no harness profile applies — [[models]].
- **"Sync `invoke` with a URL-less `AsyncSubAgent`."** ASGI transport needs `ainvoke`/`astream` — [[async-subagents]].
- **"Rubric `model` is optional."** Required keyword — [[rubric]].
- **Namespace ids with spaces or `/`.** `ValueError`; allowed `^[A-Za-z0-9\-_.@+:~]+$` — [[backends]].

## Symptom → cause (debugging)

| Symptom | Check first, in order | Page |
|---|---|---|
| Bedrock or Fireworks prompt caching not applied after installing `langchain-aws` / `langchain-fireworks` in a running process | Since 0.7.37 the lookup is cached per process: restart it | [[middleware]] |
| Memory **and** conversation gone after restart | 1. `InMemorySaver` / `InMemoryStore` or none at all. 2. A new `thread_id` each launch (persist it per workspace). 3. Relative SQLite path + a different cwd means empty DBs. | [[persistence]] |
| Preference gone after restart, chat still there | 1. The agent never wrote it (`store.get(ns, "/AGENTS.md")`, not the model's words). 2. It wrote outside `/memories/`, i.e. to per-thread state. 3. The namespace changed (unstable `workspace_id`, `context=` not passed). | [[memory]] |
| Memory-tab edit ignored in the same chat | `memory=` frozen per thread. Use `FreshMemory`, a new thread, or a `read_file` nudge. | [[agent-setup]] |
| UI shows empty memory, agent sees it | UI reads `/memories/x.md`; the key is `/x.md` (prefix stripped). Or the UI namespace differs. | [[agent-setup]] |
| `(No memory loaded)` in the prompt | File missing at that key, or seeded with the prefixed key | [[memory]] |
| `TypeError` at build: backend factories removed | `backend=lambda rt: …` or `StateBackend(rt)`. Pass instances. | [[backends]] |
| `ValueError: Namespace component … disallowed characters` | A display name (spaces) used as an id. Slugify. | [[agent-setup]] |
| `NotImplementedError` at build with `permissions=` | Execute-capable backend with non-route-scoped permission paths | [[permissions]] |
| `permission denied for write on /memories/...` | 1. A blanket `deny write /**` without `allow /memories/**` before it (writable memory wanted). 2. None: the agent is read-only on purpose. | [[agent-setup]] |
| A "read-only" agent still writes `/memories/.x.md`, `/a/.b/c` or `/.x` | `deepagents` 0.7.42 or older: there `**` and `*` skip path segments that start with `.`, and an unmatched path is allowed. Upgrade to 0.7.43+ (`DOTGLOB`), or refuse `write_file`, `edit_file` and `delete` in a `wrap_tool_call` / `awrap_tool_call` middleware on the agent and on every subagent | [[permissions]] |
| Model never plans / "write_todos not found" | No `TodoListMiddleware()` | [[planning]] |
| Subagent ignores retries/limits | Middleware isn't inherited; add it to the subagent spec | [[subagents]] |
| Stream dies with the tool's exception; Trace shows nothing | Raising tools kill the stream; add a `wrap_tool_call` catcher | [[streaming]] |
| `psycopg.InterfaceError: … cannot use the 'ProactorEventLoop'` | Windows + async Postgres: set `WindowsSelectorEventLoopPolicy` | [[persistence]] |
| `NotImplementedError: The SqliteSaver does not support async` | Sync saver used with `ainvoke`; use `AsyncSqliteSaver` | [[persistence]] |
| Fake model: `NotImplementedError` in `bind_tools` / `StopIteration` | Subclass to return `self`; script one item per model call | [[testing]] |
| `edit_file` on an image or PDF: `Cannot edit binary files with text replacements.` | Binary (base64) file in State/Store backend (0.7.29). Overwrite it or upload a new file | [[backends]] |
| `permission denied ... (resolves to X)` or `Error: cannot resolve <path>` | A symlink target is denied, or the path loops or escapes the root (0.7.25, `FilesystemBackend`) | [[permissions]] |
| Sandbox `grep` finds nothing under `.git` | `BaseSandbox.grep_exclude_dirs` defaults to `(".git",)` (0.7.25) | [[sandboxes]] |
| `InvalidUpdateError` after parallel `task` calls | Subagents changed the same custom state key, which has no reducer | [[subagents]] |
| `ValueError: FilesystemMiddleware permissions conflict with the agent permissions` | Your replacement `FilesystemMiddleware(permissions=...)` differs from `create_deep_agent(permissions=...)`; use the same rules or omit them on the middleware (0.7.40; before 0.7.31 the agent's rules were silently dropped) | [[middleware]] |
| Main agent sees unexpected user-role messages | Async subagent task notifications (notification metadata `lc_source == "async_subagent"`, read with `get_notification_metadata`; the old `additional_kwargs["deepagents_notification"]` is deprecated); they only arrive on the async path | [[async-subagents]] |
| `ModelRefusalError` from `invoke` | The model returned a `refusal` block; since 0.7.33 that raises instead of ending the run | [[middleware]] |
| `compact_conversation` result has `status="error"` | Summary generation failed (`Compaction failed: ...`, 0.7.33+); history is unchanged | [[summarization]] |
| Model string works but profile behaviour is missing | No `provider:` prefix, or a model instance was passed | [[models]] |

## Deep Agents Code

- `OPENAI_API_KEY=… dcode` does not beat a key stored via `/auth`; `DEEPAGENTS_CODE_`-prefixed does — [[dcode-config]].
- Subagent `AGENTS.md` frontmatter honours only `name`, `description`, `model` — [[dcode-extending]].

## LangSmith Managed Agents (was Managed Deep Agents)

- Passing `system_prompt`, `skills`, `memory`, `backend`, `store`, `checkpointer` to `define_deep_agent`: `mda build` passes, `mda dev` fails — [[managed-project]].
- Three older doc mistakes are fixed in the docs of 2026-12-21, but older copies and training memory still carry them: schedules do fire under `mda dev` (since 0.9.3; `--no-schedules` turns them off); shell variables win over the project `.env` (since 0.10.0); and after authorizing Slack you do not press Enter, the CLI waits by itself. See [[managed-dev]], [[managed-channels]].
- Searching for "Managed Deep Agents" pages: the product and its doc URLs were renamed (`managed-agents-*`); the CLI `mda`, the package `managed-deepagents` and `define_deep_agent` kept their names. See [[managed]].
- The migrate page still shows `define_memory(scope="agent")`; string scopes are rejected since 0.8.0. See [[managed-capabilities]].
- Agent memory is shared by every caller: a prompt-injection path, not private storage — [[managed-capabilities]].

## See also

- [[index]]
- [[constitution]]
