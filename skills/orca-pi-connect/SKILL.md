---
name: orca-pi-connect
description: >
  Connect the foreman's session to a builder in an Orca pane, Pi, Claude Code (any Claude
  model) or Antigravity's CLI agy (any model agy lists), and PROVE the link (a pane the foreman opened itself (or one the owner confirmed) +
  assigned session id, two-round handshake, Stop-log and session-file evidence), then send
  work-order pointers and wait on the builder's real turn-end signal. Use for /orca-pi-connect,
  "connect to pi", "connect to the claude builder", "connect to the agy builder", "set up the builder pane",
  before a Topping Out job whose repo profile says builder delivery = pane link, when a Superintendent
  opens a master builder's session for a ticket the owner gave to one, or when a foreman opens the next
  job's session and closes its own. Orca only
  (another pane host: hand-carry the pointers). Proves and uses the channel; never decides or
  approves anything for the owner. Also answers to its old name, /pi.
---

# orca-pi-connect: the foreman ↔ a Pi builder, over Orca

The pane link for a repo whose builder runs in **Orca** (repo profile: builder delivery = pane link). It is the one bundled pane link: the Pi pieces it needs (the stop extension and `stop-watch.mjs`) live in this folder. Proven with pi 0.87 to 1.0 and orca 1.4.

Evidence, not vibes. Every claim is proven by an observable (a Stop-log line, a file on disk, a reply), never by a quiet pane.

```
1 binding   the foreman opened the pane itself (exactly one new pane, on its right, fresh SID, or the old SID in a §1b resume), or the owner confirmed the handle + SID
2 pane      Orca can target that binding and submit prompts
3 hook      Pi's global agent_settled extension logs ONCE per genuine turn end
4 replies   Pi answers, runs tools, and the reply is readable
5 session   the on-disk session file records the turn under the bound id
```

## A Claude Code builder (any Claude model)

The repo profile's "Builder delivery" row says which harness the pane runs: `pane link (pi)`, the default, `pane link (claude-code)` or `pane link (agy)` (next section). Everything in this skill holds for all three; with Claude Code, read these in place of the Pi parts. Proven with Claude Code 2.1.325 and orca 1.4 (a real pane: both handshake rounds, one line per turn, a resume).

- **One-time setup, by the owner** (it names the model, so it lives outside every repo): `node .claude/skills/orca-pi-connect/claude-code/claude-builder.mjs --model <model> [--permission-mode <mode>]`. It writes `~/.claude/foreman-builder/settings.json` (the model, the permission mode, the Stop hook) and a copy of the hook beside it. Any Claude model works, by name or alias (`claude-haiku-5-5`, `sonnet`, `opus`). Run it again to change the model. **Permission mode:** `auto` (the default: routine actions run, risky ones are refused) suits a builder; `acceptEdits` asks before shell commands, so an unattended run stalls; `bypassPermissions` asks nothing. **MCP servers:** a repo's `.mcp.json` makes Claude Code ask "New MCP server found" in every new folder, and each job's worktree is new, so an unattended builder stops there. `--mcp all`, the default, loads the repo's servers without asking; `--mcp none` loads none. Running the setup again without `--mcp` keeps the earlier choice. A setup made before this option reads MISSING until it is run again.
- **Trust, once:** Claude Code asks "Do you trust this folder?" in a folder it hasn't seen, and the answer covers every folder inside it. Each job's worktree is new, so the owner trusts the folder the worktrees live in once (Orca's: `~/orca/workspaces/<repo>`): start `claude` there and answer yes. If the prompt, or an MCP prompt, shows in the builder pane anyway, surface it to the owner; never answer it with keystrokes.
- **The wake signal:** the hook (`claude-code/foreman-stop.mjs`) runs on Claude Code's `Stop` event, once per finished turn of the builder (a subagent's end is `SubagentStop`, which it doesn't hear). Same line format, its own log: `LOG="$HOME/.claude/foreman-stops.log"`. Only a session started with `--settings <that file>` loads it, never the foreman. If another Stop hook of the owner's can block a stop, a line can come before the turn really ends: the report-file rule (§6 step 4) catches it.
- **§0 preconditions:** `claude --version`, then `node .claude/skills/orca-pi-connect/claude-code/claude-builder.mjs --check` (READY, with the model and mode; MISSING: stop and ask the owner to run the setup), in place of the `pi` and extension checks.
- **§1 split command:** take the settings path from `--check`, never from `$HOME` (in Git Bash `$HOME` is `/c/Users/...`, which the pane's shell and Claude Code can't read): `CHK=$(node .claude/skills/orca-pi-connect/claude-code/claude-builder.mjs --check); SET=$(printf '%s\n' "$CHK" | sed -n 's/^settings: //p'); FLAGS=$(printf '%s\n' "$CHK" | sed -n 's/^flags: //p')`, then `--command "cd '$WT'; claude --settings '$SET' $FLAGS --session-id $SID"` (`FLAGS` is `--strict-mcp-config` under `--mcp none`, otherwise empty). No `--approve`: trust and the permission mode cover it.
- **§1b resume:** `claude --settings '$SET' $FLAGS --resume <old SID>`: the session and its lines keep the old `SID`.
- **§3 model check:** the pane's banner names the model under the version line (`Haiku 5.5 · …`); it must be the one `--check` printed.
- **§5 session file:** `ls -l ~/.claude/projects/*/"$SID".jsonl`.
- **§6 step 7:** close the pane the same way; `/exit` alone leaves an empty shell.
- **Usage:** a Claude builder draws on the owner's Claude plan, the same limit as a Claude foreman. Before its first job it runs a new pre-flight (`METHOD.md` §3, `Builder-Playbook.md` "Before the job").
- **What it loads:** the worktree's own `CLAUDE.md`, `.claude/settings.json`, skills and agents, and the owner's user settings. The work order is still the whole instruction (`METHOD.md` §12): it never asks the builder to run a Topping Out skill or agent.

## An Antigravity builder (agy, any model it lists)

`pane link (agy)` in the repo profile. With agy, read these in place of the Pi parts. Proven with agy 1.5.13 and orca 1.4.264 on Windows 11 (a real pane: both handshake rounds, one line per turn, a resume of the same conversation).

- **One-time setup, by the owner** (it names the model, so it lives outside every repo): `node .claude/skills/orca-pi-connect/agy/agy-builder.mjs --model <model> [--mode auto|accept-edits]`. `agy models` lists the names (`gemini-4-hydrogen-high`, `claude-sonnet-5-5-high`, ...). It writes `~/.gemini/foreman-builder/config.json` (the model and the mode), a copy of the stop hook beside it, and one entry, `"foreman-stop"`, in agy's shared `~/.gemini/config/hooks.json`; the owner's other entries there (Orca's `"orca-status"`) stay as they are. Run it again to change the model. **Mode:** `auto` (the default: agy reviews risky commands itself and runs routine ones) suits a builder; `skip-permissions` launches with agy's `--dangerously-skip-permissions` (nothing asks; agy's system denylist and your own deny rules still block), for night shifts and autonomous runs, where a prompt the automatic review didn't clear would stall the pane; `accept-edits` asks before shell commands, so an unattended run stalls; `plan` never builds.
- **Trust:** agy asks "Do you trust the contents of this project?" in a folder it hasn't trusted, and each job's worktree is new. The launcher passes `--settings` with `trustedWorkspaces` set to the folder it starts in, for that session only (agy never saves `--settings`): the same up-front trust as `pi --approve`, for a worktree of the owner's own repo only. If a trust or permission prompt shows in the pane anyway, surface it to the owner; never answer it with keystrokes.
- **The wake signal:** the hook (`agy/foreman-stop.mjs`) runs on agy's `Stop` event for every agy session, but writes a line only when `FOREMAN_AGY_SID` is in its environment, which only the launcher sets; the owner's own agy sessions add nothing. A turn agy continues by itself (`continuationActive`, or `fullyIdle: false`) writes nothing. Line format: `STOP tag=<cwd folder> session=<SID> conv=<agy conversation id>`, in its own log: `LOG="$HOME/.gemini/foreman-stops.log"`.
- **§0 preconditions:** `agy --version`, then `node .claude/skills/orca-pi-connect/agy/agy-builder.mjs --check` (READY, with the model and mode; MISSING: stop and ask the owner to run the setup), in place of the `pi` and extension checks.
- **§1 split command:** `--command "cd '$WT'; node .claude/skills/orca-pi-connect/agy/agy-builder.mjs --launch --sid $SID"`. agy can't take a session id, so the launcher puts the foreman's `SID` in agy's environment and the hook writes it; the conversation id agy picks is the line's `conv=`.
- **§1b resume:** `node .claude/skills/orca-pi-connect/agy/agy-builder.mjs --launch --sid <old SID> --conversation <conv>`, with `<conv>` from the last line of that `SID` (`grep "session=<old SID>" "$LOG" | tail -1`): the conversation and its lines keep the old `SID`.
- **§3 model check:** the pane's banner names the model under the account line (`Gemini 3.8 Flash (Low)`), and the footer shows the mode and model (`auto · Gemini 3.8 Flash · low`); it must be the one `--check` printed.
- **§4 tool loop:** on Windows agy runs commands in PowerShell, so it may wrap `bash -c` or print `$env:ORCA_TERMINAL_HANDLE`; separate tool calls and the right handle are what count.
- **§5 session file:** `ls -l ~/.gemini/antigravity-cli/brain/<conv>/.system_generated/logs/transcript_full.jsonl`.
- **§6 step 7:** close the pane the same way.
- **Usage:** an agy builder draws on the owner's Google plan (or `GEMINI_API_KEY`), whichever agy is signed in with. Before its first job it runs a new pre-flight (`METHOD.md` §3, `Builder-Playbook.md` "Before the job").
- **What it loads:** agy's own settings, rules and MCP servers (`~/.gemini/config/mcp_config.json`), not the repo's `.claude/` skills or `.mcp.json`: work orders name reference files by path, as for Pi.

## A master builder (a ticket the Superintendent gives away)

Under a commission the owner can have one strong AI plan and build a whole ticket (`Superintendent-Playbook.md`, "Delegating one ticket to a Master Builder"). The Superintendent opens its session here, as it opens a builder's: the owner picks the AI and pastes nothing. The rest of this skill holds as it stands: the preconditions, a fresh `SID`, both handshake rounds, the session file, the one-line pointer, closing the pane at the end. What differs:

| | With a master builder |
|---|---|
| **Where it starts** | In the job's worktree when that has the method's skills (`.claude/skills/f-shift`), since it runs them. Otherwise in the records repo, and its opener names the worktree. Round 1 must answer with the folder you started it in |
| **Which AI** | The one the owner named for this ticket, in the start command below and for this session only: their setup stays as it is, and no record names it. None named: the program of the repo profile's "Master builder launch command", without the model. Check the footer, as for a builder |
| **What you send** | The pointer to its opener (`templates/OPENER-MASTER-BUILDER.txt`), then one line each time a file of yours is there to read. Never an order, and never words of the owner's: those go into that file |
| **When it is done** | It ends its turn many times while its own tests and reviewers run (16 times in the first such job). So a stop counts only with one of the files its opener names |

| The owner named | It runs in | The start command, in place of the one in §1 |
|---|---|---|
| a Claude model | Claude Code | `cd '$WT'; claude --settings '$SET' $FLAGS --model <model> --effort <level> --session-id $SID` |
| a GPT model | Codex | `cd '$WT'; codex -m <model> -c model_reasoning_effort=<level> --approve-for-me "<the pointer to its opener>"` (below) |
| a GPT model, where the builder's link is Pi | Pi, signed in with their ChatGPT plan | `cd '$WT'; pi --approve --model openai-codex/<model>:<level> --session-id $SID` (the names: `pi --list-models <word>`) |
| a Gemini model | agy | `cd '$WT'; node .claude/skills/orca-pi-connect/agy/agy-builder.mjs --launch --sid $SID --model <model>` (the names: `agy models`, the effort is part of them) |

`$SET`, `$FLAGS` and the checks before it are those of that program's own section. **Something missing there** (its one-time setup, a login): tell the owner in a line what it is and ask. A setup you run yourself on their yes; a login only they can do.

**Wait for its files,** in the background, with the session file of §5:

```bash
node "$WATCH" --session "$SID" --seen "$SEEN" --log "$LOG" --session-file "<its session file>" --report "<day folder>/JOB-<N>-READY-FOR-PR.md" --report "<day folder>/JOB-<N>-QUESTIONS.md"
```

- **Exit 0:** one of them was written, and its turn has ended. Read that file. After your review before the pull request, wait for `JOB-<N>-HANDBACK.md` in place of the first.
- **Exit 4:** nothing has come from it for half an hour. Read its pane. A long test run of its own: wait again. A trust or permission prompt, or a usage limit: as for a builder.
- **Exit 2,** after an hour: look at the pane, and wait again.

**Codex** has no stop signal here, so there is no handshake and no watcher. It gets its pointer with the start command. Read its pane once (`orca terminal read`): at work, in the right folder, on the model the owner named. Then wait for the files alone, in the background, and look at the pane when that ends without one. A file counts only when it was written after your mark, since an answered question stays on disk:

```bash
MARK="<your scratch folder>/job-<N>-read"; [ -f "$MARK" ] || touch -d "2000-01-01" "$MARK"
for i in $(seq 1 120); do for f in READY-FOR-PR QUESTIONS; do F="<day folder>/JOB-<N>-$f.md"; [ -f "$F" ] && [ "$F" -nt "$MARK" ] && { echo "$f"; exit 0; }; done; sleep 30; done; echo "no file yet"
```

Once you have read a file it named, set the mark to that file's time (`touch -r "$F" "$MARK"`, with its path), and only then answer and wait again. After your review before the pull request, put `HANDBACK` in place of `READY-FOR-PR`.

## A Superintendent in an Orca chat

The Superintendent bot has no pane to split. It opens the builder's, or the master builder's, **own tab**: `orca terminal create --title "J<N> builder" --command "<the same command>" --json`, and takes the handle that gives. Count the tabs before and after as §1 counts the panes. Where this skill says "on the right, in your tab", read "in its own tab". At the end of the job it closes that tab by the same handle (§6 step 7) and checks that the list no longer has it. Nothing else changes.

## The next session (the next job's foreman, a master builder, a night shift)

The same for every role: **whoever hands the work on opens the next session itself, and closes its own when its work is done.** The owner picks, and pastes nothing. It needs a terminal tab in Orca (`$ORCA_TERMINAL_HANDLE` is set). Without one, print the line for the owner to paste.

1. **Only on the owner's word:** their pick on the next-job card (`/f-signoff`), or their "go, master builder" (`METHOD.md` §4).
2. **Open its tab** in the folder it works from: `orca terminal create --worktree active --title "J<N>" --command "<launch command>" --focus --json`, and keep the handle. The launch command is the repo profile's "Foreman launch command", or its "Master builder launch command" (empty: the foreman's) with the AI the owner named. With no foreman launch command in the profile, ask the owner for it once and write it there: never guess the flags.
3. **Wait until it is ready:** `orca terminal wait --terminal <handle> --for tui-idle --timeout-ms 120000 --json`. Send only when `satisfied` is true: a line typed into a session that is still starting is lost.
4. **Send it one line:** `orca terminal send --terminal <handle> --enter --wait-submit 30 --json --text "<the line>"`. If the receipt shows no turn start, run the same command again with its `--retry-request <id>`, and never send the line a second time by hand.
5. **See it at work:** `orca terminal read --terminal <handle> --screen`. At a trust or permission prompt, tell the owner and stay open.
6. **Close your own tab, last of all:** everything of your job is recorded and pushed, no builder pane is left, and nothing of yours still runs. Your last message says which tab goes on. Then `orca terminal close --terminal "$ORCA_TERMINAL_HANDLE" --tab --json`. If the owner wants to keep this one, or something is still open, leave it and say so.

## The wake signal

- Extension: `~/.pi/agent/extensions/foreman-stop.ts`, Topping Out's own. It's global, binds `agent_settled`, fails open, and guards against child agents (`FOREMAN_PI_STOP_OWNED`). The source is bundled at `.claude/skills/orca-pi-connect/pi-extension/foreman-stop.ts`. On a new machine, copy it to `~/.pi/agent/extensions/` and restart Pi.
- Log: `~/.pi/agent/foreman-stops.log`. Lines look like `STOP tag=<cwd folder> session=<id>`; filter by `session=<id>`.
- Watcher: `.claude/skills/orca-pi-connect/stop-watch.mjs`. Exit 0 = turn end, 2 = timeout, 3 = bad args.
- Proved: one headless Pi turn (`pi -p --session-id <uuid>`) wrote exactly one line, and the watcher returned exit 0. Other global stop extensions log to their own files and don't interfere.

```bash
LOG="$HOME/.pi/agent/foreman-stops.log"
WATCH=".claude/skills/orca-pi-connect/stop-watch.mjs"
```

## Halt

- A pane read with a missing or wrong handle can hit **this** session. That's a targeting halt, not builder evidence.
- Dim composer ghosts or predicted "next message" text aren't the builder speaking.
- The TUI can swallow a paste. If the prompt is sitting in the composer, send Enter only; don't resend.
- **Never infer a finished turn from a quiet pane or `orca terminal wait --for tui-idle`.** A long tool call looks identical. The Stop log is the only completion signal.
- **`Timed out waiting for split pane handle` does not mean no pane was created.** Orca timed out waiting for the *handle*; the pane is often already open on the right. A split error is UNKNOWN until §1's wait-and-count says otherwise.
- Pi shows a trust or tool-approval prompt: surface it to the owner. Never blind-approve with keystrokes. (Starting Pi with `--approve` in §1 is the deliberate, up-front trust for the job's own worktree; it is not a keystroke approval.)

## 0. Preconditions

```bash
orca worktree current --json      # must be inside an Orca worktree
echo "$ORCA_WORKTREE_ID"          # set in every Orca pane
pi --version
grep -c "agent_settled" ~/.pi/agent/extensions/foreman-stop.ts   # >= 1; missing file -> install it (see "The wake signal")
grep -n "pi.on(" ~/.pi/agent/extensions/foreman-stop.ts             # must be agent_settled, never agent_end
test -f .claude/skills/orca-pi-connect/stop-watch.mjs                # missing -> re-run SETUP §1's install (an older install kept it elsewhere)
```

`orca agent hooks status` reports Orca's own `orca-agent-status.ts`, which is a different extension and says nothing about the Stop signal.

## 1. Bind pane + session

**Assign the session id; don't discover it.** The builder goes in a pane **on the right of the foreman, in the same tab**, running **in the job's worktree**. Split the foreman's own pane: a split inherits the foreman's worktree (the main checkout) and takes no worktree flag, so the startup command changes folder first:

```bash
WT="<job worktree, absolute>"                                    # cut by the foreman before work order 1 (METHOD §4)
orca terminal show --terminal "$ORCA_TERMINAL_HANDLE" --json     # note the foreman's tabId
orca terminal list --include-visual-layouts --json               # BEFORE: count the panes in that tab
SID=$(node -e "console.log(crypto.randomUUID())")                # a FRESH id for every split attempt (one exception: §1b)
orca terminal split --terminal "$ORCA_TERMINAL_HANDLE" --direction vertical --command "cd '$WT'; pi --approve --session-id $SID" --json
orca terminal list --include-visual-layouts --json               # AFTER: exactly one new pane, on the right, in the foreman's tab
```

**The split is confirmed by the count, not by the command's reply:**
- **A split error is UNKNOWN, never a failure** (the timeout above, or any other error). List the panes again a few times over about 10 seconds (`orca terminal list --include-visual-layouts --json`), counting the panes in the foreman's tab. A new pane there means the split worked: take its handle from the list. Only an unchanged count after those checks means it failed. One immediate look proves nothing: a pane can register a few seconds late (the same rule as rule 12 of the Foreman rules in `RULES.md`, an empty read is not "nothing yet").
- **Never split a second time on your own.** If the wait shows no new pane, **stop and ask the owner to look** at the foreman's tab: the pane list can lag, and the owner can see the screen. Split again (with a new `SID`) only after the owner says there is no new pane. (Learned in job 08: two splits, both "unconfirmed" by the list, both opened a pane.)
- **No fallback outside the foreman's tab.** Never `orca terminal create` for a builder (it opens a separate tab; only a Superintendent in an Orca chat, above, has to), and never start the builder in a terminal that already exists in another tab (the new worktree's own startup terminal included). If the split can't be confirmed in the foreman's tab, stop and tell the owner; never call another layout "a minor deviation".
- **Duplicates** (two or more builder panes): keep **one** pane on the right in the foreman's tab, close the rest, and redo the kept pane's handshake (§3–§5) if any other pane shared its `SID`. The layout rule wins over handshake evidence: a handshake costs a minute to redo. After closing the duplicates, the kept pane still needs the owner's yes (§1: the count was off).
- Orca files the new pane under the foreman's worktree (its `worktreePath` is the main checkout). That's expected. **Pi's own working directory is the proof**, checked in handshake round 1 (§3).

- `--direction vertical` puts the pane on the **right**. Orca's own guide states this backwards.
- `--approve` (Pi 1.0+) trusts the project's own files for this run, so a new worktree doesn't block on "Trust project folder?" and an autonomous run never waits on the owner's Enter. Only for a worktree of the owner's own repo. If the prompt appears anyway (an older Pi), read the pane and surface it to the owner.
- The session file only appears after the first turn: `~/.pi/agent/sessions/<cwd-slug>/<timestamp>_<SID>.jsonl`.
- For a pane the owner started by hand, resolve the id from `ls -t ~/.pi/agent/sessions/<cwd-slug>/` and a fresh Stop-log line. **Never ask Pi for its own session id.**

**A pane you opened yourself binds without asking:** the split ran in this session with a fresh `SID` (or, for a §1b resume, the old `SID` whose session file exists), the count went up by exactly one, and the new pane is on your right in your tab. Say which handle and `SID` you bound, in one line, and go straight to the handshake (§3), which proves the pane is Pi in the job's worktree. **Ask the owner only** for a pane you didn't open (one the owner started by hand), when two panes share a worktree, or when the count or placement is off: then put the handle + `SID` to the owner and get an explicit yes.

## 1b. Resume after the host slept or restarted

The builder pane died with the host, but its Pi session file exists (`~/.pi/agent/sessions/<cwd-slug>/<timestamp>_<SID>.jsonl`): split a new pane exactly as in §1, **with the old `SID`** (`pi --approve --session-id <old SID>`), which resumes its context. Redo both handshake rounds (§3, §4) and confirm the session file grew; the Stop-log count carries on from the old `SEEN` (the log is global, but counted by `session=<SID>`, so the old count still holds). Record the resume in the job file. This is the only reuse of a `SID`: a failed or duplicate split always takes a fresh one.

## 2. Revalidate, then snapshot

Right before every send:

```bash
orca terminal show --terminal <handle> --json    # worktreePath, branch, tabId, incarnationId unchanged since binding
SEEN=$(node "$WATCH" --session "$SID" --count --log "$LOG")   # never `grep -c … || echo 0`: on a log with no line for this session grep prints 0 AND exits 1, so the fallback adds a second 0 and the waiter exits 3
```

If anything moved, go back to §1. Count only the bound session's lines, because the log is global.

## 3. Handshake round 1: identity (no tools)

```bash
orca terminal read --terminal <handle> --limit 1 --json          # keep result.terminal.nextCursor
orca terminal send --terminal <handle> --enter --json --text "Handshake check from the Foreman controller. Reply with exactly two lines: (1) your working directory, (2) the word READY. Do not run any tools or commands."
node "$WATCH" --session "$SID" --seen "$SEEN" --log "$LOG"        # run as a BACKGROUND command so its exit wakes you
orca terminal read --terminal <handle> --cursor <nextCursor> --limit 80 --json
```

Check all of these:
- The reply contains the job worktree's absolute path and READY. Strip ANSI and match the string.
- The bound session's count grew by at least 1, and the new line's `session=` equals `SID`.
- The pane footer shows the model the job expects. Ctrl+P silently cycles models; a changed footer means a changed builder.

## 4. Handshake round 2: tool loop

```bash
orca terminal send --terminal <handle> --enter --json --text "Run three SEPARATE bash commands, one at a time: echo one, then echo two, then echo three. Then print the value of ORCA_TERMINAL_HANDLE, and reply DONE."
node "$WATCH" --session "$SID" --seen <count after round 1> --log "$LOG"
```

Check all of these:
- There were three separate tool calls and `DONE`.
- The printed `ORCA_TERMINAL_HANDLE` equals the prompted handle.
- **The count grew by exactly 1**, not 3. One line per real turn end. If it's more, the wrong event is bound, and every `--seen` downstream is wrong.

## 5. Session file

```bash
ls -l ~/.pi/agent/sessions/<cwd-slug>/*"$SID"*.jsonl    # exists, mtime inside the handshake window
```

The reply, the Stop log and the session file are three witnesses to the same turn.

## 6. Using the link in a Topping Out job (METHOD §7e)

For each work order:
1. Revalidate (§2) and take `SEEN`.
2. Send **only the one-line pointer** to the work-order file, never the pasted text. Mark the file header *"Sent by the foreman as a one-line pointer."*
3. Arm `stop-watch.mjs` as a **background** command right after the send. A foreman that only checks the log during its own turns misses stops made while it's idle. **If the host kills the watcher** (memory pressure), don't restart it in the background unasked; say so in the reply and wait in the **foreground, repeated**: `node "$WATCH" --session "$SID" --seen "$SEEN" --log "$LOG" --timeout-seconds 540`, reading the log before each wait. **At the start of your next turn, read the Stop log yourself** (`node "$WATCH" --session "$SID" --count --log "$LOG"` against `SEEN`) and act on any new STOP: a reaped watcher must not hide one.
4. On exit 0: **disk check first** (commits, captures, files), then read the builder's report file. The pane text isn't the report. **A Stop counts as the work order's end only when its named report file exists:** a Stop with no report (a tool-call timeout mid work order, say) is not done; read the pane and wait again.
5. On exit 2 (timeout): check `orca terminal show` for `connected: true` and an unchanged `incarnationId`. Never restart the builder on a quiet read.
6. **Any other exit** (1, 3), or a Stop log you can't read: tell the owner the link is down and go hand-carried (METHOD §7e). Never go quiet.
7. **At the end game**, before removing the job's worktrees (METHOD §10 step 4), close the builder **pane**, not just Pi: `orca terminal close --terminal <builder handle> --json`. Pi runs inside the pane's shell, so stopping Pi (or Pi exiting) leaves an empty shell pane behind. Then **check it's gone**: `orca terminal list --include-visual-layouts --json` shows your tab with only your own pane. A pane still there (a bare shell prompt): close it by its handle again; never leave it.

The owner keeps every word `RULES.md` reserves (merge, push, deletions). The link only carries pointers.

## 7. Report

Say whether the link is proven. Include the bound handle and `SID` (assigned; and whether you opened the pane or the owner confirmed it), both rounds, the Stop-log counts before and after, the session file, the model in the footer, and any findings. Don't start builder work without the owner's go.

## Failure handling

- **The log didn't grow after a finished turn:** the wake signal is dead. Check the extension file, its `agent_settled` binding, and Pi's startup output for a load error. Don't proceed, and don't substitute `tui-idle`.
- **The log grew by more than 1 in one turn:** wrong event, or the PID guard (`FOREMAN_PI_STOP_OWNED`) was removed. Fix it before trusting any count.
- **The prompt produced no visible change:** read the pane before resending. It may be mid-turn, or blocked on a trust or approval prompt.
- **Pi's working directory in round 1 isn't the job worktree** (the `cd` failed or was skipped): close that pane and split again with the `cd`. Never use it anyway, and never fall back to `orca terminal create` (a separate tab).
- **The handle printed in round 2 differs, or `incarnationId` changed:** the pane was replaced. Rebind: a pane you open again yourself binds as in §1; any other pane needs the owner's confirmation.
- **Pi never starts:** the pane is a live shell, so read the actual error (PATH, bad `--session-id`, missing provider credentials).
- **The split returned an error or timed out:** it's unknown, not failed. Do §1's wait-and-count before anything else; if still unconfirmed, ask the owner to look; never retry on your own, fall back to another tab, or reuse the `SID`.
- **More than one builder pane exists:** keep one, on the right, in the foreman's tab; close the others; redo its handshake if they shared a `SID`. Record the false start in the job file.
