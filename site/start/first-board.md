---
title: Your first board with the Orca bot
menu: Your first board
lede: From nothing to a Superintendent at work on your project. It's an Orca bot: four steps set it up, once. After that you say what you want, read its plan and type one word.
find: start, get started, quickstart, install, set up, setup, begin, tutorial
sign: green | Site access | New on site? Sign in here. It takes one word.
---

## Before you start

| You need | Why |
|---|---|
| **[Orca](https://orca.dev)** 1.4.326 or later | A desktop app that runs coding agents side by side. The bot lives in it. Switch its command on before you start, since the setup looks for it: search Orca's settings for "Orca CLI". It's called `orca`, on Linux `orca-ide` |
| **Claude Code**, signed in | Runs the Superintendent, and a builder too if you have no other |
| **Codex**, signed in | Another company's eyes. It inspects every job, and nothing is merged without it. It reads the plans as well, unless you pick other readers |
| **Git, Node 18+, Python 3.9+** (as `python`) and `gh`, signed in to GitHub | What it all works with. On Windows, Git brings the Bash it needs |
| **Your project** | Its repository has to be on GitHub |

The full method also uses **Greptile** on your repository, and **Pi** with an **OpenRouter** key. When one is missing the setup says so loudly, tells you what you lose, and goes on. [What you need](what-you-need.md) has the whole list.

## What you agree to

- **It works with full access while nobody is there,** like any agent you let run alone. The guard is a guard rail, not a sandbox: it reads the commands it is given, so it doesn't see a merge inside a script file. Protect `main` on GitHub as well, where your plan has that.
- **It merges by itself,** once every check has passed. To keep merging for yourself, say so when it asks. Each pull request then waits for your yes.
- **It uses your own accounts:** your Claude plan for the work, and your ChatGPT plan for the other company's checks. Extra calls stay under the limit in the plan you say go to. A builder that you pay by use sends its own bill on top. The timer's look costs nothing.
- **A limit above zero is also for clearing the way.** When work is stuck on it, the bot may top up a key it already uses, or raise your GitHub Actions budget. It never touches a card, a plan or a subscription.
- **What you type in its chat is kept.** Your answers while the board is made go into your repository, and from your go on every message does, word for word. All of it is pushed with the records. Keep passwords, keys and private matters out of that chat from the start, above all when the repository is public.

> [!CAUTION]
> The bot is new. On 1 January 2027 it finished its first real board, on Windows 11 and on Claude: it merged eight jobs there. The owner's own try of the result was still to come. Starting with a typed `go` has been tried on throwaway projects only, and making a board out of a wish only outside Orca. A master builder has done two jobs with it. On Linux and macOS only its tests have run.

> [!TIP]
> Want to see it work with nothing at stake? After step 2, [try it on a throwaway project](#try-it-on-a-throwaway-project-first) first.

## Set it up, once

<!-- steps -->

### Put Topping Out in your project

Open your coding agent in your project's folder and paste this:

```paste
Install Topping Out into this project: clone https://github.com/kaithoughtarchitect/toppingout into scratch/topping-out-package, then read its AGENTS.md and follow it.
```

It checks your tools, then asks only what it can't find out, with a suggestion each time. It never overwrites a file you already have.

**The builder gets its own setup, once.** You get one command for it, with the model you choose. Is the builder Claude Code? Then also start `claude` once in the folder your job worktrees live in (Orca's is `~/orca/workspaces/<your project>`), and say yes when it asks whether you trust it. Later nobody is there to answer.

At the end it lists every file it added or changed. **Get them onto `main`,** or tell it to. Every job starts from a fresh copy of `main`, so what isn't on `main` isn't there.

### Make the bot in Orca

In Orca's sidebar press the **+** beside **Bots**, then **New bot**. Fill it in like this:

| Field | What to put |
|---|---|
| Name | `Superintendent` |
| Agent | Claude |
| Host | this computer |
| Who it is and what it does | leave it empty. The next step fills it in |

![Orca's sidebar: the plus sign beside Bots opens a menu, and New bot is its first line](../img/orca-new-bot.webp "The + beside Bots, then New bot.")
![Orca's New bot window, with the name Superintendent, an empty box for who it is, a host and an agent](../img/orca-bot-form.webp "From a trial in a second Orca, where the host was called Orca Server. Yours is this computer. The model there is a small one: for real work, pick a strong one.")

### Give it its timer and its guard

Open a terminal in your project's folder and run:

```sh
node scratch/topping-out-package/addons/superintendent-bot/setup/setup.mjs install --records . --apply
```

It opens a new chat with the bot. Without `--apply` it only tells you what it would do.

The **timer** wakes the bot when it has stopped with work left. The **guard** checks its merges, pushes and releases. It refuses the ones your go doesn't cover, and a merge while one of the job's reviews is missing.

### Check that it has full access

Open the bot's settings and look under **Permissions**. Orca gives a new bot full access, and it needs that to work while nobody is there.

![The bot's settings in Orca: Permissions says Full access](../img/orca-permissions.webp "The bot's settings.")

<!-- /steps -->

## Run your board

<!-- steps from 5 -->

### Say what you want done

Write it in the bot's chat, in your own words: what somebody can do when it's finished. It reads your project first.

For something small it goes straight to a plan. For something bigger it first makes a **board** with you, the list of jobs that gets you there. It asks about what is still open, one question at a time, has models from other companies look for holes in the plan, and shows you the jobs. In a trial with a made-up shop that took about ten minutes, most of them without the owner. Helper agents played the bot there, without Orca. A big plan takes longer.

Then come at most four questions about the work itself: how to measure the goal, what it may spend, who builds each job, and what you want to keep for yourself. [Good answers](../superintendent/charter-and-go.md#the-questions), if you'd like to see some.

```chat
You: Take the bookshop to launch. A customer can find a book, pay for it and get a refund.
Superintendent: There's no board for this yet, so I'll make one with you. I'd cut it into three jobs: find a book, order and pay, get a refund. Write it so?
You: Yes.
Superintendent: Who builds? I'd plan each of the three and give it to a builder, and read every change before the next order goes out.
You: Fine.
Superintendent: And do I merge each job myself once every check has passed, or hold each one for you? I'd merge them myself, and stop for the calls that are yours.
You: Merge them yourself.
```

### Read the plan, then type go

It shows you the plan in plain words and ends with one line.

```chat
Superintendent: **The goal.** Finding and keeping books: 12 checks, 3 pass today. Paying and refunds: 22 checks, 9 pass today.
**Who builds.** A builder on every job. I read each change.
**Money.** At most 40 dollars of paid calls, and 60 for rehearsals.
**Merging.** I merge each job by myself, once every check has passed.
Say "go" to start.
You: go
```

![The bot's chat in Orca. After the message Start the trial commission it lists the goal, who builds, the steps left out, merging and budgets, and ends with: Say "go" to start.](../img/orca-plan.webp "The real thing, from a trial on a throwaway project.")

A plain "yes" or "ok" to that message starts it too. A question, a "yes, but" or a "not yet" starts nothing. To change something, say it: you get the new plan, and it waits for your go again.

### Let it work

It goes on by itself, job after job. This is what you may see:

| You see | It means |
|---|---|
| It's quiet | It's building or checking. If it has stopped with work left, the timer wakes it |
| A question in its chat | A call that's yours, or something it can't get past. Answer there: only what you type in that chat counts |
| An item under **Needs you** in Orca | The same question, 10 to 20 minutes later, in case you missed it |
| A yellow note that begins with `[crew]` | Its timer and guard talking to it. Nothing for you to do |

![Orca's panel for the bot: under Needs you stands one item, Stopped: the trial is finished](../img/orca-needs-you.webp "Under Needs you, each item says what it is.")

### Try the result yourself

When the goal is met, one thing is left, and it's yours: go through the whole goal on the real product, as a customer would.

<!-- /steps -->

## Try it on a throwaway project first

Make the bot first: that's step 2. Then run this in your project's folder:

```sh
node scratch/topping-out-package/addons/superintendent-bot/setup/trial.mjs ../bot-trial
```

In a few seconds it makes a small project next to yours, and prints five steps. Its whole job is to write three lines in a file, and its remote is a folder on your computer. The third line is written after the timer has woken the bot, so you see that work too. The last step takes the bot off it again, so it's free for your own project.
