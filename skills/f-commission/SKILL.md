---
name: f-commission
description: >
  Start a commission: draft its charter from the records, ask the owner only
  what the files can't answer (at most four questions), commit the charter and
  print the one grant line for the owner to paste. Use for /f-commission,
  "start a commission", "make me a superintendent for <goal>", "commission
  <goal>". It never grants anything itself: the owner's typed grant line
  does. Not for running the commission (that is the Superintendent, from the
  grant), a single job (the opener), or a board (f-schedule).
---

# Topping Out: start a commission

**Status: experimental.** The role and the method: `Superintendent-Playbook.md`; the grant: `RULES.md`, "A commission".

The owner's whole effort: one line to start, at most four answers, one page to read, one line to paste.

```text
/f-commission <the goal, in one sentence>
```

## 0. Preconditions

1. You are in the records repo, with Topping Out installed (`foreman/method/METHOD.md`, `RULES.md` and the repo profile exist). Otherwise stop and say so.
2. A board exists for the work, or the owner names one. With none, stop and offer `/f-schedule` first: a commission runs jobs on a board.
3. No other commission is running in this records repo (with `--amend`, other than the one being amended): none holds a board (`grep -rn "held by commission" foreman/projects/*/PROJECT.md`), and no `foreman/commissions/*/COMMISSION.json` is still open (its `state` isn't `finished`). The hooks bind one session per records repo, so a second commission waits. If one is running, stop and name it.
4. Nothing here grants anything. You write files and print a line; the owner types or pastes the grant.
5. A tool that doesn't load skills can follow the same steps from `templates/START-COMMISSION.txt`.

## 1. Read before asking

Collect, from files and commands only, each with its source:

| For the charter field | Read |
|---|---|
| Goal | The owner's sentence; the blueprint, `PROJECT.md` and the board's head |
| Goals and measure | Acceptance lines and verification points in the board's tickets and the blueprint; any existing exam, ledger or score the records name |
| Scope and non-goals | The blueprint's scope, `AGENTS.md`, the repo profile's reserved paths |
| Budgets | The repo profile; past jobs' "Extra paid spend" lines and rehearsal spend in their dev reports, for a suggested figure |
| Acts | The closed table in `RULES.md`, "A commission"; the repo profile's standing grant row (does its wording name commissions?) |
| Boards | `foreman/projects/*/BOARD.json`: open jobs, their `needs` |

## 2. Ask only what the files can't answer

One message, at most four questions, each with your recommendation first and the evidence for it:

1. **The measure.** The goals you drafted, each with its start, target and test. "Confirm, or change which?"
2. **The budgets.** Spend cap and rehearsal budget, total and per job, with the past figures behind your suggestion.
3. **The triggers.** No measured progress after N jobs; board grown by more than N jobs. Suggest 3 and 3.
4. **Narrowing.** Anything in the closed table of acts the owner wants kept, for example "hold every merge for me", or "none". By default the Superintendent merges each job itself after every gate and review.

Skip any question the owner's sentence already answers. Never ask what a file answers.

## 3. Draft the charter

Fill `templates/COMMISSION-CHARTER.md` at `foreman/commissions/<slug>/COMMISSION-CHARTER-<slug>.md`:

- every field that states a decision quotes the owner's words from step 2, or the sentence they started with;
- the acts table copies the closed table and applies only the owner's narrowing;
- the board line says which boards the commission holds.

Then show the owner a short summary (the goal, each part with its target, budgets, triggers, anything narrowed, and the hooks you will install for the tool the Superintendent runs in, with the file they go in) and the charter's path. Change it until the owner says it is right.

## 4. Commit and print the grant line

1. Commit the charter in the records repo, by explicit path, subject line only (`Commission charter: <slug>`), as `METHOD.md` §10 step 9 sets for records commits. Do not push. (The board is marked as held only once the grant is used: `RULES.md`, "A commission".)
2. Read the commit id: `git log -1 --format=%h -- <charter path>`.
3. **Start the commission's record**, `foreman/commissions/<slug>/COMMISSION.json`, with `.claude/skills/f-commission/commission.py` (each event is a command; the tool refuses anything out of order):

   ```text
   C="python .claude/skills/f-commission/commission.py foreman/commissions/<slug>/COMMISSION.json"
   $C init --slug <slug> --name "<short name>" --charter <charter path> --commit <commit> --approved <today> --outcome "<the goal>" --stall-after <trigger>
   $C goal --id 1 --name "<goal 1>" --how "<its test>" --unit <unit> --better higher|lower --start <start> --target <target>   (one per goal)
   $C budget extras --limit <spend cap>
   $C budget testing --limit <rehearsal budget>
   ```

   Commit it by explicit path (`Commission record: <slug>`). The Superintendent records the grant itself, at its first hour.
4. **Install the hooks** for the tool the Superintendent will run in (the tool of this session if the owner pastes here):

   ```text
   node .claude/skills/f-commission/hooks/hook.mjs install --tool claude|codex|agy --records . --apply
   ```

   For Claude Code they go in `.claude/settings.local.json`, this machine's own. For Codex, tell the owner to open Codex in this repo and trust the hooks with `/hooks`: until then Codex skips them silently. Another tool has no hooks: say that the manual fallback applies (`Superintendent-Playbook.md`, "Without working hooks").
5. Print, alone on its lines, ready to paste:

```text
/goal commission: <charter path> @ <commit>, until done or stopped
```

6. Say where to paste it: in this session, which then becomes the Superintendent and runs the first hour (`Superintendent-Playbook.md`, "The first hour"), or in a fresh session started with `templates/SUPERINTENDENT-OPENER.txt` filled with the same path and commit.

**Never type, paste or send the grant line yourself.** It counts only when the owner submits it.

## 5. Changing a charter later

The same skill with `--amend <slug>`: show the current charter, take the owner's change in their words (a raised budget, a changed goal or trigger, a narrowed act), commit it, then record it:

```text
C="python .claude/skills/f-commission/commission.py foreman/commissions/<slug>/COMMISSION.json"
$C amend --commit <new commit> --approved <today> [--stall-after <n>]
$C budget extras --limit <new cap>        (only what the owner changed)
$C goal --id <n> ...                       (a changed goal keeps its measurements; a new id adds one)
(a changed check-in number: --stall-after <n> on the amend line)
```

Then print the new grant line with the new commit. Until the owner submits it, the commission waits for them and the record takes no work (no measurement, merge, spend or board change): the board page shows the line to paste, and the recovery tells the Superintendent to wait. The Superintendent records the owner's new line with `$C grant`. A wrong commit is corrected with another `amend --commit`. `amend --cancel` puts back what the last grant covered: the commit, the goals, the budgets, the approval date and the stall count.
