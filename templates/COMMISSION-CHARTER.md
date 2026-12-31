# Commission charter: <title>

Saved as `foreman/commissions/<slug>/COMMISSION-CHARTER-<slug>.md` in the records repo. The Superintendent may draft it; the owner reviews it, and it is committed before the grant. Every field that states a decision quotes the owner's own words. Only the owner changes it: a change is a new commit and a new grant line. When a goal comes or goes, and at every third change, it is written anew as one text, not patched once more (`/f-commission`, step 5).

**The grant line is never written here:** writing it would change the file the grant pins. It is copied into each job file (rule 17) and kept in the owner's words log, `foreman/commissions/<slug>/OWNER-WORDS.md`.

## Goal

<What the owner should be able to do when this is done, in the owner's words.>

## Goals and measure (fixed: only the owner changes them)

| ID | Goal (short name) | Start (with evidence) | Target | Test that proves it | How it is scored |
|---|---|---|---|---|---|
| 1 | <what a user does> | <today, and why> | <the target state> | <exam, live check or demonstration> | <exact counts, verdicts, thresholds> |

- **Critical failures that block regardless of the rest:** <list>
- **What counts as unseen evidence, and what as regression:** <rule>
- **Overall targets, if any:** <e.g. a score from X to Y, and what evidence moves it>

## Scope and non-goals

- **May touch:** <systems, folders, services>
- **Out of scope:** <list>
- **Boards:** <the board(s) this commission holds; no night shift, autonomous run or other Foreman starts a job on them meanwhile>

## Budgets

| Budget | Counts | Total | Per job |
|---|---|---|---|
| Spend cap | Only extra paid spend a job adds: a live key for the walkthrough, a paid review seat, a paid step that clears a blocker (as `RULES.md` counts it for an autonomous run; exam model calls count against the rehearsal budget instead) | <USD> | <USD> |
| Rehearsal budget | Model spend on exam runs, judges, writers, solvers, triage and repair loops, used plus booked | <USD> | <USD> |

## Who builds

The owner's pick for each job (`Superintendent-Playbook.md`, "Who builds each job"). A row that names a master builder, or the Superintendent itself, is the owner's word for that ticket. What the owner types about a job later wins over its row. A builder goes by its label in the repo profile, never by its name.

| Job | Who builds it | In the owner's words |
|---|---|---|
| <board id> | <a builder / a master builder / the Superintendent itself, which skips the separate builder> | <quote> |

## Acts

The closed table in `RULES.md` ("A commission") applies. This charter may only narrow it:

| Act or step | Here |
|---|---|
| Starting each next job once the one before is merged | <covered / narrowed: …> |
| The "go" after each site walk; the survey | <covered / narrowed: …> |
| Pushing the feature branch, opening the PR, Greptile rounds 1 to 3 | <covered / narrowed: …> |
| The walkthrough the ticket asks for | <covered / narrowed: …> |
| The records pushes `METHOD.md` §10 makes | <covered / narrowed: …> |
| Adding, splitting, reordering jobs | <covered / narrowed: …> |
| Acts 8 and 9 | <no / under the standing grant row, which names commissions> |
| Merging each job, after every gate and review | <covered / narrowed: e.g. "hold every merge for me"> |
| Everything else in the table's "never" rows | never |

## Steps left out

<None. Or one line for each step of the method the owner agreed to skip, in this form, which the Superintendent bot's guard reads. The step by its name and nothing else: the plan check, gate 2, base-vs-head, the lens inspection, the acceptance ledger or Greptile. Fewer rounds of a step (one Greptile round, say) doesn't leave it out: that goes in the commission record, in the owner's words. In the brackets: `every job`, `every small job` (QUICK; for the lens inspection, while the job file says that its diff was checked for risky paths, `METHOD.md` §4), or the jobs it holds for (`job 33, 48`). The independent inspection before each merge is never skipped.>

- <the step> (<every job>): <what it protects>. The owner: "<their answer when you asked>"

## Rehearsal decisions kept by the owner

Always kept (`REHEARSAL.md`, section 10): recipe and kit changes, launches and freezes in a clean rebuild; a general repair that changes what the owner or a user hears; every score-changing exception; dropping below a set level; two or more design signals; a deviation at landing; raising either budget; opening a sealed exam outside the grant; the final walk.

Also kept here: <none, or list>

## Check-in triggers

- Half of either budget spent, then each further quarter (a budget of 0: none, its first cost is a stop)
- No measured progress after <N> jobs
- The board grown by more than <N> jobs since the grant
- <anything else>

(Plus every trigger in the Superintendent Playbook's check-in triggers, and every stop in `RULES.md` ("A commission").)

## End

Done when the measure shows every goal at target and the owner has watched the end-to-end walk. Also ends on <date, optional>, or when the owner says stop. Reaching either budget is a stop, not an end: the owner raises it (a charter change) or ends the commission. A budget of 0 is reached by the first thing that would cost.
