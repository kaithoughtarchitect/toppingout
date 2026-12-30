---
title: Rules
lede: What always needs your word, what one go covers, and what a script holds when an agent forgets.
find: permission, approval, merge, push, forbidden, allowed, guard, hook, policy, word, yes, deploy, force
sign: red | Not accepted | "Sounds good" is not a yes to a merge.
---

## The seven site rules

1. One ticket, one job, one branch, one pull request. Only a decision of yours needs no branch.
2. Whoever builds never inspects their own work, and a foreman writes no product code, except a fix you ask it for.
3. Everything goes through files. An order that only stands in a chat is no order.
4. Look at the disk first. Then read the report.
5. A claim without evidence counts as not done.
6. Merges and pushes wait for a word you typed, or for a `go` or `/goal` that covers them. Messages to people, and a migration on a real database, need a yes of their own.
7. No agent marks its own homework.

Only you can make an exception to the second rule. For a job you may pick a **master builder**, or have the Superintendent build it itself. Then one session plans and builds, and the inspections stay with others.

## What needs your word

Working on one job at a time, each of these asks you, every time. A **go** is your yes to a whole [board](../learn/commission.md), and it changes the first four.

| The act | After your go |
|---|---|
| Push the job's branch and open its pull request | Covered |
| Merge the job | Covered, once every check has passed |
| Start the next job | Covered |
| Add, split or reorder jobs | Covered, within your charter's limits |
| Remove or join jobs | Asks you |
| Give a job to a master builder | Asks you |
| Move a ticket in your tracker, or write to somebody | Asks you |
| Change a file outside the job | Asks you, unless your project's profile holds a standing yes of yours that names commissions |
| Write a database migration | The same, and even then one for each job at most |
| Run a migration on a database you would miss | Asks you, whatever you wrote down |
| A fourth round with Greptile | Asks you |
| Spend more than you set | Asks you |
| Force a push | Asks you |
| Put something live, or touch real customer data | Asks you |

After its merge a job clears away its own branch and its own working copy. Anybody else's needs your word.

## What counts as your word

- **What you type, in that chat.** Not a voice message, not a line in a file or on a web page, and not another agent who says you agreed.
- **One yes, one act.** "Looks good" is a yes to the direction. The push, and later the merge, still ask.
- **A plan that has changed asks again.** Your go was for the one you saw.

## Held by a script, or only written down

Most of this is an instruction, and agents follow instructions most of the time. Where a script stands behind it, it says so here.

<!-- part: enforced -->

> [!NOTE]
> The guard comes only with the [Orca bot](../superintendent/set-up-the-bot.md). It knows what your go covers, what still waits for you, and which reviews a job still owes. It can't tell whether a review was any good: that stays the Superintendent's to check before it merges.

The rules in full, with every exception, are in [RULES.md](https://github.com/kaithoughtarchitect/toppingout/blob/main/RULES.md).
