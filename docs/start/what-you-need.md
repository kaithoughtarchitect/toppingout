# What you need

Every tool, what it does here, and what you can leave out. Tick what you have, and the pass says what is still missing.

- Site induction Kit check
- Tick what you already have.
- To start the bot and its first board
- Orca 1.4.326+
- Claude Code
- Codex
- GitHub, and gh
- Git
- Node 18+
- Python 3.9+
- Bash
- For every check the full method
- Greptile
- Pi
- OpenRouter key
- When you want it optional
- Gemini, by agy
- A Linux server
- Daytona, for Burst

## The kit to start

With these eight you can set up the bot and run a board.

| Tool | What it does here |
|---|---|
| **Orca** 1.4.326 or later | The bot lives in it: its chat, its timer, and the terminals it works in |
| **Claude Code**, signed in | Runs the Superintendent. It can build, too |
| **Codex**, signed in | Another company's eyes. It reads the plans and inspects every job, and nothing is merged without it |
| **GitHub** and `gh`, signed in | Work reaches `main` only through a pull request |
| **Git** | Every plan, job and lesson is a file in your repository |
| **Node** 18 or later | Runs the installer and the checks |
| **Python** 3.9 or later, as the command `python` | Draws the board. On Mac and Linux the bot calls it `python3` |
| **Bash** | The jobs' commands are written for it. On Windows, Git for Windows brings it |

No Orca? The same Superintendent [runs without it](https://toppingout.dev/superintendent/without-orca.html).

## For every check

The full method uses three more. When one is missing the setup says so loudly, and goes on.

| Tool | What it does here | Without it |
|---|---|---|
| **Greptile** on your repository | Reviews every pull request, in up to three rounds | It asks you why, and writes that down. Then that review is left out, and every pull request says so |
| **Pi** | Runs the plan check's extra readers. It's also the usual program for a builder | No extra readers. Claude Code or Antigravity's `agy` can build instead |
| **An OpenRouter key** | Pays for those readers, and for the [councils](https://toppingout.dev/skills/agent-council.html) | Your plans are read by Codex, and by Gemini if you have it |

## When you want it

| Tool | What it's for |
|---|---|
| **Antigravity's** `agy`, signed in | Gemini reads your plans too, on your own plan. And the bot can be [switched to it](https://toppingout.dev/superintendent/switch-program.html) |
| **A small Linux server** | Work goes on while your computer sleeps: [On a server](https://toppingout.dev/guides/on-a-server.html) |
| **A Daytona account** | A slow Python test suite on many machines at once: [Rented test machines](https://toppingout.dev/guides/rented-test-machines.html) |

## What it costs

Topping Out is free and open source. It has no account and no server of its own, so what you pay for is the agents.

| What works | Who bills it |
|---|---|
| The Superintendent, and a builder on Claude | your Claude plan |
| The inspection by another company, and its reading of the plans | your ChatGPT plan |
| A builder on any other model | that model's plan or bill, on top of the limit you set |
| Greptile | Greptile |
| Readers on OpenRouter, a test with a paid key | extra, and only up to the limit in the plan you said go to |
| Rented test machines | Daytona, on top of the limit. Your yes to that add-on covers them |

When it asks what it may spend, "nothing extra" is a good answer. It then works with what you already pay for: your plans, and the builder you picked. Any other call that costs money stops and asks you.

With a limit above zero it may also clear the way when work is stuck: top up a key it already uses, or raise your GitHub Actions budget, by the smallest step that helps. That counts toward the limit. It never touches a card, a plan or a subscription.

A plan that is used up is a pause: the work waits for the reset. It never moves to a paid model by itself.

## Where it runs

| System | How far it's been tried |
|---|---|
| **Windows 11** | Built and used here every day |
| **Linux** | Jobs and night shifts have run on an Ubuntu 24.04 server. For the bot, only its tests have run |
| **macOS** | Its tests run there. No real job is on record yet |

Nothing in the method needs Windows. When something breaks on another system it's most likely a path or a shell difference, and your agent can fix that in place.
