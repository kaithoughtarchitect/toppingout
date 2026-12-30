# The Superintendent's hooks

One script, `hook.mjs` (Node 18+, no dependencies), gives a Superintendent session in Claude Code, Codex or agy what `Superintendent-Playbook.md`, "Continuity", asks for. The owner never pastes anything after a compaction.

| Piece | What it does |
|---|---|
| **Binding** | The owner's grant line (`/goal commission: <charter> @ <commit>, ...`), submitted as a message that starts with it, binds that one session. Every other session in the repo gets nothing: inspectors, plan-check seats, a second opinion. A message that only quotes the line binds nothing. A new session that submits it (a planned restart) takes the binding, and `status` says where it moved from. |
| **The owner's words** | Every message the owner submits in the bound session goes to `foreman/commissions/<slug>/OWNER-WORDS.md`, with time and source. A message that starts `[voice]` is logged as voice. The file is a committed record, so text shaped like a common key or token (`sk-...`, `ghp_...`, `AKIA...`, a private key block) is masked before it is written. Still, never paste a secret into the session. |
| **Recovery** | After a compaction (and on a resume), the recovery prompt, the latest unit line, the charter pin check and the owner's words since that unit line go back into context. A unit line's time must be ISO 8601 with its zone (`UNIT 2026-12-21T10:00:00Z \| ...`): one that isn't is skipped and named in the recovery. Each line is capped, so a long message never pushes out the ones before it. |
| **The order guard** | The job record is the file holding the latest unit line: the job file, or before work order 1 the commission record (`COMMISSION-RECORD-<slug>.md`). A work-order pointer (the fixed line "Read the file ..., lines A to B only, and carry it out exactly as written.") sent with `orca terminal send` is refused unless the job record and the charter were read since the last pointer, one pointer per command. A read is the file tool, or a shell command whose first word reads (`cat`, `Get-Content`, `sed -n` and the like), also inside `bash -lc`, `powershell -Command` or `cmd /c`. The pane link's handshake and every other command pass. |
| **The audit** | At each job close, every pointer sent must match an allow from the guard; one that doesn't, or a send whose `--text` the hook couldn't see (`--text "$(...)"`, a text file, stdin), is a `drift:` line. A handle in a variable is fine. |

## Install

One commission per records repo at a time: the binding is one file, `foreman/commissions/.active.json`, and a grant line for a second commission takes it from the first.


From the records repo, once per commission, for the tool the Superintendent runs in:

```text
node .claude/skills/f-commission/hooks/hook.mjs install --tool claude|codex|agy --records . --apply
```

Without `--apply` it prints what it would write. It adds its own entries and leaves the owner's other hooks and settings alone; running it again replaces only its own entries. A file it can't read as JSON is refused and left as it was. It also adds `foreman/commissions/.*` and `foreman/commissions/*/.hooks/` (the hooks' working state) to `.gitignore`. The words log is a record and is committed.

The hook commands name this machine's paths, so each machine that runs the Superintendent installs its own. For Claude Code they go in `.claude/settings.local.json`, this machine's own settings file, which git ignores.

**The Superintendent bot needs none of this:** its own setup puts these hooks in the bot's folder, with its own beside them (`addons/superintendent-bot` in the Topping Out package).

| Tool | File written | Events |
|---|---|---|
| Claude Code | `.claude/settings.local.json` | UserPromptSubmit, SessionStart, PreCompact, PostCompact, PreToolUse (`Bash\|PowerShell`), PostToolUse (`Read\|Bash\|PowerShell`) |
| Codex | `.codex/hooks.json` | UserPromptSubmit, SessionStart, PreToolUse and PostToolUse (`^Bash$`) |
| agy | `.agents/hooks.json` | SessionStart, PreInvocation, PreToolUse (`run_command`), PostToolUse (`read_file\|run_command`) |

**Codex runs a project's hooks only once they are trusted.** Open Codex in the records repo and run `/hooks` to review and trust them. Until then Codex skips them without a warning.

## Check that they are live

After pasting the grant line, and at the first hour of every restart:

```text
node .claude/skills/f-commission/hooks/hook.mjs status --records .
```

Run it with the Superintendent's own shell tool: its hooks record which session asked. It names the bound tool and session, whether the asking session is that one, the compactions recovered, the guard's allows and denials, and the words logged, and exits 0 only when the asking session is the bound one. "NOT BOUND" means another session holds the binding: paste the grant line here as a message. "unknown" or "not bound" means the hooks are not running here: work by hand (`Superintendent-Playbook.md`, "Without working hooks") and tell the owner.

At each job close:

```text
node .claude/skills/f-commission/hooks/hook.mjs audit --records .
```

It exits 1 when a pointer went out unchecked, and 2 when it audited nothing (no binding, or not run from the bound session through its hooks), so a hook that never ran can't pass as a clean audit. Record the count with `commission.py audit --unguarded <n>` and write a `drift:` line for each.

## Proved on real sessions

On 21 December 2026, in a scratch records repo, on Windows 11, with Claude Code 2.1.353, codex-cli 0.179.0 and agy 1.6.1. After the code review's fixes, the binding and `status` were checked again on all three, Claude Code's `settings.local.json` on Claude Code, and the order guard with `cat` reads on Codex:

| | Claude Code | Codex | agy |
|---|---|---|---|
| The grant line binds the session | yes | yes | yes |
| The owner's words are logged | yes | yes | yes, once per message (agy repeats the last input on every model call) |
| Recovery after a resume | yes: the model quoted the injected lines without reading a file | yes | not proved: agy fires no SessionStart on a resume in print mode. A resumed session keeps its context, so no recovery is needed. |
| Recovery after a compaction | yes, after `/compact`: the model quoted the charter line from the recovery | yes, after an automatic compaction forced with a low `model_auto_compact_token_limit` | yes, after `/compact`: the hook found the compaction and the model quoted the charter line |
| The summary is kept for the drift check | yes (PostCompact) | no: Codex gives hooks no summary | yes (from the transcript) |
| The order guard refuses, then allows after both reads | yes (Read tool) | yes (`cat` in the shell) | yes (`read_file`) |
| Another session in the same repo gets nothing | yes: a seat's send went through unguarded and its prompt was not logged | covered by the self-test | covered by the self-test |
| A hook command still finds the records after a `cd` | yes: each command names the records repo | yes | yes |
| `status` from the session names it as the bound one | yes, and a second session got `NOT BOUND`, exit 1 | yes | yes |

**How agy's compactions are found.** agy has no compaction event, and its step count does not fall after one (it went 13, 15, 18, 21 across a compaction in the test). What agy does do is write each compaction into the conversation's transcript as a step of type `CHECKPOINT`. Before each model call, the hook reads what the transcript gained since the last call. A new checkpoint step means a compaction, and the recovery goes back in through `injectSteps`. Because this detector is the only route, the guard also refuses pointers when the detector hasn't run for 10 minutes.

**Known limits.**
- Hooks are a guardrail, not a complete boundary. A hook that crashes or times out lets the action through. That is why the audit exists.
- A hook can't tell the owner's keyboard from text another agent types into the session's pane. The grant and the owner's words rest on the rule that only the owner submits them (`RULES.md`, "A commission").
- Codex's PreCompact cannot shape the summary, and its PostCompact gives no summary. The recovery still cross-checks the words log with the transcript.
- A read proves the content entered the session, not that it was weighed. A `git add` or an `echo >>` that names the file does not count, nor does a commit message that says "more".
- Another tool, or hooks that didn't install, means the manual fallback.

## Tests

```text
node skills/f-commission/hooks/hook.mjs --self-test                 (in the package checkout)
node .claude/skills/f-commission/hooks/hook.mjs --self-test         (in a project)
```

It builds a throwaway git repo and drives every event for all three tools with each tool's real input shapes, as captured in the live runs: binding and rebinding, scoping, the words log and its masking, recovery (long messages, odd unit lines, time zones), agy's checkpoint and half-written lines, the guard and its read rules, the audit, status from the bound session and from another, install (a settings file with a BOM, one that isn't JSON) and two read hooks running at once as separate processes. CI runs it.

To repeat a live run: make a scratch records repo with a charter, a COMMISSION.json (`commission.py init ... grant`) and a job file with a `UNIT` line. Install the hooks for the tool, submit the grant line, then compact the session and ask it to quote the line starting `Charter:` from the recovery without reading any file.
