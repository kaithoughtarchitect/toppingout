# J<N> plan: <KEY>, <goal>

**File:** `<day folder>/JOB-<N>-PLAN.md`, this name exactly (the scoping beside it is `JOB-<N>-SCOPING.md`).

**By:** the foreman, <date> (the foreman always plans: `METHOD.md` §5). **Built on:** `<scoping file>` (forks F1–F<n> settled). **Cold-read by:** `/f-plancheck` on <date> (`gate: plancheck` line below; seats <families>), findings applied or answered: <list or "none">.
The builder receives this as **the plan in force** in work order 2 and copies it into the job file's Phases 1–4.

## 1 · Requirements
Every acceptance criterion and scope clause, **verbatim** (original language), numbered R1..Rn, each with how it will be met or why it's NOT MET (and whose decision that is).
Explicit exclusions: what belongs to other tickets, with the evidence.

## 2 · Design
Components (new modules, classes, signatures), data flow for each path, error handling (every failure → an exact typed error), what is injected, what is never imported, what does not change (defaults, routes, schema).

## 3 · Tasks

| Task | Owns (files) | Decisions it carries | Tests that must FAIL first | Existing tests to run before its commit |
|---|---|---|---|---|
| T1 | | D-… | | |

A work order may carry one or several tasks, one commit and every check per task (`METHOD.md` §7). Repairs from a review go in PART A of the next work order, or a `<m>b` correction; several findings are triaged by root cause first, and a batch's root causes go in as tasks of their own (`METHOD.md` §8, "Root-cause triage").

## 4 · Verification points
The table `/f-signoff` and the acceptance ledger read (columns exactly):

| # | Risk | Type | Description | Requirement | Selector/Probe |
|---|---|---|---|---|---|
| VP1 | P0 / P1 / P2 / P3 (from the blueprint; none given: P2) | positive / negative | | R… | test name, or for P0 the mutation probe id |

At least 3 negative VPs.

## 5 · Proof plan
Unit tests per task; the database proof (which disposable DB, and that it can fail first); the mutation probes (one per guard, written with the guard); base-vs-head at the end.

## 5b · Rehearsal
Every job chooses a level (`REHEARSAL.md` §2); level 0 is the proof plan above and costs nothing extra. `/f-signoff` refuses a close whose plan has this section without a level line.

**Level:** <0 | 1 | 2 | 3> · **decided by:** <the question from `REHEARSAL.md` §2 that fits> · **set earlier by the charter or a plan:** <level, or none; going below it is the owner's word>
**If level 0, why a deterministic check proves the whole requirement:** <reason>
**Crew and kind of proof (level 1 and up):** <Superintendent + Builder | Foreman + Builder | Master Builder> · <retained implementation | clean rebuild | bounded check> (the rest of `templates/REHEARSAL-PLAN.md` goes in the job folder, with the behaviour contract, `templates/BEHAVIOUR-CONTRACT.md`)

## Plan check findings

<f-plancheck writes its `**gate: plancheck**, …` line here, on its own line directly under this heading, unprefixed: request the gate explicitly, since a job PLAN isn't under `foreman/blueprints/ready/`> One read per plan; a second only on the owner's word (check first: `grep -nE '^\*{0,2}gate: plancheck'` on this file). Findings are copied here from f-plancheck's output by the foreman (`METHOD.md` §13, the transfer step). The decisions above are not rewritten: each finding's fate is recorded here.

| # | Finding (with its evidence) | Fate | Why |
|---|---|---|---|
| F1 | <claim, file:line or scenario> | applied / rejected / answered | <what changed, or why not: e.g. reopens D-3, no evidence, style only> |

**result:** <pass | fail>

(That line is the plan author's, the foreman or in a master builder job the master builder, never f-plancheck's, which gives findings and no verdict. Filled on one line once every finding has its fate. `pass`: gate 1 is done and work order 2 can go. `fail`: a finding forces a real design change, so a second read is owed, on the owner's word (`METHOD.md` §13 rule 1). The progress bar counts the job's tasks as they stand at this point, from the job file's Phase 4 or, until the plan is copied there, from §3: `skills/f-board/progress.mjs`.)

## 6 · Risks and outward decisions
Anything that needs the owner's word, stated as NOT done unless given.
