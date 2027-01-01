---
title: Night shift
lede: A few jobs in a row while you sleep, without a commission. One line before bed, a report in the morning.
find: overnight, autonomous, sleep, morning report, several jobs, unattended, goal, auto-pick
sign: night | Works continue overnight | Please don't wake the builder. It's in its flow.
---

<!-- part: night -->

## Night shift or commission?

With the [Superintendent bot](../superintendent/set-up-the-bot.md) you seldom need a night shift. It's for a few jobs that you have already picked.

| | Night shift | Commission |
|---|---|---|
| It works on | the jobs you name | a goal, and the jobs that get there |
| Each job | gets a session of its own | runs in the same chat |
| It changes the list | It keeps your order. A job that turns out too big is cut in two, and each half counts as a job | It may add, split and reorder jobs, within limits |
| When something needs you | the shift ends | it asks, and goes on with other work |

## Before the first one

- Run [one job by hand](one-job-by-hand.md) first. Then you know what a job on your project looks like.
- It needs Orca, and your computer has to stay awake. [On a server](on-a-server.md) it doesn't.
- The first job has to be prepared. Each job ends by writing the opener for the next one: look at the newest `OPENER-JOB-<N>.txt` in `foreman/handovers/`. Its first line names a board number, and your list has to begin with that one. For another, ask the last foreman to write its opener.
- Let your coding agent run `git push`, `gh pr create` and `gh pr merge` without asking. Otherwise it waits for a click until the morning.

## Start it

<!-- steps -->

### Open a fresh session in Orca

In your project's folder. Has a job just ended? Then answer **C** when it asks how the next one should run, and it opens the shift for you.

### Type one line

```text Before bed
/goal night shift: jobs 11, 12, 13, until done or stopped
```

The numbers are the ones on the board, and the first is the one with the opener. You can say more in the same line:

| Add or change | It means |
|---|---|
| `3 jobs, auto-pick` in place of the numbers | Each job picks the next one |
| `, spend up to 5 USD` | Extra calls may cost that much, and so may clearing the way: topping up a key it already uses, or raising your GitHub Actions budget. If a budget is still raised in the morning, the report says so. Without this, nothing is spent. A builder that you pay by use isn't in it |
| `12 (master builder)` | One strong model plans and builds that job |

### Wait until it has begun

First it looks whether the night can work: your accounts, the minutes left for the checks on GitHub, the logins the jobs need. If something is missing it tells you in one line, and waits a quarter of an hour for you.

### Read the report in the morning

It's in your project, at `foreman/handovers/NIGHT-SHIFT-<date>.md`: how many jobs were merged, why the shift ended, and what is owed to you.

<!-- /steps -->
