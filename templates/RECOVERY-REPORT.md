# Unit lines, the recovery report and briefs

Replace each bracket with a verified fact, and give its source: a command's output from the same turn, or a file and line. A field with no source says `unverified`, and nothing that depends on it runs.

**How these relate to the package's status block.** The 5-line status block (`templates/J-STATUS.md`) still ends every reply, in the chat. The **unit line** is its durable copy, written to the job file after each unit of work, so it survives a compaction. The **recovery report** is the longer form, given at the opening, after every recovery and at every handover.

## Unit line (after each unit of work, in the job record, or the commission record before work order 1)

```text
UNIT <time: ISO 8601 with its zone, e.g. 2026-12-21T10:00:00Z> | commit <sha> | changed: <what, why> | result: <evidence path> | risk: <open risk> | order: <id> <prepared|sent|acknowledged|running|done> | authority: <grant, budgets left> | next: <one action, who>
```

## Recovery report (opening reply, every recovery, every handover)

```text
Commission goal          [what the owner can do when this is complete]
Charter                  [path @ granted commit; file unchanged since: yes | no]
Board / job / PR         [board version and item] / [J-number] / [PR or none]
Operating mode           [Superintendent | Foreman + Builder | Master Builder]
Responsibility           [board owner, job lead, implementer, grant source, handoff status]
Delegated ticket         [owner's word, scope, limits, candidate review, final check, or none]
Base / reviewed head     [full commits and the worktree]
Last verified outcome    [one sentence and its evidence path]
Goals                    [each goal: start → now → target, with evidence]
Rehearsal                [level and deciding question, crew and kind of proof, exam status, revision]
Parallel work            [lane and host if enabled, other active job, shared resources]
Decision and reason      [what was chosen, the evidence, the rejected alternative]
Active work              [who holds the worktree, latest order, delivery receipt, report status]
Next test                [symbol and line range, test id, route, expected duration]
Valid evidence           [tree, environment and coverage; the gates still owed]
Open risk                [remaining failure or unverified assumption]
External effects         [drafted, authorised, attempted, confirmed, refused, uncertain, or none]
Budgets                  [spend cap and rehearsal budget: used plus booked, unresolved exposure]
Owner's words            [logged since the last unit line; transcript cross-check: matched | missing: …]
Drift                    [drift lines since the last unit line, or none]
Next safe action         [who, the condition to start, the proof that would close it]
Owner decision           [the reserved act or check-in waiting, or none]
```

## Handoff line (at a job close or a change of lead)

```text
Outcome | proof | gap | mode and authority | board owner | delivery lead | last order and receipt | next action and owner | remaining limits
```

## Builder assignment

```text
Outcome          [the result to prove, and the related findings]
Start here       [checkout, commit, file, lines, function, edit limits]
Quick check      [failing example, working control, command]
Finish           [evidence still needed, required safeguards, report location]
Return           [commit, actual results, time spent waiting, open issues, then STOP]
```

The pointer that sends it is the package's fixed pointer line, unchanged (`templates/J-STATUS.md`).

## New lead briefing

```text
Confirm the operating mode for [commission or ticket] and the source of the assignment.
Read the owner's actual instructions, the charter at its granted commit, the local rules and the repo profile.
Check the repository, worktrees, the current controller and the active PR before the board.
Read the live ticket, the crew decision, the plan in force and the verified handoff.
Tell historical examples from active instructions; resolve live conflicts before the step they affect.
Never place a Foreman between the Superintendent and the Builder.
Identify the crew and whether the rehearsal proves the retained implementation, a clean rebuild or a bounded check.
Check what was sealed, what has been used and which results still cover this revision.
Keep the original acceptance criteria intact. This brief grants no permission.
State the outcome, the roles, the source of authority, the last verified step and the next safe action.
```
