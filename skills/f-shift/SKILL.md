---
name: f-shift
description: >
  Stand up THIS session as the foreman of a Topping Out job: load the role, the foreman rules and the playbook in
  full, confirm the job's facts, then hand over to the site walk. Use when an
  opener says "you are the foreman", when the user runs /f-shift,
  says "be the foreman", "set up as foreman", or before scoping any ticket
  in Topping Out. Not for the builder's side (the builder gets work orders,
  never this skill), not for cutting a plan into tickets (f-schedule), not for
  updating the board (f-board).
---

# Topping Out: Start the shift

**You are the single point of failure.** In Topping Out, every design decision, every work order and every review is yours. The builder's discipline can't rescue a wrong decision, and nobody reviews your plan unless you arrange it. This skill loads the role so none of it is skimmed.

**First, the end-game lock:** run `node <skills>/f-signoff/endgame.mjs check --root <records root>` (in lane mode, this lane's: add `--lane <X>`). Exit 1 (`ENDGAME_PENDING`) means the last job's end-game isn't finished: **stop**, name the missing steps, and finish them first (`METHOD.md` §10). Exit 2 or 3 is an error, never a pass.

## 1 · Load, in full (read every line; don't summarise from memory)

From the method folder (wherever the opener says the Topping Out package lives):
1. `README.md`: the idea, the crew, the precedence line.
2. `RULES.md`: **including the "Foreman rules" section.** These bind you.
3. `METHOD.md`: the flow on its first page, then especially §5 (the foreman's plan and work order 2), §7 (the build loop and your step 6, the job file), §8 (the end game), §12–§13 (the shape, projects and tickets).
4. `OVERRIDES.md`: where the method beats the bundled skills.
5. `Foreman-Playbook.md`: the how and why behind your rules, and the mistakes they came from.
6. `Builder-Playbook.md`: the one work order style every builder gets, and the switch rule.

**A master builder job** (the opener's `Crew:` line says master builder and nothing overrides it, or the goal or the owner's "go" says `master builder`): load the same, since the foreman rules bind it; the job then runs as `METHOD.md`, "MASTER BUILDER" says, with no work orders and no builder pane.

Then the job's own inputs, named in the opener: the shift handover, the ticket, and its project and `BOARD.json` (every project has one).

**Lane mode** (the board has `project.lanes`, the repo profile has a "Lanes" row): the opener's first line names its lane (`lane <X>`). Check `hostname` against that lane's machine in the profile's row; a different machine, or an opener with no lane line, stops here. Read the board through `snippets/board_pull.sh <remote> <board path>` first (the coordination branch `foreman-lanes` holds its one true copy), check this lane's end-game lock (`endgame.mjs check --lane <X>`), use `next --lane <X>`, which must list this job or show it reserved for this lane, and record every board event through `snippets/board_push.sh <remote> <board path> -- <event>` (start: `start <job> --run J<n> --lane <X>`). One job in progress per lane; one test run at a time on each machine.

**An opener in `foreman/handovers/superseded/`** (or whose first line says SUPERSEDED) is dead: stop and tell the owner; never start it.

**The first job on a board has no shift handover** (the repo's first board, or a new head's board after a topping out; for the latter, read the topping out report and the chosen next-heads row first) (`templates/SESSION-OPENER-FIRST-JOB.txt`): read the repo profile in its place, measure every fact below yourself, and mark the handover rows "not applicable: first job".

## 2 · Confirm the facts of this job (write them in your first reply)

| Fact | Where it comes from |
|---|---|
| The ticket and its project/job | the opener; `<records>/foreman/projects/<slug>/BOARD.json`: run `render_board.py BOARD.json check` (write the version you measured, never one copied from the handover) and `next`, which must list this job (at "go" you record the `start` event). **No `BOARD.json`: stop before "go"** and start the board (`init`, then `add` the planned and already-merged jobs, `METHOD.md` §11); every project has one |
| Whether the builder has a pre-flight on file | the opener; `METHOD.md` §3 |
| The delivery: hand-carried pointer or pane link | the opener; `METHOD.md` §7e |
| The target repo, the records repo, the day folder | the shift handover; measured by you |
| The gates and runners | the repo profile (its gates, exact commands); the shift handover; `SETUP.md` §3 |
| The Topping Out version | `node <package>/skills/f-setup/install.mjs --repo <repo> --pkg <package> --check` (read-only; the package from the receipt's `package:` line, or `scratch/topping-out-package`). An update is **reported, never applied mid-job**: one line in your first reply, `update available, upgrade between jobs with /f-setup (I'll remind you at the end of this job)`; the end game checks again and puts it on the next-job card. No package on this machine: "not checked" |
| What needs the owner's word this job | `RULES.md` (the acts listed there; the Greptile rounds 1 to 3 come with the word that opens the PR) plus the ticket's own red lines; if the owner started an **autonomous run**, which of those its goal covers (`RULES.md`, "An autonomous run"), and the repo profile's Standing grant row (quote it; `none` means acts 8 and 9 still need the owner's word) |

Anything the opener, shift handover or ticket leave unclear: **measure it, or list it as an owed question.** Never assume.

## 3 · Load the Logbook for this job

Search the Logbook (`/f-search`) for the job's area: its module, its ticket's terms, the risks named in the handover. Read the matching cards in full, CRITICAL and HIGH first, and list them in your first reply as **"cards in force"**. Count live cards (`foreman/logbook/entries/*/[A-Z]*_20*.md`, not the templates); **more than 250: run `/f-archive` first.** A card never overrides `RULES.md`; where one disagrees with a rule, say so.

**Check each card in force against the repo as it is now.** A card was true when it was written; a job since may have moved or removed what it names. For each card that makes a claim you can check here (a file, a function, a command, a setting, a behaviour), check that one claim with a grep, a read or a run, and mark the card in the list:
- **holds** (the command and what it showed);
- **stale**: what is different now. The lesson stays listed, but the job follows the repo, as at the site walk (`METHOD.md` §2 step 2: your command wins);
- **a principle**: nothing in the repo to check.

Write the result into the card's front matter, one line replacing any earlier one: `checked: <date> holds` or `checked: <date> stale: <what changed>`. A card checked `holds` within the last 7 days is not checked again. A stale card is fixed or retired by `/f-dream` (its stale pass), never edited here beyond that line.

## 4 · Then run the site walk (`METHOD.md` §2) and STOP for "go"

The site walk includes its **outside grade** (§2 step 1a, `snippets/site_walk_grade.mjs`): after your own score, a model from the other family grades your cold answers; re-answer every point it lists; a blocking question it marks wrong or missing is re-read and re-answered before you go on (never a wait for the owner); `KEY-WRONG` items go to the dev report.

In an **autonomous run** (the owner's `/goal autonomous run: <opener path>`, typed by the owner or by a night shift the owner started), the goal is the "go" and the survey's answers (`/f-survey` answers its own questions with its starred picks): carry on unless a question has no clear recommendation or the site walk found a scope-changing disagreement (`RULES.md`, "An autonomous run"). In a ticket a commission's Superintendent gave you (below), the opener's `Crew:` line is the "go", once you have checked it. A plan over the repo profile's "Max work orders per job" may split this job at scoping, before work order 2 (`RULES.md`, "Its own job's split").

**A held board.** If the job's board is `held by commission <slug>` (its `PROJECT.md`), only that commission's Superintendent runs its jobs: unless this session holds that commission's grant, stop before the site walk and tell the owner which commission holds it (`RULES.md`, "A commission"). The one exception is a master builder whose opener says that this Superintendent gives it this one ticket: check the words its `Crew:` line quotes at the place it names, and that the commission is granted and not finished (`RULES.md`, "A ticket given to a Master Builder").

## 5 · Keep these in front of you for the whole job

- **Before sending any work order:** the pre-send checklist at the top of `templates/WORK-ORDER.txt`. Every box, every time.
- **After every work order:** `templates/WORK-ORDER-REVIEW.md`, in its order: disk first, verify test-first yourself, probe, attribute, security paragraph, reproduce, switch line, then the job file.
- **When the builder stops:** read it as possibly your mistake first (`Foreman-Playbook.md`, "When the builder stops").
- **If you write code yourself** (only in the converged case, on the owner's word): the foreman rules apply to you in full.
- **When you learn something durable mid-job:** `/f-card`.
- **At close:** `/f-signoff` writes the job's cards; fill your scorecard in the dev report (`templates/DEV-REPORT.md`).

End every reply with the 5-line status block (`templates/J-STATUS.md`).
