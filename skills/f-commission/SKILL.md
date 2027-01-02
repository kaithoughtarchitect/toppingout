---
name: f-commission
description: >
  Start a commission: draft its charter from the records, ask the owner only
  what the files can't answer (at most four questions), commit the charter and
  print the one grant line for the owner to paste. Use for /f-commission,
  "start a commission", "make me a superintendent for <goal>", "commission
  <goal>", to change a running charter (--amend), and to draft the next
  commission as one ends. It never grants anything itself: the owner's typed grant line
  does. Not for running the commission (that is the Superintendent, from the
  grant), a single job (the opener), or a board (f-schedule).
---

# Topping Out: start a commission

**Status: in use.** The role and the method: `Superintendent-Playbook.md`; the grant: `RULES.md`, "A commission".

The owner's whole effort: one line to start, at most four answers, one page to read, one line to paste.

```text
/f-commission <the goal, in one sentence>
```

## 0. Preconditions

1. You are in the records repo, with Topping Out installed (`foreman/method/METHOD.md`, `RULES.md` and the repo profile exist). Otherwise stop and say so.
2. A board exists for the work, or the owner names one. With none, stop and offer `/f-schedule` first: a commission runs jobs on a board.
3. No other commission is running in this records repo (with `--amend`, other than the one being amended): none holds a board (`grep -rn "held by commission" foreman/projects/*/PROJECT.md`), and no `foreman/commissions/*/COMMISSION.json` is at work (its `state` is `finished`, or `ready`, which is only a draft). The hooks bind one session per records repo, so a second commission waits. If one is running, stop and name it. Only its own Superintendent drafts the next one before it is closed (step 6).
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
| Who builds | The repo profile's "Builders", "Builder delivery" and "Master builder launch command" rows; the owner's last crew word (a `Crew:` line with its source, `METHOD.md` §4); each job's size and kind, from its ticket |
| Acts | The closed table in `RULES.md`, "A commission"; the repo profile's standing grant row (does its wording name commissions?) |
| Boards | `foreman/projects/*/BOARD.json`: open jobs, their `needs` |
| After an earlier commission | Its record, "For the next commission"; the goals it took out or left short (`commission.py <file> status`) |

## 2. Ask only what the files can't answer

One message, at most four questions (the Superintendent bot asks the same ones one at a time, in its chat), each with your recommendation first and the evidence for it:

1. **The measure.** The goals you drafted, each with its start, target and test. "Confirm, or change which?"
2. **The budgets and the triggers.** Spend cap and rehearsal budget, total and per job, with the past figures behind your suggestion; and when to come back to the owner: no measured progress after N jobs, board grown by more than N jobs. Suggest 3 and 3.
3. **Who builds.** For each job on the board: a builder, a master builder, or the Superintendent itself, and which AI, with your suggestion and its reason (`Superintendent-Playbook.md`, "Who builds each job"). Say what the third way skips.
4. **What stays with the owner, and what is skipped.** Anything in the closed table of acts the owner wants kept, for example "hold every merge for me", or "none". By default the Superintendent merges each job itself after every gate and review. Then any step of the method their words would skip, below.

Skip any question the owner's sentence already answers. Never ask what a file answers. **Who builds is asked unless the owner's own message picks it for these jobs:** a line from an older text, a handover or another kind of work ("you write the code") is quoted in the question, never taken as the answer.

**Never let a step go quietly.** Compare the owner's message, and any handover or way of working it names, with the method. Where it would skip a step (the separate builder, an inspection, a review round, a job paper), name the step and what it protects, and ask. Words that name no step ("few papers", "work in series", "keep it light") skip none: ask which step they mean. A small (QUICK) job without the lens inspection is a step left out too: ask once, for every small job. The independent inspection before each merge is never skipped.

## 3. Draft the charter

Fill `templates/COMMISSION-CHARTER.md` at `foreman/commissions/<slug>/COMMISSION-CHARTER-<slug>.md`:

- every field that states a decision quotes the owner's words from step 2, or the sentence they started with;
- the "Who builds" table has a row for each job, with the owner's answer to question 3; a builder goes by its label in the repo profile, never by its name;
- the acts table copies the closed table and applies only the owner's narrowing;
- "Steps left out" lists a step only with the owner's answer to that question, never as something already settled, one line for each step in the template's form (the Superintendent bot's guard reads it);
- the board line says which boards the commission holds.

Then show the owner a short summary (the goal, each part with its target, budgets, triggers, who builds each job, anything narrowed, any step left out, and the hooks you will install for the tool the Superintendent runs in, with the file they go in) and the charter's path. Change it until the owner says it is right.

## 4. Commit and print the grant line

1. Commit the charter in the records repo, by explicit path, subject line only (`Commission charter: <slug>`), as `METHOD.md` §10 step 9 sets for records commits. Do not push. (The board is marked as held only once the grant is used: `RULES.md`, "A commission".)
2. Read the commit id: `git log -1 --format=%h -- <charter path>`.
3. **Start the commission's record**, `foreman/commissions/<slug>/COMMISSION.json`, with `.claude/skills/f-commission/commission.py` (each event is a command; the tool refuses anything out of order):

   ```text
   C="python .claude/skills/f-commission/commission.py foreman/commissions/<slug>/COMMISSION.json"
   $C init --slug <slug> --name "<short name>" --charter <charter path> --commit <commit> --approved <today> --outcome "<the goal>" --stall-after <trigger>
   $C goal --id 1 --name "<goal 1>" --how "<its test>" --unit <unit> --better higher|lower --start <start> --target <target>   (one per goal)
   $C budget extras --limit <spend cap>
   $C budget testing --limit <rehearsal budget>       (0 for either when the owner wants nothing spent: any spend is then a stop)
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

**In the Superintendent bot** (the `SOUL.md` in your folder makes you one) leave out steps 4 to 6: its hooks are in place, and the owner's typed `go` stands for the line (`RULES.md`, "A commission"). Do what `SOUL.md`, "Starting", says instead.

## 5. Changing a charter later

The same skill with `--amend <slug>`: show the current charter, take the owner's change in their words (a raised budget, a changed goal or trigger, a goal left for later, a narrowed act, a step left out), commit it, then record it. Change the line that says it (the goal's row, the budget's, the merge row, "Steps left out"), and never write a note beside it: the Superintendent bot's guard reads those lines, so a merge the owner holds back in a note isn't held. Who builds a job needs none of this: the owner's typed answer in the Superintendent's chat is enough.

```text
C="python .claude/skills/f-commission/commission.py foreman/commissions/<slug>/COMMISSION.json"
$C amend --commit <new commit> --approved <today> [--outcome "<the goal>"] [--stall-after <n>]
$C budget extras --limit <new cap>        (only what the owner changed)
$C goal --id <n> ...                       (a changed goal keeps its measurements; a new id adds one)
$C take-out --goal <n> --why "<their words>"     (a goal they leave for later; `goal --id <n> ...` brings it back)
(a changed check-in number: --stall-after <n> on the amend line)
```

Then print the new grant line with the new commit (in the Superintendent bot, ask for their `go` instead). Until the owner submits it, the commission waits for them and the record takes no work (no measurement, merge, spend or board change): the board page shows the line to paste, and the recovery tells the Superintendent to wait. The Superintendent records the owner's new line with `$C grant`. A wrong commit is corrected with another `amend --commit`. `amend --cancel` puts back what the last grant covered: the commit, the goals, the budgets, the outcome, the approval date and the stall count.

**Write it anew once it has changed enough:** when a goal is added, taken out or replaced, and at every third change. A charter made of patches is hard to read, and the Superintendent reads it after every compaction. So fill the template again, as if it were drafted today:

- **Only what counts now:** the goals and their targets (one that is reached already stays), the jobs still to do and who builds each, the money as it stands, what the owner keeps, what is left out. No "changed on", and no goal crossed through: git has the old text.
- **Every decision of theirs that still holds is in it,** in their words, with its date.
- **Then have the two compared.** Give one new helper agent the old text (`git show <commit>:<charter path>`), the new one, the words log and which jobs are merged, and ask it one thing: which goal, measure, limit, kept act, step or decision of the owner's is in the old text, and is missing or weaker in the new one without the owner having taken it back? Put each back, or ask them.
- **The owner sees what changed,** and not the whole text again.

## 6. The next one

When a commission ends, its Superintendent drafts the one after it (`Superintendent-Playbook.md`, "The next commission"). Steps 1 to 4 hold, but for this:

- The goal comes out of the last record's list and is proposed to the owner. No sentence of theirs starts it.
- Each goal's start is measured again, never copied.
- What they chose last time (who builds, the money, what they keep, a step left out) is your suggestion, quoted with its date. It is not their answer for these jobs: that comes with the end card.
- The charter is committed and its record made before the old commission closes, which then names it: `close ... --next <slug>`. They reach main with the closing records, and a draft grants nothing there either. Step 4.4 falls away, since the hooks are there. The grant line is printed after the close.
