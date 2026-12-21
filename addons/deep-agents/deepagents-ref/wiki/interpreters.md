---
title: Interpreters (QuickJS CodeInterpreterMiddleware)
id: interpreters
type: how-to
status: sourced
product: sdk
keywords: interpreter, code interpreter, CodeInterpreterMiddleware, QuickJS, eval tool, JavaScript REPL, programmatic tool calling, PTC, ptc, langchain_quickjs, run code in loop, orchestrate tools in code, REPL, dynamic subagents
read_when: Read when the model should loop, batch or transform data in code without a shell, call tools or subagents from code (PTC), or when choosing between an interpreter and a sandbox.
updated: 2026-12-21
sources_hash: 0788adc49a41
---

# Interpreters (QuickJS CodeInterpreterMiddleware)

An in-process JavaScript (QuickJS on WebAssembly) REPL exposed to the model as an `eval` tool, used to loop, branch, transform data, and orchestrate tools or subagents in code so intermediate results never enter the model context. Beta.

## When to use (vs sandboxes)

| Need | Use |
| - | - |
| One or two simple calls | Normal tool calling ([[tools]]) |
| Pure in-memory JS: loops, retries, sorting/grouping/scoring data | Interpreter |
| Many tool calls orchestrated from code | Interpreter + PTC (`ptc=[...]`) |
| Fan-out over many items, verification, recursive analysis | Interpreter + `task()` ([[dynamic-subagents]]) |
| Shell, package installs, tests, OS filesystem | [[sandboxes]] |

Interpreters = code for composing tools and controlling what returns to the model ([[context-engineering]]). Sandboxes = code acting on an environment.

## Install and wire

```bash
pip install -U "deepagents[quickjs]"   # extra pins langchain-quickjs>=0.3.12 (0.7.40 METADATA); docs say >=0.3.0; Python >=3.11
```

```python
from deepagents import create_deep_agent
from langchain_quickjs import CodeInterpreterMiddleware

agent = create_deep_agent(
    model="anthropic:claude-sonnet-5",
    middleware=[CodeInterpreterMiddleware(ptc=["web_search"], mode="thread")],
)
```

`CodeInterpreterMiddleware` lives in `langchain_quickjs`, not in the `deepagents` package; it is passed through `middleware=` like any other [[middleware]]. Nothing in `deepagents` 0.7.40 source references it besides the `quickjs` extra.

## What the model gets

- Tool `eval` (rename via `tool_name`). The model writes JS; the runtime returns the value of the last expression plus captured `console.log/warn/error`.
- Top-level `await` works.
- No host filesystem, network, shell, package manager, or clock by default. Three bridges:
  - `tools.*` (PTC): allowlisted tools as async functions, names camelCased (`web_search` -> `await tools.webSearch({query: "..."})`), input object follows the tool schema.
  - `task({description, subagentType})`: dispatch configured [[subagents]] from code; on by default when the agent has subagents (`subagents=False` to disable).
  - `fs` (opt-in, `fs=True` or `fs=backend`): a Node-style `fs` global over the agent's backend. See "Files (`fs`)" below.
- Without `fs`, file access inside the interpreter is only by putting built-in file tools in the PTC allowlist (e.g. `ptc=["read_file", "grep"]`, see [[filesystem-tools]]).

```js
const topics = ["retrieval", "memory", "evaluation"];
const results = await Promise.all(topics.map(t => tools.webSearch({ query: `${t} best practices` })));
results.join("\n\n");
```

```js
const reviews = await Promise.all(["src/auth.ts", "src/routes/api.ts"].map(path =>
  task({ description: `Review ${path} for authentication issues`, subagentType: "reviewer" })));
reviews.join("\n\n");
```

## Files (`fs`)

Added in the docs fetched 2026-11-25. Needs `langchain-quickjs>=0.4.0`. The `deepagents[quickjs]` extra in 0.7.54 pins `langchain-quickjs>=0.4.3` (`../sources/package/deepagents-0.7.54.dist-info/METADATA`), so the extra is enough; on a deepagents pin of 0.7.40 or older the extra only asked for `>=0.3.12` and you had to pin it yourself.

```python
from deepagents import create_deep_agent
from langchain_quickjs import CodeInterpreterMiddleware

agent = create_deep_agent(
    model="anthropic:claude-sonnet-5",
    middleware=[CodeInterpreterMiddleware(fs=True)],
)
```

- `fs=True` uses the backend `create_deep_agent` gives its file tools: the same files `read_file` and `write_file` see. With another factory such as `create_agent`, pass the backend itself: `CodeInterpreterMiddleware(fs=backend)`.
- One middleware instance with `fs=True` cannot serve agents with different backends; make one per agent.
- All functions are async (like `fs/promises`; `fs.promises` has the same ones): `fs.readFile(path)` (whole file as a string), `fs.writeFile(path, text)` (create or replace, makes parent dirs), `fs.readdir(dir)` (entry names), `fs.access(path)` (rejects with `ENOENT` if missing), `fs.rm(path, { recursive, force })` (a directory needs `recursive: true`; `force: true` ignores a missing path).
- UTF-8 text only. Failures throw Node errors with a `code` (`ENOENT`, `EISDIR`, `EACCES`). `readFileSync` and other sync functions, `stat`, `glob`, `mkdir` and `appendFile` throw `ERR_METHOD_NOT_IMPLEMENTED`; `require` does not exist. A file too big for `memory_limit` ends the `eval` with a `MarshalError`.

```js
const names = await fs.readdir("/reports");
const totals = {};
for (const name of names) {
  const { region, revenue } = JSON.parse(await fs.readFile(`/reports/${name}`));
  totals[region] = (totals[region] ?? 0) + revenue;
}
await fs.writeFile("/summary/totals.json", JSON.stringify(totals));
totals;
```

## Configuration (`CodeInterpreterMiddleware` kwargs, per docs)

| Kwarg | Default | Meaning |
| - | - | - |
| `memory_limit` | `64 * 1024 * 1024` | QuickJS heap cap per thread |
| `timeout` | `5.0` | Seconds per `eval` call |
| `tool_name` | `"eval"` | Tool name shown to the model |
| `capture_console` | `True` | Include console output in the result |
| `max_result_chars` | `40000` | Truncate result/error/stdout text. The docs said `4000` until the 2026-12-21 fetch; `langchain-quickjs` 0.4.3 has `_DEFAULT_MAX_RESULT_CHARS = 40_000` (wheel read 2026-12-21) |
| `ptc` | `None` | Allowlist of tool names or `BaseTool` instances; `None` = PTC off |
| `max_ptc_calls` | `256` | Max `tools.*` calls per `eval`; `None` only if trusted |
| `subagents` | `True` | Expose `task()` when subagents exist |
| `fs` | `None` | Node-style `fs` global over a backend; `True` = the backend from `create_deep_agent` (`langchain-quickjs>=0.4.0`) |
| `mode` | `"thread"` | `"thread"`, `"turn"`, or `"call"` persistence |
| `max_snapshot_bytes` | `None` (= `memory_limit`) | Drop larger snapshots |

## Persistence modes

- `"thread"` (default): state survives across `eval` calls and turns. Snapshot restored at turn start, written to graph state at turn end (not between evals in a turn). No checkpointer needed for cross-turn; add one for durable threads / time travel ([[persistence]]).
- `"turn"`: shared within one turn, reset next turn.
- `"call"`: fresh REPL every `eval`.
- Snapshots keep serializable data only; functions/classes become inaccessible (`Value for 'fn' was not restored because it is not serializable (type: function).`). Restoring a snapshot never undoes side effects of PTC tool calls.

## Security

- QuickJS compiled to WebAssembly (via `quickjs-rs`), running in the host process on `wasmtime`. Per the current docs the WebAssembly sandbox is the isolation boundary: JS cannot read or write host memory, and each LangGraph thread gets its own instance. A `wasmtime` bug is the remaining way out, so keep `wasmtime` updated, and for hostile multi-tenant workloads still run agents in isolated workers or containers. (The deepagents package has no code for it; this is docs only, `../sources/docs/oss/python/deepagents/interpreters.md`.)
- The sandbox contains the engine, not the capabilities: code can call every tool bridged into it and, with `fs`, reach every file the backend can.
- `fs` calls the backend directly, not the file tools, so [[permissions]] and `interrupt_on` approvals do not apply to it: interpreter code can read, write and delete anything the backend reaches. On `FilesystemBackend(virtual_mode=False)` or a local shell backend that is the host filesystem. Leave `fs` unset for agents that rely on permissions or approvals.
- The PTC allowlist is a permission boundary; do not bridge tools that spend money, mutate data, or reach arbitrary networks unless intended.
- PTC calls bypass the normal tool-call path, so `interrupt_on` approvals ([[human-in-the-loop]]) are **not** enforced for tools invoked from `eval`.

## Gotchas

- Status: the docs of 2026-12-02 dropped their "beta" warning, with no changelog entry about it; `langchain-quickjs` (0.4.3 on 2026-12-21) is still classed "3 - Alpha" on PyPI. Expect API and lifecycle changes between releases ([[versions]]).
- Default 5 s timeout and 4000-char result cap are small; long fan-outs over `task()` need a larger `timeout`.
- Interpreter code has no clock; `Date`-based logic needs an explicit time tool.
- Putting a HITL-guarded tool in `ptc` silently removes its approval gate. Setting `fs` does the same for file writes guarded by `interrupt_on` or `permissions=`.
- Snapshots live in graph state; large `thread`-mode state bloats checkpoints unless `max_snapshot_bytes` is set.
- The middleware is external; verify kwargs against your installed `langchain-quickjs`, since this page is docs-sourced.

## Sources

- `../sources/docs/oss/python/deepagents/interpreters.md`
- `../sources/package/deepagents-0.7.54.dist-info/METADATA`
- `../sources/package/deepagents/backends/state.py`

## See also

- [[index]]
- [[sandboxes]]
- [[dynamic-subagents]]
- [[subagents]]
- [[tools]]
- [[middleware]]
- [[human-in-the-loop]]
- [[persistence]]
- [[context-engineering]]
- [[filesystem-tools]]
- [[permissions]]
- [[versions]]
