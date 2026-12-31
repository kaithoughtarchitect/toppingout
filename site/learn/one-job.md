---
title: One job, start to end
line: The steps of every job, and what each one stops.
lede: Every job that builds something goes the same way, big or small. The first four steps are done once for the whole board. These are the other seven, done for each job on it.
find: steps, order of works, process, workflow, pull request, merge, test first, work order, quick
sign: yellow | Caution | Seven steps. Please use all of them.
---

<!-- part: job-steps -->

Steps 01 to 04 are in [lesson 3](goal-to-board.md): settle, plan, check, cut.

## Start the shift

The first job on a board has no notes to go by, so it reads your project's profile and the board, and measures the rest itself. Every later job begins with the notes the last one left. The foreman answers questions about them from memory, and a model from another company marks the answers. Then it checks the notes against the code. **Where they disagree, the code wins.**

After that it plans this one job, and strangers read the plan, as they did for the board.

**What it stops:** starting from yesterday's picture of the project. On 13 past jobs, agents that marked themselves missed about half of the details an outside reader found.

## Build

Before the first change, the job writes down where things stand: what each check says now, and whether the last full test run on `main` was green. It's the only honest answer to "was that red before we touched it?"

Then the builder gets one small order at a time. Each names the files, the tests that must fail first, and what done means. It writes the test, sees it fail, writes the code, sees it pass, commits and stops. The foreman looks at the disk first, and only then at the report.

**What it stops:** a test written after the code, to fit the code.

## Inspect

Two inspections, and neither is skipped because the other found nothing.

| Inspection | Who | What it reads |
|---|---|---|
| First | Up to nine fresh agents, each with one thing to look for: the code, the tests, errors, types, comments, database changes, instructions, loose ends, and whether it could be simpler | Everything the job changed |
| Second | One model from another company, in a new session | The same, with your goal and your limits, and nothing about who built it |

They find and never fix. The foreman makes each finding happen before it accepts it, and the builder puts it right, with a test first.

**What it stops:** the mistake that looks right to whoever made it.

## Open the pull request

First every requirement needs its evidence in one table, the [ledger](proof.md#the-ledger). Then the branch goes up, with the proof written in the pull request.

**What it stops:** "it should work".

## Review the pull request

On GitHub, Greptile reads it. Your go covers three rounds, and a fourth asks you. If your project works without Greptile, the pull request says so. Your project's own checks run on a clean machine that nobody in the job controls.

**What it stops:** "it works on my computer".

## Merge

Only under your go, or on your word, and only when every required check is green. Afterwards what landed on `main` is compared, file by file, with what was reviewed. If they differ, the work stops and you hear about it.

**What it stops:** something landing that nobody looked at.

## Close

The record is filed, the lessons are written down, the next job is chosen and researched, and the notes for it are ready. Nothing new starts before that is done. This is one of the few rules a script holds.

**What it stops:** the end of a job that gets skipped because the next one is more fun.

## A small job takes a shorter way

If you agree, a small job with little risk can have one inspection instead of two: the one by the other company. Before the first is left out, the list of files that really changed is checked. A file about the database, permissions, packages or your checks on GitHub puts the job back on the full way, and so does a finding about security, or about two things happening at once.

## In one line

**It stops a step from being skipped just because the last job went well.**
