<p align="center">
  <img src="docs/assets/brand/topping-out-icon-512.png" alt="Topping Out logo: a steel beam with a flag on top" width="120">
</p>

<h1 align="center">Topping Out</h1>

<p align="center">
  Stop babysitting agents.<br>
  Get the proof.
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-blue.svg" alt="Licence: MIT"></a>
  <a href="https://github.com/kaithoughtarchitect/toppingout/actions/workflows/ci.yml"><img src="https://github.com/kaithoughtarchitect/toppingout/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://toppingout.dev"><img src="https://img.shields.io/badge/docs-toppingout.dev-blue.svg" alt="Docs: toppingout.dev"></a>
</p>

**Say what your software should do, read the plan, type `go`, and come back to merged pull requests, each with its proof. Topping Out is a spec-driven software factory for Claude Code, Codex and Antigravity.**

You talk to one bot, the Superintendent, in [Orca](https://orca.dev), a desktop app for running coding agents. It makes a board, the list of jobs that gets you there, and runs them one after the other. Each job has a **master builder**, one strong model that plans and builds, or a planner/executor split: a **foreman** plans and checks, and a fast or cheap **builder** writes the code. It asks you when something is yours to decide. And its rule is that nothing is merged before a model from another company has inspected it.

**[Run your first board](#your-first-board)** · [Learn it in eight lessons](https://toppingout.dev/learn/drift.html) · [Read the docs](https://toppingout.dev)

<picture>
  <source media="(max-width: 600px)" srcset="assets/readme/superintendent-phone.webp">
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/superintendent-dark.webp">
  <img alt="The Superintendent: one bot, one goal, a whole board. 1, you start it: say what you want done, such as take the bookshop to launch; it shows you the plan, and you type go. 2, it runs the board by itself, job after job: jobs 01 to 03 are merged, 04 is running now, 05 asks you, 06 is next. 3, you finish it: answer when it asks, and at the end go through the whole goal on the real product" src="assets/readme/superintendent-light.webp">
</picture>

## What it is

An open-source method and a set of skills that you put in your project. One coding agent does well on one task. Over many tasks and many weeks it forgets, drifts and marks its own homework. So the work is split up, as on a building site:

| Who | What they do |
|---|---|
| <img src="assets/readme/hat-you.svg" width="34" align="absmiddle" alt=""> **You** | Say what the product must do, and make the calls that are yours |
| <img src="assets/readme/hat-superintendent.svg" width="34" align="absmiddle" alt=""> **Superintendent** | Runs a whole board and talks to you. It's the foreman when a builder writes the code |
| <img src="assets/readme/hat-master.svg" width="34" align="absmiddle" alt=""> **Master&nbsp;builder** | One strong model that plans a job and builds it |
| <img src="assets/readme/hat-foreman.svg" width="34" align="absmiddle" alt=""> **Foreman** | Plans a job, writes exact work orders, checks every step. Doesn't write the code |
| <img src="assets/readme/hat-builder.svg" width="34" align="absmiddle" alt=""> **Builder** | Writes the code, test first, on a fast or cheap model or any other you pick |
| <img src="assets/readme/hat-inspectors.svg" width="34" align="absmiddle" alt=""> **Inspectors** | Up to nine lens agents, then another company's model. They find, never fix |

**It fits** work that takes several jobs, toward a goal you can measure. For a small fix, just ask your agent. And it's no guarantee: reviewers catch many mistakes, never all of them.

## Two ways to staff a job

| | Master builder | Foreman and builder |
|---|---|---|
| **Use it when** | you want your strong model to build too. A frontier model can plan and build a job of any difficulty | you want a very fast model, or a cheaper one, to write the code |
| **Why** | no work orders between the plan and the code | exact orders, and a check after every step, keep the builder from drifting |
| **The model** | one strong model for both, in Claude Code, Codex or Antigravity | a strong foreman, and any model as the builder |

Whoever builds never inspects. Either way, another company's model reads the plan before any code, and inspects the result before the merge. A small job can skip the lens agents, if you agree.

The Superintendent suggests a way for each job. Without your answer, it directs a builder. When you pick a master builder, it opens that session itself, checks the result, merges it and closes the session: you paste nothing. If you ask, it builds a small repair itself. [Both crews, seat by seat](https://toppingout.dev/learn/crew.html#who-does-what-in-full)

## What a finished job looks like

One merged pull request, and one record of what was asked, built, tested and found. This is a real one. Its extra paid calls cost at most $1.34, on top of the usual plans and tools.

<picture>
  <source media="(max-width: 600px)" srcset="assets/readme/receipt-phone.webp">
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/receipt-dark.webp">
  <img alt="Inspection certificate for one real job, run on its own from ticket to merge: 5 plan-check findings from a rival model family, 4 applied before any code; 18 fixes from the lens inspectors, all accepted; 0 findings from the independent inspector; tests 831 to 848 passing with nothing newly red; 18 of 18 mutation probes caught; Greptile 5/5; acceptance ledger every row PASS; at most 1.34 USD of a 3 USD cap; merged tree equal to the reviewed tree" src="assets/readme/receipt-light.webp">
</picture>

<details>
<summary>The same job as text (the project's name and feature are left out)</summary>

```text
ticket      one feature, one branch, one PR
plan check  5 findings from a cross-family reader, 4 applied before building
build       work orders written by the foreman, built test-first by the builder you chose
inspect 1   lens inspection: 18 fixes found and accepted
inspect 2   independent review (another model family): no findings
review      Greptile 5/5
tests       831 -> 848 passing; no test red at head that was green at base
probes      18 of 18 mutation probes caught (each removes a guard; the tests must fail)
merge       merged tree identical to the reviewed tree
spend       at most 1.34 USD in paid calls, against a 3 USD cap
record      acceptance ledger, both inspections, base-vs-head runs, lessons saved as cards
```

</details>

## Your first board

You need Orca, your project on GitHub, and Claude Code, Codex and `gh`, signed in. Before you start, switch on Orca's command: search its settings for "Orca CLI". [The whole list, and what it costs](#what-you-need)

1. **Put it in your project.** Open your coding agent in your project's folder and paste this. It asks only what it can't find out, and never overwrites a file you have. Do the builder setup it names, then get every file it lists onto `main`.

   ```text
   Install Topping Out into this project: clone https://github.com/kaithoughtarchitect/toppingout
   into scratch/topping-out-package, then read its AGENTS.md and follow it.
   ```

2. **Make the bot in Orca.** Press **+** beside **Bots**, then **New bot**. Name it `Superintendent`, pick a strong Claude model and this computer, and leave the text box empty. [You can try it on a throwaway project first](https://toppingout.dev/start/first-board.html#try-it-on-a-throwaway-project-first).

3. **Give it its timer and its guard,** before any work. Run this in a new terminal, in your project's folder. Do what it still lists, and check the bot's **Permissions** in Orca: Full access.

   ```sh
   node scratch/topping-out-package/addons/superintendent-bot/setup/setup.mjs install --records . --apply
   ```

4. **Say what you want done,** in the chat that has opened. What you type there goes into your repository, so keep passwords and private matters out. It makes the board with you, then shows you the charter.

   > **You:** Take the bookshop to launch. A customer can find a book, pay for it and get a refund.
   >
   > **Superintendent:** *(the charter: the goal, who builds, the money, who merges)* Say "go" to start.
   >
   > **You:** go

   A plain `yes` or `ok` to that starts it too. To stop it, press Stop in its chat.

[Every step, with pictures](https://toppingout.dev/start/first-board.html)

> [!CAUTION]
> The bot works with full access while nobody is there, and merges by itself once every check has passed, unless you keep the merges for yourself. Its guard is a guard rail, not a sandbox.
>
> It's new: on 1 January 2027 it finished its first real board, on Windows 11 and on Claude, with eight jobs merged. The owner's own try of the result was still to come. Typing `go` has been tried on throwaway projects only, making a board out of a wish only outside Orca, and a master builder's job twice. [What you agree to](https://toppingout.dev/start/first-board.html#what-you-agree-to)

## What you need

| To start | What it does here |
|---|---|
| [Orca](https://orca.dev) 1.4.326 or later, its `orca` command switched on | The bot lives in it. [It also runs without](https://toppingout.dev/superintendent/without-orca.html) |
| [Claude Code](https://claude.com/product/claude-code), signed in | Runs the Superintendent. It can build, too |
| [Codex](https://openai.com/codex/), signed in | Another company's eyes: by rule, no job that Claude runs is merged before Codex has inspected it |
| A repository on GitHub, and [`gh`](https://cli.github.com) signed in | Work reaches `main` only through a pull request |
| Git, Node 18+, Python 3.9+ (as `python`), Bash | The installer, the checks and the board. On Windows, Git brings Bash |

| For the full set of checks | Without it |
|---|---|
| [Greptile](https://www.greptile.com), an AI reviewer for pull requests | On a board it asks you whether to leave that review out. Every pull request then says so |
| [Pi](https://pi.dev) and an [OpenRouter](https://openrouter.ai) key | Your plans have fewer readers, and a builder runs in Claude Code or Antigravity |
| [Antigravity](https://antigravity.google)'s `agy`, signed in | No Gemini reader on your own plan, and the bot can't switch to Gemini |

**What it costs:** Topping Out is free, and works on your own Claude and ChatGPT plans. You set one limit for extra paid calls and one for rehearsals. Both can be zero. Greptile, rented test machines and a builder you pay by use bill you themselves. [Every tool, and who bills it](https://toppingout.dev/start/what-you-need.html)

**Where it runs:** on real projects since September 2026, on Windows 11. Jobs and night shifts have run on an Ubuntu 24.04 server too. The bot on Linux, and everything on macOS, has only passed its tests.

## How a job goes up

Each floor stops something that goes wrong without it.

<picture>
  <source media="(max-width: 600px)" srcset="assets/readme/floors-phone.webp">
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/floors-dark.webp">
  <img alt="One job, floor by floor: how a standard job goes up, and what each floor stops. Ground, start the shift: the notes are checked against the code; it stops starting from yesterday's picture of the project. 1, plan the job: another company's model reads the plan before any code; it stops the builder from guessing what you meant. 2, build: the test first, then the code; it stops a test written after the code, to fit the code. 3, inspect: fresh agents, then a model from another company; it stops the mistake that looks right to whoever made it. 4, open the pull request: every requirement with its evidence; it stops it should work. 5, review the pull request: Greptile, and your project's own checks on a clean machine; it stops it works on my computer. 6, merge: only when every required check is green; it stops something landing that nobody looked at. Top, close: the record filed and the lessons written down; it stops the end of a job from being skipped" src="assets/readme/floors-light.webp">
</picture>

- 📋 **The proof.** Every requirement gets a row with its evidence, in the acceptance ledger. The tests run before and after, and guards are taken out on purpose, to see that a test notices.
- 🎭 **The rehearsal.** Reviews check the code against the plan. A rehearsal tries the product the way a user will, before the merge. In our pilot project a feature passed every review, then failed when the owner tried it. Built again with rehearsals, it passed two clean runs in a row on blind exams.
- 🧠 **The memory.** The board, each job's record and the Logbook, a card for each lesson learned, are files in your repository. The Superintendent keeps one chat for a whole board. Everyone else starts each job fresh, from these files, so the hundredth job knows what the first one learned.

<details>
<summary>The four rehearsal levels: every job picks one</summary>

The question that decides: **if this went live and failed, would we only find out by using it?**

| Level | Pick it when |
|---|---|
| **0 · normal checks** | No: a test proves the whole requirement. It costs nothing extra, but it needs a reason |
| **1 · focused blind exam** | Plausible wording could hide a wrong reading, source or action |
| **2 · multi-turn rehearsal** | Approval, time, identity, interruption or other systems change what is allowed |
| **3 · design experiment** | The architecture is still being chosen |

For levels 1 to 3 your project builds its own exam: Topping Out brings the method and the forms. It has been used on four rehearsals, and how much it helps hasn't been measured. [REHEARSAL.md](REHEARSAL.md)

</details>

**The eight lessons:** [Why agents drift](https://toppingout.dev/learn/drift.html) · [The crew](https://toppingout.dev/learn/crew.html) · [From goal to board](https://toppingout.dev/learn/goal-to-board.html) · [One job, start to end](https://toppingout.dev/learn/one-job.html) · [Checks and proof](https://toppingout.dev/learn/proof.html) · [Rehearsal](https://toppingout.dev/learn/rehearsal.html) · [The commission](https://toppingout.dev/learn/commission.html) · [What it remembers](https://toppingout.dev/learn/memory.html)

## The Superintendent

It goes on by itself, job after job, each through the whole method: planned, built, checked by another company's model and merged with its proof. A timer wakes it when it has stopped with work left, and a guard refuses a merge, push or release your `go` doesn't cover. At the end you go through the whole goal on the real product, and it tells you what it would do next. Until then, `foreman/projects/<name>/board.html` [says where it stands](https://toppingout.dev/superintendent/while-it-runs.html#the-board-page). This is the top of one, from a made-up bookshop:

<picture>
  <source media="(max-width: 600px)" srcset="assets/readme/board-phone.webp">
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/board-dark.webp">
  <img alt="The top of a board page, from a made-up bookshop: it is waiting for your answer, 5 of 11 jobs are done, the goal in one sentence, four goals with their state (at target, held for you, not started, stalled) and how much of each budget is used" src="assets/readme/board-light.webp">
</picture>

| 🛑 It asks you about | ⛔ It never |
|---|---|
| a product decision | puts anything live, or touches real customer data |
| a security finding | spends past a limit you set |
| the money, at half of a limit and each quarter after | changes the goal or the limits you said `go` to |
| the goal, when several jobs haven't moved it | removes or joins jobs |
| the board, when it has grown by several jobs | tops out the board: that's yours |
| anything it would leave for later | force-pushes |

It asks in its chat, and later under **Needs you** in Orca. When your Claude plan is used up it waits, or you [switch the same chat to Gemini or, with more limits, to GPT](https://toppingout.dev/superintendent/switch-program.html). And when that long chat is squeezed into a summary, hooks put your words, your project's rules and the next step back in front of it.

**When the goal is reached and you have gone through it yourself,** type `top it out`. A building tops out on the day its last beam goes on. You get a record of what was built and what's left, and three to five ideas for the next goal. When one is due, it offers an audit of the whole codebase too. You pick, and a new board starts.

[While it runs](https://toppingout.dev/superintendent/while-it-runs.html) · [When it needs you](https://toppingout.dev/superintendent/when-it-needs-you.html) · [Problems](https://toppingout.dev/superintendent/problems.html)

## Four ways to run it

- 🦺 **The Superintendent:** a whole board, toward one goal. You say what you want done, then `go`. [Without the bot, or without Orca](https://toppingout.dev/superintendent/without-orca.html), make a board, type `/f-commission <the goal>` and paste the line it prints
- 👤 **[One job by hand](https://toppingout.dev/guides/one-job-by-hand.html):** your word at every gate: `go`, `open the PR`, `merge`
- 🤖 **[One job alone](https://toppingout.dev/guides/one-job-by-hand.html#let-one-job-run-alone):** `/goal autonomous run: <the job's opener file>, until done or stopped`, and you come back to a merged pull request
- 🌙 **[A night shift](https://toppingout.dev/guides/night-shift.html):** a few jobs while you sleep, each in a fresh session: `/goal night shift: jobs 11, 12, 13, until done or stopped`

Whatever runs without you needs Orca, and a computer that stays awake.

**You can add:**

- [A server](https://toppingout.dev/guides/on-a-server.html), so jobs and night shifts run while your computer sleeps
- [Rented test machines](https://toppingout.dev/guides/rented-test-machines.html) (Burst) for a slow pytest suite: on one job, 9 min 23 s became 1 min 33 s, with the same failing tests
- [Gaffer](addons/gaffer/README.md), a voice agent for your boards and live sessions
- [A reference for your agents](addons/deep-agents/README.md), when your product is built on LangChain, LangGraph or Deep Agents

## The seven site rules

1. One ticket, one job, one branch, one pull request.
2. Whoever builds never inspects their own work. And a foreman writes no product code, except a fix you ask it for.
3. Everything goes through files. An order that only stands in a chat is no order.
4. Look at the disk first. Then read the report.
5. A claim without evidence counts as not done.
6. Merges and pushes wait for a word you typed, or for a `go` or `/goal` that covers them. Messages to people, and a migration on a real database, need a yes of their own.
7. No agent marks its own homework.

## What software enforces, and what is only instructed

🔒 **Held by a script:** with the bot, a guard refuses a merge, push or common release command your `go` doesn't cover, a merge while one of the job's reviews is missing, and the next job while the last one isn't closed. And when the agent runs its checks, no build job closes before its merge is on `main`, and after a close nothing new starts until its last steps are done.

📋 **Only instructed:** the evidence for every requirement, staying within your money limits and, without the bot, waiting for your word.

<details>
<summary>Each promise, and what isn't prevented</summary>

| Promise | Enforced today by | What is not prevented |
|---|---|---|
| Gated acts (push, merge, messages) wait for your word | **instruction** (`RULES.md`), plus your coding tool's own permission prompts. Without the optional bot, no hook blocks a gated act | an agent with push rights and pre-allowed commands can push; without the bot nothing in the package blocks it technically. `SETUP.md` §5 suggests a hook for migrations only, and `SETUP.md` §7 asks you to pre-allow `git push`, `gh pr create` and `gh pr merge` for an autonomous run |
| A voice message never stands in for your word | **a script in the voice add-on, plus instruction:** Topping Out Gaffer refuses to send a message that is only a gated act ("merge", "push", "open the PR", "greploop") and marks every message it sends `[voice]` (`addons/gaffer/brain.ts`); `RULES.md` says a `[voice]` message is never the owner's word | the refusal covers only a message that is the gated act alone; any other `[voice]` message reaches the session, where only the instruction stops it |
| What merged is what was reviewed | **a check the foreman runs:** the merged commit's tree must equal the reviewed and tested tree (`METHOD.md` §10 step 3), and `skills/f-signoff/endgame.mjs verify-merge` refuses a close whose merge isn't on the main branch | with one lane the tree comparison is not scripted (in lane mode `snippets/land_tested.sh` refuses to push a merge whose product files differ from the tested ones, and its `verify` checks the landed merge), and `verify-merge` checks only that the merge commit is on main (and runs because `/f-signoff` calls it); an edit after the final re-run invalidates the acceptance and is caught only if the foreman re-runs, as the rules require |
| Nothing new starts until a closed job's end game is done | **a script the skills run:** `endgame.mjs` keeps a lock file (one per lane with two lanes); the planning skills and work order 1 run its `check` and stop while it exists | an agent that skips the `check` call isn't stopped |
| The review is independent | **a script, when used:** `scripts/cross-review-dispatch.mjs` seats the reviewer on another vendor's CLI, in a separate process, from a brief (`/pack-review`) | the foreman (or the master builder) writes the brief, so it chooses what the reviewer is pointed at and told (the reviewer can also read the checkout, read-only); seats exist only for Claude, codex and Gemini hosts; this is separation, not adversarial isolation |
| The whole ask is done | **instruction plus a record:** the acceptance ledger lists every requirement and check with its evidence, and `/f-signoff` refuses unless every requirement and verification point is PASS. A page check or an exam the project has no tool for may stand as owed. A change to the ask is recorded in the owner's own words (`METHOD.md` §2) | the ledger is written and checked by agents; a wrong PASS is caught only by the reviews or by you |
| Under a commission, your `go` for a whole board, each order to the builder follows a fresh read of the job record and the charter | **a hook** in Claude Code, Codex or agy (`skills/f-commission/hooks/`), installed with the charter; the audit at each job close counts any send it didn't check | a hook that crashed, timed out or was never trusted lets the send through (the audit reports it); a read proves the text entered the session, not that it was weighed |
| With the optional bot, no push, merge or release goes out that the grant doesn't cover, no merge before the job's reviews are done, and no next job before the last one is closed | **a hook, when used:** the bot's guard (`addons/superintendent-bot/engine/guard.mjs`) compares each one with the grant, the charter, the repository and what still waits for the owner. For a merge it also reads the job's papers: the plan check, gate 2, both inspections, the acceptance ledger and Greptile. It holds the pushes and the merge of the next job while the last one is merged and not signed off, or its end game is open. It refuses the rest | it sees that a review's paper says `pass` for this code, not whether the review was any good. A step you agreed to leave out isn't asked for. For a merge you kept for yourself, it sees that you have answered, not what you said. A merge inside a script file isn't seen, and the release and deploy commands are a list of the common ones |
| The builder's model and tool stay out of the records | **a script the foreman runs:** `skills/f-signoff/names-check.mjs` checks every staged record at the records push and exits non-zero on a hit | it runs only when the foreman calls it at the records push; it checks only the names in your names file, and skips allowed contexts and rendered board pages |

</details>

## Look it up

[Rules](https://toppingout.dev/reference/rules.html) · [Skills and agents](https://toppingout.dev/reference/skills-and-agents.html) · [Files it writes](https://toppingout.dev/reference/files.html) · [Glossary](https://toppingout.dev/reference/glossary.html) · [Questions](https://toppingout.dev/start/questions.html) · [llms.txt](https://toppingout.dev/llms.txt), for an AI tool

[METHOD.md](METHOD.md), the whole method as the agents read it, with its flow on one page · [RULES.md](RULES.md), what needs your word · [SETUP.md](SETUP.md), installing by hand, and every folder explained

**When two files disagree:** the owner's own words → `RULES.md` → `METHOD.md` → [`OVERRIDES.md`](OVERRIDES.md) → `SETUP.md` → the playbooks ([Superintendent](Superintendent-Playbook.md), [foreman](Foreman-Playbook.md), [builder](Builder-Playbook.md)) → [`templates/`](templates) → the bundled [`skills/`](skills) and [`agents/`](agents).

## Updating

Between two jobs, or once a board has topped out, type **`/f-setup`** in a normal session in your project, not in the bot's chat. It fetches the newest Topping Out, shows [what's new](CHANGELOG.md), and on your yes updates your project and [your bot](https://toppingout.dev/superintendent/set-up-the-bot.html#update-it). Every file you've adapted is kept, and the bot keeps its chat and its work.

---

[Issues and pull requests are welcome](CONTRIBUTING.md). If this saves you a babysitting session, a star helps others find it. Built by [Kai Thought Architect](https://toppingout.dev/about.html). [MIT licence](LICENSE).
