---
title: Filesystem tools (ls, read_file, write_file, edit_file, delete, glob, grep, execute)
id: filesystem-tools
type: reference
status: code
product: sdk
keywords: filesystem tools, file tools, grep_exclude_dirs, offload_binary_content, ls, read_file, write_file, edit_file, delete, glob, grep, execute, FilesystemMiddleware, tool_token_limit_before_evict, large_tool_results, grep regex, read file limit, tool eviction, big tool output
read_when: Read when the agent's file tools behave unexpectedly, grep regex finds nothing, read_file truncates, a large tool result is evicted, or execute is missing or reports success on failure.
updated: 2026-12-21
sources_hash: e252c3f57928
---

# Filesystem tools (ls, read_file, write_file, edit_file, delete, glob, grep, execute)

The exact tools `FilesystemMiddleware` gives every deep agent, their arguments, output shapes and limits; read this before writing prompts, custom backends or tool-output assumptions.

## Quick reference

- Tools: `ls`, `read_file(file_path, offset=0, limit=1000)`, `write_file`, `edit_file(..., replace_all=False)`, `delete`, `glob`, `grep`, `execute(command, timeout=None)`.
- `read_file` default window is 1000 lines since 0.7.44 (100 through 0.7.43; the backend protocol's 2000 applies only to direct calls); output has a `@@ lines ... @@` header then verbatim lines, no line numbers.
- `grep` is literal substring, never regex; `ignore_case=True` (0.7.47+) matches without regard to case; `output_mode` is `files_with_matches` (default), `content` or `count`; cap `grep_max_count=1000`.
- `write_file` overwrites silently; `edit_file` needs exact unique `old_string` unless `replace_all=True`; read-before-edit is prompt text only.
- `execute` is hidden unless the backend (or Composite `default`) is a sandbox; `status` stays `success`, check `artifact["exit_code"]`.
- `grep` `content` lines over 2,000 chars (`GREP_LINE_CHAR_LIMIT`) show only a window around the match (0.7.33+).
- Tool results over `4 * tool_token_limit_before_evict` chars (80,000 default) go to `/large_tool_results/<tool_call_id>` with a head/tail preview.
- Eviction skips `ls, glob, grep, read_file, edit_file, write_file, delete`; latest HumanMessage over 200,000 chars is offloaded too.
- `**/*.ext` skips dot-directories; bare `*.ext` matches at any depth. A wildcard never matches a leading dot: write the dot (`.env`, `.github/**/*.yml`).
- `tools=[...]` without `"read_file"` raises `ValueError`; paths with `..`, leading `~`, drive letters or (0.7.54+) a NUL character are rejected.
- Sandbox `grep` skips `.git` by default (`BaseSandbox.grep_exclude_dirs`) and prefers `rg` when the sandbox has it. Local `grep` with ripgrep searches dot-files, honours ignore files and skips `.git`, `.hg`, `.svn`, `.jj` (0.7.54+).
- `edit_file` keeps a CRLF file CRLF (0.7.54+).

## Where they come from

`create_deep_agent` always adds `FilesystemMiddleware(backend=backend, custom_tool_descriptions=<profile overrides>, permissions=permissions)` to the main agent, the general-purpose subagent and each declarative subagent (see [[harness]], [[middleware]]). Tools act on the [[backends]] instance. Standalone use with `langchain.agents.create_agent`:

```python
from deepagents import FilesystemMiddleware  # also: deepagents.middleware.filesystem
FilesystemMiddleware(
    backend=None,                                  # -> StateBackend()
    system_prompt=None,                            # no built-in tool prose is added by default
    custom_tool_descriptions=None,                 # {"read_file": "...", ...}
    tool_token_limit_before_evict=20000,           # tokens (x4 chars); None disables eviction
    human_message_token_limit_before_evict=50000,
    max_execute_timeout=3600,                      # cap for per-call execute timeout
    grep_max_count=1000,                           # default match cap; None = unlimited
    tools=None,                                    # None/"all" or list[FsToolName]; must include "read_file"
    offload_binary_content=False,                  # 0.7.21+: keep binary payloads out of history (see backends)
    permissions=None,                              # 0.7.31+: list[FilesystemPermission] (see permissions)
)
```

`FsToolName = Literal["ls","read_file","write_file","edit_file","delete","glob","grep","execute"]` (exported from `deepagents`). Tools not in `tools=` are not created at all. Via `create_deep_agent`, hide tools with a `HarnessProfile(excluded_tools=frozenset({...}))` and replace their descriptions with `tool_description_overrides` (descriptions only: it is passed as `custom_tool_descriptions`, and nothing renames a tool) (see [[customization]]).

## Tool reference

All paths go through `validate_path`: normalized to leading `/`, forward slashes; `..` components, leading `~`, and Windows drive paths (`C:\...`) are rejected with `Error: ...`. Since 0.7.54 a path with a NUL character is rejected too (`Path contains a null character`, `validate_path` in `backends/utils.py`).

| Tool | Args (defaults) | Perm op | Result |
| - | - | - | - |
| `ls` | `path: str` | read | Newline list of entries (dirs end with `/`), denied paths filtered out. |
| `read_file` | `file_path: str`, `offset: int = 0`, `limit: int = 1000` | read | Header + verbatim lines, or multimodal block. |
| `write_file` | `file_path: str`, `content: str` | write | `Updated file /x`. Creates or fully overwrites. |
| `edit_file` | `file_path`, `old_string`, `new_string`, `replace_all: bool = False` | write | `Successfully replaced N instance(s) of the string in '/x'`. |
| `delete` | `file_path: str` | write | `Deleted /x`. Recursive for directories. |
| `glob` | `pattern: str`, `path: str \| None = None` | read | Absolute file paths. |
| `grep` | `pattern`, `path=None`, `glob=None`, `output_mode="files_with_matches"`, `max_count: int \| None = None` (>0), `ignore_case: bool = False` (0.7.47+) | read | See below. |
| `execute` | `command: str`, `timeout: int \| None = None` | (none) | Output + `[Command succeeded/failed with exit code N]`. |

### read_file

- Default window is **1000 lines** since 0.7.44 (`DEFAULT_READ_LIMIT`; 100 through 0.7.43); the backend protocol default of 2000 only applies to direct backend calls. A long read is still cut at `4 * tool_token_limit_before_evict` characters (80,000 by default) with a note to page with `offset`/`limit` (`_truncate` in `middleware/filesystem.py`); `read_file` itself is never evicted to a file.
- Text output: optional notices, then a status header `@@ lines 1-100 of 350 | next offset 100 @@`, then the source lines **verbatim** (no line-number gutter in 0.7.54). The model must not copy the header into `edit_file`. Since 0.7.46 the description no longer tells the model to page large files with `offset`/`limit`; the truncation note still does.
- Empty file returns `System reminder: File exists but has empty contents`. `limit <= 0` returns a distinct "no lines were read" reminder. Negative `offset` reads from line 1 with a notice.
- Size cap: if the page exceeds `4 * tool_token_limit_before_evict` chars (80,000 by default) it is truncated with a message suggesting e.g. `execute(command='jq . /file')`. `read_file` results are never evicted to a file.
- Images (`.png .jpg .jpeg .gif .webp`), audio, PDFs return multimodal content blocks (base64); `offset/limit` ignored. Video is supported when the `deepagents[video]` extra (`av`, `pillow`) is installed: `offset/limit` become seconds, frames sampled every 0.5 s. Any `encoding == "base64"` result is sent as a file block, never as text. See [[multimodal]].
- Media goes to the model as a synthetic `HumanMessage` after the `ToolMessage`. Since 0.7.35 that message carries LangChain notification metadata (`add_notification_metadata`, source `"read_file_media"`, data `{"path", "tool_call_id"}`), so a UI can tell it from a real user message (`middleware/filesystem.py`; changelog 0.7.35).
- If the provider rejects the media, the middleware retries with the media replaced by a notice. Since 0.7.45 this covers media in any tool's result since the last model reply, not only `read_file`, and a tool result keeps its non-media blocks (`_without_media` in `middleware/filesystem.py`).
- With `offload_binary_content=True`, inline media in any tool's result (0.7.44+; `read_file` only before) is stored as blobs on the backend and only a reference stays in history ([[backends]]).

### write_file / edit_file / delete

- `write_file` overwrites silently (description tells the model it need not read first).
- `edit_file` requires exact match; non-unique `old_string` without `replace_all=True` is an error; `new_string` must differ. The description says "You must read the file before editing." (`middleware/filesystem.py:1659`); that read-before-edit rule is **not enforced**. Through 0.7.40 it added "this tool errors otherwise", which was never true; 0.7.41 dropped it.
- Line endings (0.7.54+, `perform_string_replacement` in `backends/utils.py`): `read_file` shows LF, so the model's `old_string` has LF. `old_string` is matched exactly first; if that fails and either side has a CR, the match is retried on LF-normalized text. In a file whose every line break is CRLF, the edit is written back with CRLF; a normalized match in a mixed file writes LF. `FilesystemBackend.edit` now reads with `newline=""`, so it sees the real line endings. Probe on Windows, 2026-12-21: editing `two\nthree` in `one\r\ntwo\r\nthree\r\n` left `one\r\n2\r\n3\r\n` on disk. Before 0.7.54 the local backend read in text mode and wrote the file back through it.
- `edit_file` on a binary file in `StateBackend`/`StoreBackend` returns `Error: Cannot edit binary files with text replacements.` (0.7.29+, still so in 0.7.54). Since 0.7.39 a `StoreBackend` file uploaded with a NUL byte is stored base64, so it counts as binary too ([[backends]]).
- Two mutations (`write_file`/`edit_file`/`delete`) of the same path in one model response: the later ones return `Error: parallel file mutations to the same path are not allowed.`
- `delete` is hidden from the model when the backend does not override `BackendProtocol.delete`.

### glob

- Supports `*`, `**`, `?`, `[abc]`, `[!abc]`, `{a,b}`. A pattern without `/` matches the basename at any depth (`*.py` finds `src/app/main.py`); with `/` it matches the root-relative path; a leading `/` anchors to the search root.
- A wildcard at the start of a pattern segment never matches a leading dot, and `**` does not descend into dot-dirs, so `*.yml` finds `.github/workflows/ci.yml` but `**/*.yml` does not, and `*` skips `.env`. Write the dot to reach such names (`.env`, `.github/**/*.yml`). The 0.7.54 tool description and docstrings add that a leading `*` "may match nothing", so `*.env` matches `.env` as well as `prod.env`. The sandbox glob script does that (`_dot_segment` in `backends/sandbox.py`); **`FilesystemBackend` did not in a probe**: on Windows with wcmatch 13.0.2 (2026-12-21), `glob("*.env")` returned `/prod.env` only and `glob(".env")` returned `/.env`. Tell the model to name dot-files exactly.
- Since 0.7.54 the local walk skips dot-directories (`.git`, `.venv`) when the pattern cannot match inside one (`_glob_can_match_in_hidden_dir`), which is faster and returns the same files.
- Timeout: 10 s at the middleware (`GLOB_TIMEOUT`), 5 s walk budget in `FilesystemBackend`, 5 s / 10,000 matches in sandbox scripts. Partial results come with a truncation note. At most 4 concurrent sync globs, then `Error: too many glob calls...`.
- Any other exception from the backend's `glob` / `aglob` becomes an error `ToolMessage` `"Error: glob failed: {e}"`. Since 0.7.42 a `GraphBubbleUp` (an `interrupt()` or a parent `Command` raised inside the backend glob) is re-raised instead, so it pauses or routes the graph rather than reaching the model as a failed search (`../sources/package/deepagents/middleware/filesystem.py:2821-2823` sync, `:2902-2904` async).
- With no `path`, permission is checked against `/`.

### grep

- **Literal** substring search, never regex (`"foo|bar"` searches that exact text). When `execute` is active the description tells the model to use `execute` with `rg '<regex>'` for regex, or `grep -E '<regex>'` if `rg` is not installed (0.7.54).
- `ignore_case` (0.7.47+): still a literal match, without regard to case. Probe on 0.7.54 (2026-12-21, `StateBackend`): `grep("hello", ignore_case=True)` found `Hello World`; without it, `No matches found`. Engines fold case differently: ripgrep and GNU grep use `-i` (simple folding), the Python paths use `str.casefold`, so they can disagree on characters like `ß`. A custom backend whose `grep` has no `ignore_case` parameter (and no `**kwargs`) is searched case-sensitively: the middleware then gives the model a `grep` tool without the argument and logs `<Class>.grep does not accept ignore_case; searching case-sensitively.` once (`_method_accepts_ignore_case` in `backends/protocol.py`; probe: the tool's args were `pattern, path, glob, output_mode, max_count`). `CompositeBackend` forwards it to each route that accepts it ([[backends]]).
- `glob` arg filters files (same rules as the glob tool; brace expansion not reliable on all backends).
- `output_mode`: `files_with_matches` (paths), `content` (grouped under `<path>:` header, `<line>: <text>`), `count` (`<path>: <n>`).
- Effective cap = `max_count` or `grep_max_count` (1000). On truncation a note says so. Backend sync grep timeout 15 s; async wrapper 35 s.
- `FilesystemBackend.grep` also has `context_lines`, but it is backend-only (not exposed to the model).
- Long lines (0.7.33+): a match or context line over `GREP_LINE_CHAR_LIMIT` (2,000) chars is cut to a 2,000-char window centred on the first occurrence of the pattern (the head of the line when the pattern is not in it, as for context lines), with `[N chars clipped]` markers at the cut ends (`_clip_grep_line`). Only `content` mode shows line text.
- `FilesystemBackend`'s Python fallback (used when `rg` is missing) searches only the named file when `path` is a file (0.7.33+); before, it walked the file's whole parent directory. Since 0.7.54 it walks the tree the way `glob` does: symlinked directories are not followed and a directory it cannot list is skipped.
- `FilesystemBackend` with ripgrep (0.7.54+): runs `rg --json -F --hidden --no-require-git`, so dot-files and dot-directories are searched (they were skipped before), `.gitignore` and other ignore files apply even outside a git repository, and `.git`, `.hg`, `.svn` and `.jj` are never searched. When ripgrep could not read some paths it keeps the matches from the rest of the tree instead of falling back to Python. The Python fallback has no ignore-file support, so the two engines can return different files: with no `rg` on PATH, a probe (2026-12-21) found matches in `/.hid/x.py` and `/.hidden.py`.
- CRLF files (0.7.54+): matched lines come back without the trailing `\r` (ripgrep path), and the in-memory grep normalizes line endings before splitting.
- The in-memory grep (`StateBackend`, `StoreBackend`) skips binary files (0.7.29+, still so in 0.7.54).
- `BaseSandbox.grep` (0.7.25+) runs `rg` when it is installed in the sandbox and the search root is a directory, else GNU `grep`; patterns or globs that `rg` would read differently (newlines, `[`, `\`, `**`) stay on GNU `grep`. Directories named in the class attribute `grep_exclude_dirs` (default `(".git",)`) are skipped at any depth; subclass to add `node_modules` or set `()` to search everything. A search rooted at an excluded directory still searches it.

### execute

- Created always; **filtered out of the model request** unless the backend (or a `CompositeBackend`'s `default`) is a `SandboxBackendProtocol`. Called anyway, it returns an error.
- `timeout < 0` or `> max_execute_timeout` returns an error; a backend whose `execute` lacks a `timeout` kwarg rejects per-call timeouts.
- Output: combined stdout/stderr + `\n[Command succeeded with exit code 0]` / `failed with exit code N`, + `[Output was truncated due to size limits]` if the backend truncated. `ToolMessage.status` is `"success"` even for non-zero exit; `ToolMessage.artifact` is an `ExecuteArtifact`: `{"truncated": bool, "exit_code": N}`, with `exit_code` omitted when unknown - use it to detect failure. `truncated` (always set, seen in 0.7.39: `_execute_artifact`) means backend limits discarded output; `artifact` is `None` when no command ran (validation error, `status="error"`).
- Large output: for a `BaseSandbox` with `enable_capture_offload=True` (e.g. `LangSmithSandbox`), output over 80,000 chars is captured to `/large_tool_results/<id>` inside the sandbox and only a head/tail preview is returned (capture capped at 10 MiB); the artifact then also carries `output_file` with that path (seen in 0.7.39; may be incomplete when `truncated`). Otherwise generic eviction applies.
- Since 0.7.54 the description no longer says "You MUST avoid" shell `find` and `grep`: it says to use `read_file` rather than `cat`/`head`/`tail`, and only notes that the grep tool searches literal text and the glob tool finds files by path pattern (changelog: "Let agents choose filesystem search tools"). Before, it steered the model away from shell `find`/`grep` toward the tools.

## Large result eviction

- Any tool result (including `execute`, MCP and custom tools; see [[tools]]) whose text exceeds `4 * tool_token_limit_before_evict` chars (default 80,000) is written to `/large_tool_results/<sanitized tool_call_id>` (under `CompositeBackend.artifacts_root`) and replaced by a message with the path plus a head/tail preview. Excluded from eviction: `ls, glob, grep, read_file, edit_file, write_file, delete` (these self-truncate at ~80,000 chars).
- The latest `HumanMessage` over `4 * 50000` chars (200,000 by default) is saved to `/conversation_history/<uuid>.md` (under `artifacts_root`) and the model sees a preview (state keeps the full content). Since 0.7.54 this also happens when notification messages follow the prompt (a harness that saves a context refresh or reminder after the user's message): every oversized human message from the end back to the first one that is not a notification is offloaded (`_check_eviction_needed`). Before, a trailing notification stopped the prompt from being offloaded. See [[context-engineering]], [[summarization]].

## Other behaviour

- No filesystem system prompt is injected unless you pass `system_prompt=`; the only automatic prompt addition is the host-path routing map for a `CompositeBackend` with a `LocalShellBackend` default.
- State schema adds `files` (with a delta channel) only when a `StateBackend` is present somewhere in the backend tree.
- [[permissions]] are checked before the backend call (for `FilesystemBackend`, on the symlink-resolved path too); denied results are also filtered from `ls/glob/grep` output. Interrupt-mode rules route through [[human-in-the-loop]]. Since 0.7.38, with an interrupt rule on `"read"`, `ls/glob/grep` also drop results that need approval outside the call's `path` (`_bulk_scope`), such as a symlink pointing into a folder that needs approval ([[permissions]]).
- Symlinks in results: since 0.7.35 `FilesystemBackend` (virtual mode) lists a symlink under its own path, not its target's; a link whose target leaves the root is still skipped ([[backends]]).

## Gotchas

- Default `read_file` limit is 1000 lines since 0.7.44 (it was 100), not 2000. Prompts or skills written for the old default that tell the model to pass `limit=1000` still work.
- The "read before edit" rule is only prompt text.
- `grep` is literal; models trained on ripgrep often send regex and get zero matches.
- The `ls` description is one line since 0.7.54 ("Lists the entries in a directory."); it no longer tells the model to call `ls` before every read or edit. If your prompts relied on that habit, say it yourself.
- `**/*.ext` skips dot-directories; bare `*.ext` is broader.
- `execute` returns `status="success"` for failing commands; check `artifact["exit_code"]`.
- With `FilesystemBackend` alone, evicted results land on real disk under `root_dir/large_tool_results/`.
- `tools=[...]` without `"read_file"` raises `ValueError`.

## Sources

- `../sources/docs/oss/python/deepagents/backends.md`
- `../sources/docs/oss/python/deepagents/sandboxes.md`
- `../sources/package/deepagents/middleware/filesystem.py`
- `../sources/package/deepagents/middleware/_message_eviction.py`
- `../sources/package/deepagents/middleware/_blob_offload.py`
- `../sources/package/deepagents/middleware/_tool_exclusion.py`
- `../sources/package/deepagents/backends/protocol.py`
- `../sources/package/deepagents/backends/utils.py`
- `../sources/package/deepagents/backends/sandbox.py`
- `../sources/package/deepagents/backends/filesystem.py`
- `../sources/package/deepagents/graph.py`
- `../sources/package/deepagents/backends/store.py`
- `../sources/docs/github/deepagents-CHANGELOG.md`

## See also

- [[index]]
- [[backends]]
- [[permissions]]
- [[sandboxes]]
- [[middleware]]
- [[harness]]
- [[context-engineering]]
- [[summarization]]
- [[multimodal]]
- [[human-in-the-loop]]
- [[customization]]
- [[tools]]
