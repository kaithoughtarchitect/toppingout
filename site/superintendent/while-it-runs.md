---
title: While it runs
lede: What it does when you aren't there, and where to look when you are.
find: timer, status, progress, board page, guard, wake, fresh look, limit, quiet, overnight, night, refuse, skills, rules, AGENTS.md, next step
sign: night | Works continue overnight | Quiet, please. It's checking.
---

## The board page

This is a whole board with a Superintendent on it. The project is made up. The page is what yours looks like.

<!-- part: board -->

You find yours in your project, at `foreman/projects/<name>/board.html`. Open it in any browser. It brings itself up to date every minute.

| Where to look | What it tells you |
|---|---|
| The band at the top | How it goes, in two or three words, and how many jobs are done. "Put off" means you said it can wait |
| **Needs you** | Only what waits for your answer now |
| **Now** | The job being built, in plain words, and where it stands. Its bar counts steps that have left proof |
| **Goals and budgets** | How far each goal is, and the money |
| The bones of the fish | Every job, and what it's waiting for. Click one for its details |
| The lines at the bottom | What is owed for later, every job, and the full finish line. They open with a click |

## It runs the whole method

The bot is Topping Out, in one chat. Every job goes through [every step](../learn/one-job.md), each with its own skill and its own paper, also a small one. But a long chat forgets, so three things don't depend on its memory:

| What | How |
|---|---|
| Your project's own rules | Its `AGENTS.md` or `CLAUDE.md` stays in front of the bot, as in any session in your project, also after the chat was squeezed |
| Where the job is | Each time the bot is sent on or woken, a hook names the next step and the skill that does it. It reads that from the job's papers, not from the chat. A step you left out isn't named, and a merge you hold stays yours |
| The end of a job | One job is closed before the next goes on: its report, the next ticket, the research for it, the board, the handover. Until then the guard holds the next one. After the last job on a board it asks you: one more job, or is the board done? |

## Between two jobs

One Superintendent runs the whole board in one chat, on purpose: it keeps the whole picture. That's also how a wrong idea from the first day can stay.

So after every job a new agent has a look, one that has seen nothing of the chat. It reads the charter and the results, makes up its own mind, and only then reads the plan. The Superintendent has to answer each of its points in writing. A point about the goal, the measure or the money goes to you.

## The timer

Every ten minutes a small script looks at how the bot is doing. It uses no model, so looking costs nothing.

| It finds | Then |
|---|---|
| work going on | It leaves the bot alone |
| that it stopped, with work left | It wakes it, ten minutes after its last sign of life |
| a plan that is used up | Orca carries on after the reset. If that hasn't worked after six hours, the timer wakes it |
| that you pressed Stop, or a stop that waits for you | It leaves it alone |
| three wakes in a row that moved nothing | It gives up, writes down why, and tells you |

## The guard

Before the bot runs a command, a hook reads it.

| It reads | Goes through | Is refused |
|---|---|---|
| A merge | A pull request of this project, under your go, once the papers of its job show [every check](../learn/one-job.md) as passed: the reviews, the proof for each requirement, Greptile | When the charter isn't the one you saw, while that job is held for you, or while a review is missing |
| A push | A job's branch, once the job before it is closed, and records to `main` | A force push, and product code straight to `main` |
| The usual commands for a release or a deploy, or new rules for `main` | Never | Always |
| A file it writes | Code and records | Its own hooks, its timer, and the record of your words |

On its first real board the guard refused two commands: a merge sent from the wrong folder, and a product file on its way to `main`. The bot put both right within seconds.

> [!CAUTION]
> It's a guard rail, not a sandbox. It reads the command it is given, so it doesn't see a merge inside a script file, or a deploy tool it has never heard of. For a merge that waits for you it sees that you have answered, not what you said: reading your answer is the Superintendent's own work. And it sees that a review says "pass" for this code, not whether the review was any good. Protect `main` on GitHub as well, where your plan there has that.

## Ask it from outside

You don't have to disturb it to know how it's doing. In your project's folder:

```sh
node scratch/topping-out-package/addons/superintendent-bot/setup/setup.mjs status
```

It shows which commission runs, what waits for you, when the timer last looked and what it saw, and what was refused.
