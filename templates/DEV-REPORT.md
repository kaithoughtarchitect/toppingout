# Development Report <Month day, year> (<Weekday>): <the day's lesson, as a phrase>


> **Placement.** One report per work-session date. <If a job spans two dates, say where its records live.>

**The day in one line.** <What existed before, what the ticket added, the proof, the PR and merge sha. Whether there was a migration.>

**The lesson the day is named for.** <The one failure or surprise worth carrying forward, told plainly, including the foreman's own mistakes.>

---

## Work log

| When | What |
|---|---|
| | Site walk: <score, re-answers, disagreements with the shift handover>; outside grade: <grader, right / partial / wrong, points re-answered, `KEY-WRONG` questions for the next key, or not graded: why> |
| | Scoping: <forks settled, notable measurements> |
| | Work order <m> (the builder): <what, commits, captures> |
| | Gate <1/2>: <findings count, blocking ones> |
| | Lens inspection (f-inspect, or SKIP (QUICK)) / independent inspection (xreview): <findings and claims, dispositions> |
| | PR #<n> opened, checked in the browser, Greptile rounds <n, each score> or none, description checked, merged, proved by the tree check (`METHOD.md` §10 step 3) |

## At a glance

| | |
|---|---|
| Merge | `<sha>`, parents `<a>` (+ `<b>`), in `<remote>/<main>`; `M^{tree}` `<tree>` = expected tree `<tree>` (the reviewed head's; with main merged into the branch, that head's) |
| Commits / files / lines | <n> / <n> / +<a> −<r> |
| Tests added | <n>, plus <DB proofs> |
| Test time | <n> whole-suite runs and <m> other runs, <h:mm> in all (`python snippets/run_times.py <day folder>`); the slowest tests (the script lists them). More than 2 whole-suite runs on this machine in a job (the plan is 1, `METHOD.md` §8 step 6; runs in Burst aren't counted), or a whole suite over 15 minutes, goes on the board as a speed ticket. With Burst: its runs and machine time (the script's "in Burst" line). **The speed line**, word for word, or `none`: `python snippets/run_times.py <day folder> --suggest --profile <the repo profile>`, plus `--service <gate name>` for each gate that needs a database or another service |
| Autonomous run notes | survey answers it gave itself, any in-scope option taken over a starred pick, every pick taken on a second opinion (`decided under the autonomous run, second opinion agreed`: the question, the pick, why), every blocker cleared (what, cost, undone or owed), usage-limit pauses (when and how long), or "not an autonomous run" |
| Logbook upkeep | catch-up: <n jobs, n cards, or none>; dream: <proposal id, n merges / supersessions, n left for the owner, or not due>; distill preview: <path, n bullets waiting for `/f-distill`, or not due> |
| Split under the autonomous run | `no`, or: the parent job, its children, the work-order count, the goal's words (`RULES.md`, "Its own job's split") |
| Extra paid spend | $<n> (a live key, a paid review seat, a paid step that cleared a blocker; the command or usage reading it came from; for a blocker: what, why, from and to, and the undo done), or $0. Never the builder's own bill |
| Footprint misses | files the merge changed outside the job's `footprint`, `barriers` and the board's noise files, and declared folders it never touched (`/f-signoff` Step 3.2b, recorded with `footprint-check`), or `none`, or `no footprint on this board` |
| Probes | <n>/<n> bite |
| Difficulty | rated <n> (<items>; planned <p> at the cut, when it differs), recommended <standard / strong>, built by <standard / strong> (the owner's pick, or the default in an autonomous run or a night shift). Then one of: `held`; `off: rated <n>, went like <m>` with why; `not valid: builder swapped at work order <n>, <why>`, or `not valid: master builder` (no builder was picked from the rating). **Off** means: rated 1 or 2 and the job had a HALT, more than 3 repair work orders, or a real bug past the builder's reviews; or rated 4 or 5 and it had no corrections and finished at or under its estimate. A third `off` in a row (read the last two dev reports) gets a Logbook card on the checklist (`/f-card`), for `/f-distill` |
| Ripple | `no change of plan`, or the "Changes of plan" lines this job added and the jobs `ask`ed for each (`METHOD.md` §10 step 6a), or `none still assumes it` |
| Findings | gate 1 <n>, work order reviews <n>, gate 2 <n>, lens inspection <n or SKIP> (accepted <n>), independent inspection <n> (accepted <n>), Greptile <rounds, findings> (accepted <n>), fix review <n> |

## The foreman's scorecard (grade yourself as honestly as the builder)

| Question | This job |
|---|---|
| Work orders that needed a `<m>b` correction because of *your* error | |
| Real bugs that got past your reviews to the independent inspection | |
| Did you break "existing tests before commit"? | |
| Did you claim anything you hadn't checked on disk or on the remote? | |
| Work orders for the ticket (against the estimate at planning) | |

## Learnings
Numbered, each: what happened → the rule it becomes → where the rule now lives (work order template, RULES.md, shift handover gotchas).

## Owed
Every decision or act still waiting for the owner's word.
