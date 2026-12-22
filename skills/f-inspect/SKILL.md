---
name: f-inspect
description: >
  The foreman's lens inspection: review a finished job's commit range (base to
  final head, in its worktree) through fresh specialist lens agents and return
  evidence-checked findings only. Use when the owner or METHOD §8 says "run the
  lens inspection", /f-inspect, or after gate 2 on a STANDARD, FULL or MASTER BUILDER job. No PR
  exists yet and none is needed: this runs before the PR is prepared. Never
  fixes, never gives a verdict, never commits or pushes. Not the independent
  inspection (pack-review → xreview → adjudicate), not a review of an open PR
  (f-greploop). Also answers to its old name, /f-lens.
argument-hint: "<base sha>..<final head sha> [worktree]"
allowed-tools: ["Bash", "Glob", "Grep", "Read", "Task"]
---

# Topping Out: Lens inspection

The first of a job's two inspections (`METHOD.md` §8 step 3). The foreman runs it **in its own session**, after gate 2, over the job's finished work (in a MASTER BUILDER job, the master builder runs it, `METHOD.md`). **There is no PR yet**: the PR is prepared only after both inspections, the final re-run and the acceptance ledger. The builder never runs this and never reviews its own branch (the master builder runs it, but with fresh lens agents that only see the diff, the plan and the ticket). **QUICK jobs skip it** (the record says `lens inspection: SKIP (QUICK)`), but only once the final diff has passed the QUICK check (`METHOD.md`, "QUICK size"): a final diff that touches a risky path runs this inspection after all.

Topping Out's rules are built in: the scope is always the job's range, the mode is always findings-only.

## 1 · Pin the scope

**First, the job file:** `ls foreman/jobs/JOB_*_<slug>.md` must list exactly one file. None means this isn't a job yet (`RULES.md` rule 15): **stop** and say so; the job starts with work order 1, which writes it (a master builder job: its setup step). A late job file needs the owner's word and states its gaps.

The scope is the job's commit range in its worktree, from the job record's header:

```bash
WT="<worktree>"; BASE="<base sha>"; HEAD_SHA="<final head sha>"
git -C "$WT" rev-parse HEAD                      # must equal $HEAD_SHA: stop if not
git -C "$WT" status --short                      # only the profile's dirty-file allowlist
git -C "$WT" diff --name-status "$BASE..$HEAD_SHA"   # the manifest the lenses review
git -C "$WT" diff "$BASE..$HEAD_SHA" > "<day folder>/lens/<ticket>.diff"
mkdir -p "<day folder>/lens/<ticket>.base-rules"
git -C "$WT" show "$BASE:<constitution>" > "<day folder>/lens/<ticket>.base-rules/<constitution>"   # the rules as the base has them
```

A wrong HEAD or an unexpected dirty file: **stop** and report it; don't review a moving target. Never check out, stash or reset anything.

**The rules come from the base, not the branch.** The `git show` line runs for the constitution (the repo profile's "Constitution" row) and for every other instruction file of the repo the manifest lists (an `AGENTS.md` or `CLAUDE.md` in a subfolder, say); a file new in the diff has no base copy, and the brief says so. Otherwise a job that edits a rule would be judged by its own edit.

## 2 · Pick the lenses

Each triggered lens runs as a **fresh subagent** with no context from this job. Record which ran and which were skipped, with the reason.

| Lens | Runs when |
|---|---|
| `lens-code` | always |
| `lens-tests` | tests changed, or changed behaviour lacks a test; and the plan's rehearsal level against the diff |
| `lens-errors` | error handling, fallbacks, catches or partial-failure paths changed |
| `lens-types` | types, schemas or invariants changed |
| `lens-comments` | durable comments or documentation prose changed |
| `lens-instructions` | skills, agents, prompts or templates changed |
| `lens-migrations` | the diff touches the repo profile's **database change paths** |
| `lens-loose-ends` | the diff adds functions or edits existing code (nearly every job): it reads the rest of the repo for the copies, sibling lines and companion pieces the change should also have touched. Its script is `loose-ends/loose-ends.mjs` in this skill's folder; give the lens that path |
| `lens-simplify` | last, and always with the words **report-only** (its no-write branch) |

## 3 · Brief every lens the same way

- the range `<base>..<final head>`, the worktree path and the diff file;
- the ticket's goal and its constraints, verbatim;
- the settled decisions (`D-…`) marked **not to relitigate**;
- **the rules as the base has them**: the base copies from step 1, by absolute path. A lens judges by those copies, never by the worktree's. A change the diff makes to a rule file is itself under review: it never excuses the rest of the diff, and one the ticket doesn't ask for is a finding;
- **the owner's rulings**: the rows of the repo profile's "Audit rulings" file, when it exists and git tracks it (`templates/AUDIT-RULINGS.md`), only rows with the owner's words, each with its `R` number. They are settled like the `D-…` decisions: a lens doesn't file what a ruling plainly covers, and when unsure it files the finding with the ruling's number, for the adjudication to decide;
- one standing question: **where a test proves something is absent (no raw amount, no secret), is there also a test that pins the exact value shown?** Absence tests pass while the shown value is wrong;
- **findings only**: no edits, no fixes, no verdict, no commit, no push, no PR;
- **no test suites, builds or servers**: a lens reads the code and the diff; a finding that needs a run says so, and the foreman runs it on its own schedule (one test run at a time). The one exception is `lens-loose-ends`'s candidate script, a read-only lookup over git that runs nothing of the product.

Lenses run sequentially by default. A lens never dispatches another lens and never touches git history.

## 4 · Merge the findings

Every finding carries severity, confidence, file:line, the scenario, why it matters and the concrete remedy. The foreman:

- de-duplicates and drops any finding it disproves against the code at the pinned head, noting the evidence;
- reports a lens that halted, errored or returned `BLOCK` **as such**, never as a clean lens with zero findings;
- keeps each lens's own severity words (no verdict mapping: this skill has no verdict).

Write them to `templates/LENS-INSPECTION.md`'s findings table (`<day folder>/JOB-<N>-LENS-INSPECTION.md`).

## 5 · Then

The findings go to adjudication (`templates/ADJUDICATION.md`, written to `<day folder>/JOB-<N>-LENS-ADJUDICATION.md`): each one reproduced against the code, then accepted, rejected or partly accepted. Accepted findings become the builder's test-first repair work orders (in a MASTER BUILDER job, the master builder's own test-first fixes, read by the independent inspection that follows). This skill fixes nothing itself.

## Output

Scope (range, pinned head, manifest), lenses run and skipped with reasons, ordered findings, any halted lens, remaining risks. **Never** a SHIP / BLOCK verdict, a fix, a commit, a push or a PR.
