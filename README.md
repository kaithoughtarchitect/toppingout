<p align="center">
  <img src="docs/assets/brand/topping-out-icon-512.png" alt="Topping Out logo: a steel beam with a flag on top" width="160">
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

**Give it a goal for a whole board, and come back to merged PRs, each with its proof. Topping Out is a spec-driven software factory for Claude Code, codex and agy: it builds your product job by job, floor by floor, and nothing merges without evidence.**

Each job runs as one master builder (a strong model that plans and builds) or as a planner/executor split (a foreman plans, a fast or cheap builder codes), in a fresh session that starts from files, so the hundredth job knows what the first one learned. In Orca, it runs while you sleep. Or give the Superintendent one goal for a whole board: one session runs every job toward it, from the same files, and stops only for the calls that are yours.

New here? Read [what it is](https://toppingout.dev/start/what-it-is.html) in plain words, then run [your first board](https://toppingout.dev/start/first-board.html).

| | |
|---|---|
| 🧱 **The problem** | One agent plans, builds and marks its own homework. On a long job it drifts, every new session starts from nothing, and your best model spends your usage on typing. |
| 🏗️ **The fix** | Run it like a building site. A master builder (or a foreman with a builder) builds, rival model families inspect, and you give the word. Every job's context lives in files, not in a chat. |
| 🧠 **The memory** | Nothing lives in a chat. The board, the handover, each day's work-session folder and the Logbook carry every job's context, so each fresh session starts knowing it all. You manage none of it. |
| 📋 **The proof** | Every claim needs a command, a commit or a test behind it. Every job ends with a record you can check. |
| 🎭 **The rehearsal** | Reviews check the code against the plan; a rehearsal checks what the product does in the situations a user will meet, before the merge. Every job picks a level, 0 to 3, and level 0 costs nothing extra. [Proof that matches the risk](#rehearsal-proof-that-matches-the-risk). |
| 🦺 **The Superintendent** | Give it a goal, and it runs your whole board toward it. It merges each job itself, and stops only for the calls that are yours. [A whole board, one goal](#the-superintendent-a-whole-board-toward-one-goal). |
| ⚡ **The speed** | Optional: [Burst](#fast-tests-burst) runs a slow pytest suite on many rented machines at once. On one job, 9 min 23 s became 1 min 33 s, with the same failing tests. |

## What a finished job looks like

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/receipt-dark.webp">
  <img alt="Inspection certificate for one real job, run on its own from ticket to merge: 5 plan-check findings from a rival model family, 4 applied before any code; 18 fixes from the lens inspectors, all accepted; 0 findings from the independent inspector; tests 831 to 848 passing with nothing newly red; 18 of 18 mutation probes caught; Greptile 5/5; acceptance ledger every row PASS; 1.34 USD of a 3 USD cap; merged tree equal to the reviewed tree" src="assets/readme/receipt-light.webp">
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

Every PR is titled `J<N> · board <id>: <what it delivers>` (`METHOD.md` §10).

</details>

## Zero context to manage

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/memory-dark.webp">
  <img alt="Zero context to manage: every job starts a fresh session that first reads four things on disk: the board (every job toward the head), the handover (where the last job stopped and the next job's opener), the work-session folder (each day's plans, work orders, reports, reviews and ledgers) and the Logbook (INSIGHT, METHOD and BUILD cards, searched at every job start). You manage none of it" src="assets/readme/memory-light.webp">
</picture>

**The Logbook** is the site's memory. Every job ends by writing what it learned as cards: **INSIGHT** (a gotcha, and why), **METHOD** (a way of doing something that worked) and **BUILD** (what the job built). Every job starts by searching them for its area, so the same mistake doesn't happen twice. Every tenth job it tidies itself, and the best cards are offered to you as rules, or as checks a script can enforce (`METHOD.md` §14).

## Try it

**How to start:**

1. `git clone https://github.com/kaithoughtarchitect/toppingout`
2. In Claude Code, in your project, say: `Read <path to toppingout>/skills/f-setup/SKILL.md and follow it`. It checks your tools, installs the skills and asks only what it can't find out.
3. Start your first job the way `/f-setup` suggests. It asks how you want to staff your jobs.
4. **Keep it current:** between jobs, type `/f-setup` again.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/update-dark.webp">
  <img alt="Keep it current: Topping Out improves almost daily. The end of every job tells you when there's an update, then between jobs you type /f-setup: it shows what's new, applies it on your yes, and keeps every file you've adapted" src="assets/readme/update-light.webp">
</picture>

## What you need

**The core kit**

| Tool | Its job on the site |
|---|---|
| Claude Code (your Claude subscription) | the foreman, and a plan-check seat (Opus) when another family wrote the plan |
| Orca | the site itself: foreman and builder side by side (the pane link, no pasting), autonomous runs and night shifts |
| `git`, Node 18+, Python 3.9+, Bash | the installer and the checks (`/f-setup` checks each) |
| A builder: Pi, Claude Code or agy | the coding, on any model (a master builder can also be codex) |
| Codex CLI (your ChatGPT subscription) | the rival model family: the independent inspection and a plan-check seat |
| Pi and an OpenRouter key | the plan check's OpenRouter reader and the councils (needed with a master builder too); paid calls only within your cap |
| The Greptile app on your repo | up to three review rounds on every PR |

**Extras**

| Tool | Adds |
|---|---|
| Antigravity's agy CLI | a builder option, a free Gemini plan-check seat, and the foreman or master builder on a Gemini model |
| A Linux server and Tailscale | jobs that run while your computer sleeps (`SETUP.md` §8b) |
| A Daytona account (the Burst add-on) | a slow pytest suite on many rented machines at once, only on your yes ([Fast tests: Burst](#fast-tests-burst)) |
| A bot in Orca (the Superintendent bot add-on) | a commission you start by typing `go`, in a chat that goes on by itself when it stops ([set it up](addons/superintendent-bot/README.md)) |

Runs on Windows 11 and on Linux (an Ubuntu 24.04 server through Orca); nothing in the core method needs Windows (`SETUP.md` §9).

## The crew

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/crew-dark.webp">
  <img alt="The crew: the owner (you) says go and merge, or hands over a whole night; the master builder, one strong model, plans and builds with every check left to someone else; or split it: the foreman plans, writes work orders and checks every step, and the builder builds each work order test-first on a fast or cheap model; the inspectors, nine lens inspectors then a rival model family, find and never fix; and under a commission, the Superintendent, one session that is the foreman of every job on a board" src="assets/readme/crew-light.webp">
</picture>

<details>
<summary>Site words</summary>

| Word | On this site |
|---|---|
| Work order | a file of exact tasks, each with its tests and its own commit; the builder gets a one-line pointer to it |
| Site walk | the foreman's check that the handover still matches the repo and the live ticket |
| Plan check | a cold read of the plan by 1 to 5 readers from model families other than its author's, before any code (`/f-plancheck`) |
| Lens inspection | nine review agents, one per angle: tests, errors, types, code, comments, simplify, loose ends, migrations, instructions (`agents/lens-*.md`) |
| Independent inspection | a fresh session from another model family |
| Acceptance ledger | every requirement with its evidence, each PASS before the merge |
| Board and head | the project's jobs drawn as a fishbone; the head is what the product must do |
| Topping out | when a building's last beam goes on; here, when a board reaches its head |
| Pane link | Orca running the foreman and the builder side by side (`skills/orca-pi-connect`) |

</details>

## One job, from your side

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/floors-dark.webp">
  <img alt="One job, floor by floor: G, the site walk, then your go; 1, the plan, read cold by rival model families; 2, the frame, built test-first and checked on disk after each step; 3, inspection by nine lens inspectors and an independent inspector from another family; 4, proof, with tests before and after, mutation probes, the rehearsal the plan picked and the acceptance ledger; 5, the pull request with CI and up to three Greptile rounds, then your merge; top, topped out, lessons saved and the next job proposed" src="assets/readme/floors-light.webp">
</picture>

1. Give the foreman a ticket: a tracker link, or a short `TICKET-<nn>-<slug>.md` (`/f-survey` turns an idea into one).
2. It walks the site, then asks for your **"go"**.
3. It writes work orders and the pane link passes each pointer to the builder (or you paste it), until the build, the rehearsal the plan picked, the two inspections and the acceptance ledger are done. A master builder builds it itself.
4. On your word ("open the PR") it opens the PR and runs up to three Greptile review rounds on it. You say **"merge"** when the evidence satisfies you.
5. It closes the job, saves the lessons, and proposes the next ticket for you to confirm.

<details>
<summary>Every step, as the foreman runs it</summary>

**Before any job**, a big plan is cut into tickets: `/f-survey` → `/f-blueprint` → **`/f-plancheck`** → **`/f-schedule`** (`METHOD.md` §13).

```
 SHIFT HANDOVER + OPENER ──> SITE WALK ──> [owner: "go"]
                                          │
          BUILDER PRE-FLIGHT (read-only env check) ── READY / BLOCKED
                                          │
 WORK ORDER 1  setup + baseline (worktree, job file, t0 captures) ── no code
                                          │
 GATE 1   /f-plancheck on the foreman's own plan (cold seats, other families; before work order 2)
                                          │
 WORK ORDER 2  "plan in force + T1" (the foreman wrote and validated the plan)
                                          │
 WORK ORDER 3..N  one or several decision-complete tasks per work order, test-first, one commit per task
      │  after EACH: disk check → work order review (re-probe, verify test-first, switch-rule line)
                                          │
 BASE-VS-HEAD  builder work order (the tests that use what changed); any red-at-head-only = STOP
 GATE 2   foreman reviews every commit + checks the builder's base-vs-head on disk
 LENS INSP.    /f-inspect: nine fresh lens agents ──> each finding checked ──> repair work orders (QUICK: skipped)
                                          │
 CROSS-MODEL   /pack-review ──> a fresh session of another family runs /xreview ──> /adjudicate ──> repairs
 FINAL RE-RUN  captures, probes, base-vs-head; the whole suite once, each red test labelled
 ACCEPTANCE LEDGER  every requirement row PASS (CI green at the final head) to merge
                                          │
 PR opened ──> /f-greploop: ≤3 Greptile rounds ──> [owner: "merge"]
                                          │
 /f-signoff (+ Logbook cards) ──> dev report ──> next ticket, you confirm ──> /f-board close ──> handover + opener
```

A master builder job runs the same checks in one session, without the work orders (`METHOD.md`, "MASTER BUILDER").

</details>

## Rehearsal: proof that matches the risk

**Reviews check the code against the plan. A rehearsal checks what the product does in the situations a user will meet, before the merge.** Every job picks a level in its plan, and level 0 costs nothing extra.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/rehearsal-dark.webp">
  <img alt="Rehearsal, proof that matches the risk. The deciding question: if this went live and failed, would we only find out by using it? No: level 0, normal checks, when a deterministic check proves the whole requirement. Yes: level 1, a focused blind exam, when plausible wording could hide a wrong reading, source or action; level 2, a multi-turn rehearsal, when approval, time, identity, interruption or other systems change what is allowed; level 3, a design experiment, when the architecture is still being chosen. In the pilot, the first build passed the plan check, the lens inspectors, the cross-family review and Greptile, then failed the owner's live walk; built by rehearsal, the same feature passed two clean runs in a row on blind exams" src="assets/readme/rehearsal-light.webp">
</picture>

**Why it is built in.** In the pilot the method comes from, a feature passed the plan check, the lens inspectors, the cross-family review and Greptile, and then failed the owner's live walk. Built by rehearsal, the same feature passed two clean runs in a row on blind exams. Reviews still earn their place: a rules read of rehearsal code found a privacy leak and slow text scans that sixteen exam runs never hit. That pilot is the evidence so far: four rehearsals, three in a separate harness and one on the real app. Running one on the real app with a foreman and builder, or under a Superintendent, is still proposed.

The deciding question: **if this went live and failed, would we only find out by using it?** No: level 0. Yes: the level whose question fits.

| Level | Pick it when | What runs |
|---|---|---|
| **0 · normal checks** | a deterministic check proves the whole requirement | the proof plan you already write, plus any required real-model, browser or cutover checks; it costs nothing extra, and it needs a reason |
| **1 · focused blind exam** | plausible wording could hide a wrong reading, source or action | a blind exam on the product path, with neighbouring cases that need different behaviour |
| **2 · multi-turn rehearsal** | approval, time, identity, interruption or other systems change what is allowed | multi-turn cases across the services, with recorded state changes, controlled failures and the required live checks |
| **3 · design experiment** | the architecture is still being chosen | a short, disposable experiment with a fixed starting point and scoring contract; the chosen design is then proved in the real app at level 1 or 2. Never release evidence |

- **The level is checked:** dropping below the plan's level is your word; the plan check and the lens inspection ask whether it should have been higher; `/f-signoff` refuses a close whose plan has the rehearsal section but no level.
- **Three verdicts, never averaged:** interaction, effect and experience. The right sentence with the wrong database change is a failure.
- **Blind exams:** fictional worlds with planted traps, written by another model family. The run sees only the public part, and the key stays sealed.
- **What it needs:** levels 1 to 3 run in an exam harness your project builds, usually as the first job of a commission; the package ships none. Until it exists, the ledger records the rehearsal as owed and lists it for you; that doesn't halt the job.
- **What it spends:** exams make paid model calls. With you there, on your word. In an autonomous run or a night shift, only if the goal names the spend; without it the job stops before the exams. Under a commission, from the charter's rehearsal budget.
- **Honest status:** choosing a level is adopted in Topping Out; its effect is not measured yet.

[Rehearsal in one lesson](https://toppingout.dev/learn/rehearsal.html) · [REHEARSAL.md](REHEARSAL.md)

## Two ways to staff a job: foreman and builder, or a master builder

| | Master builder | Foreman and builder |
|---|---|---|
| **Use it when** | you want your strong model to build too: a frontier model can plan and build a job of any difficulty itself | you want a very fast model, or a cheaper and less capable one, doing the coding |
| **Why** | no handoffs and no work orders; every check stays the same | a strong foreman plans, writes exact work orders and reviews every step, so the builder can't drift or make design calls |
| **The model** | one strong model doing both, in Claude Code, codex or agy | a strong foreman; the builder on anything |

Your first job asks which you want; it carries over until you change it ("go, master builder" / "go, foreman", or in a goal). Under a commission the Superintendent suggests one for each job and asks you.

**A master builder runs in Claude Code, codex or agy, each in its own Orca pane.** The shape is the same in all three; only the seats change, so no family checks its own work. Dotted arrows are repair loops: every accepted finding goes back, is fixed test-first and checked again.

**In Claude Code:**

```mermaid
flowchart LR
  P["Plan<br/>Claude"] --> C["Plan check<br/>codex · Gemini"] --> B["Build<br/>Claude"] --> L["Lens inspection<br/>9 inspectors"] --> I["Independent inspection<br/>codex"] --> G["Greptile, CI"] --> M["You merge<br/>(or your goal, unattended)"]
  C -. "findings: fix the plan" .-> P
  L -. "fixes" .-> B
  I -. "fixes" .-> B
  G -. "fixes, up to 3 rounds" .-> B
```

The plan-check seats are your standing choice minus the master builder's own family.

**In codex:**

```mermaid
flowchart LR
  P["Plan<br/>codex"] --> C["Plan check<br/>Claude · Gemini<br/>(no codex seat)"] --> B["Build<br/>codex"] --> L["Lens inspection<br/>9 inspectors<br/>on its own model"] --> I["Independent inspection<br/>Claude Code"] --> G["Greptile, CI"] --> M["You merge<br/>(or your goal, unattended)"]
  C -. "findings: fix the plan" .-> P
  L -. "fixes" .-> B
  I -. "fixes" .-> B
  G -. "fixes, up to 3 rounds" .-> B
```

**In agy, on a Gemini model** (agy on a Claude model reads like the Claude Code chart):

```mermaid
flowchart LR
  P["Plan<br/>Gemini"] --> C["Plan check<br/>codex · Claude<br/>(no Gemini seat)"] --> B["Build<br/>Gemini"] --> L["Lens inspection<br/>9 inspectors<br/>on its own model"] --> I["Independent inspection<br/>Claude Code<br/>(codex if Claude is unavailable)"] --> G["Greptile, CI"] --> M["You merge<br/>(or your goal, unattended)"]
  C -. "findings: fix the plan" .-> P
  L -. "fixes" .-> B
  I -. "fixes" .-> B
  G -. "fixes, up to 3 rounds" .-> B
```

## Heads, boards and topping out

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/cycle-dark.webp">
  <img alt="Heads, boards and topping out: 1, the head, one outcome you name; 2, the board, its jobs built floor by floor, one PR each; 3, topped out, the board frozen as the record with what was built, what's carried over and three to five candidate next heads; 4, you pick one whenever you're ready, never picked for you, and the cycle starts again on a new board" src="assets/readme/cycle-light.webp">
</picture>

![A made-up project board: the head on top, then what needs you (including what to set up before the next job runs), the job running now, a fishbone whose ribs are the jobs that feed the head with icons for what each needs to run, and the selected job's docket](assets/readme/board.webp)

Every project's jobs, drawn as a fishbone toward its head (`examples/example-board/board.html`). Solid is merged, yellow is in progress or next, dotted is blocked. The icons say what a job needs to run: 🌐 a browser, 👤 you, 🖥️ a screen, 🔑 a login (by name, never the password). "Needs you" lists what to set up before tonight's jobs.

**Topping out.** When a board reaches its head (every job merged or resolved), the end game freezes it as the project's record, writes what was built and what's carried over, and offers three to five candidate next heads. You pick one, whenever you're ready, and the cycle starts again on a new board (`METHOD.md` §11b). Once 100 jobs have merged since the last one, it also offers a whole-codebase audit as an extra head: say "next head: audit", and what you keep of its findings becomes its own board (`/f-audit`). It never runs by itself, and never in the middle of a board.

## Four ways to run the work

The commission is the main way; the other three are for a single job or a few.

| | It runs | How | You |
|---|---|---|---|
| 🦺 **Commission** | the rest of a board, toward one goal ([below](#the-superintendent-a-whole-board-toward-one-goal)) | `/f-commission <the goal>`, then paste the grant line it prints | answer its check-ins, and walk the result at the end |
| 👤 **With you** | one job, step by step | paste the job's opener into a fresh session | give each word yourself |
| 🤖 **Autonomous run** | one job, to the merge | `/goal autonomous run: <opener path>, until done or stopped` | come back to a merged PR |
| 🌙 **Night shift** | a list of jobs, each in a fresh session | `/goal night shift: jobs 13, 17, until done or stopped` | read the morning report |

- **What each grants is in `RULES.md`:** "An autonomous run" for a run or a night shift, "A commission" for a commission. Any other standing goal grants nothing.
- **Unattended, it repairs what goes red** and stops only on the conditions listed there. A night shift ends at any stop.
- **Running without you needs Orca:** its pane link carries each pointer to the builder (`SETUP.md` §4). With you, you can carry them by hand.
- **At the end of each job,** a **🚧 YOUR CALL** card offers the four ways for the next one, each line ready to paste (not after a topping out, and not under a commission, where the Superintendent picks the next job).

## The Superintendent: a whole board toward one goal

**Give it a goal, and it runs your whole board toward it, job by job, by the full method. It merges each job itself, and stops only for the calls that are yours.**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/superintendent-dark.webp">
  <img alt="The Superintendent, one goal for a whole board: 1, you start it, with /f-commission and the goal: at most four questions, then you review the charter it drafts and paste the one grant line it prints; 2, it runs the board, every job by the full method: site walk, plan, plan check, builder, both inspections and Greptile, with jobs 01 to 03 merged, 04 building, 05 waiting for you and 06 next, each merged by the Superintendent itself; 3, you finish it: answer each check-in, then walk the whole goal on the real product" src="assets/readme/superintendent-light.webp">
</picture>

- **Start:** `/f-commission <the goal>` asks at most four questions (the measure, the budgets and when to check in, who builds each job, what you keep for yourself, such as every merge). You review the charter it drafts, then paste the one grant line it prints.
- **Run:** every job by the full method: site walk, plan, plan check, builder, both inspections, Greptile. It merges each job itself, once all of them pass.
- **Finish:** answer each check-in (one card, with the evidence and a recommendation), then walk the whole goal on the real product.

| 🛑 It stops and asks you | ⛔ It never |
|---|---|
| a product decision, or a change to an accepted decision record | deploys to production, or touches a live customer account or real customer data |
| a security-class finding | spends past a budget, or raises one: a reached budget is a stop |
| half of either budget spent, then each further quarter | changes its charter: a change is yours, with a new grant line |
| no progress on a goal after the number of jobs the charter sets | removes jobs or combines two into one, or tops out the board |
| the board grown by more jobs than the charter allows | force-pushes, or runs a fourth Greptile round |
| a finding it would defer: that job's merge waits for your answer | |

It also stops for a redesign call, a rehearsal exception, and every stop an autonomous run has. The full list: `RULES.md`, "A commission".

- **One session, nothing to paste.** Hooks for Claude Code, Codex and agy keep your words and put the recovery back after each compaction. [What they proved, and what they didn't](skills/f-commission/hooks/README.md).
- **In use:** it is how boards are run now. [The Playbook](Superintendent-Playbook.md) says what it has run, and what isn't measured yet.
- **Or as an Orca bot (optional):** you type `go` to the plan it shows you instead of pasting a line. It goes on by itself when a turn ends with work left, a timer wakes it when it has stopped, a guard refuses any merge or push your grant doesn't cover, and you can switch the same chat to GPT or Gemini. [Set it up in three steps](addons/superintendent-bot/README.md).

[The commission in one lesson](https://toppingout.dev/learn/commission.html) · [Set up the bot](https://toppingout.dev/superintendent/set-up-the-bot.html) · [The Playbook](Superintendent-Playbook.md) · [The grant, act by act](RULES.md) · [The hooks, and what they proved](skills/f-commission/hooks/README.md) · [An example commission's board](examples/example-commission/)

## Site rules

1. One ticket, one job, one branch, one PR.
2. Whoever builds never inspects their own work; a foreman never writes product code.
3. Everything goes through files, never pasted text.
4. Disk before words: the foreman checks the commits before it reads the report.
5. A claim without evidence counts as not done.
6. Merges and pushes wait for your typed word, or a grant you typed. Messages always wait for your word; migrations, for your word or a standing grant you wrote (`RULES.md`).
7. No agent marks its own homework.

## Fast tests: Burst

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/burst-dark.webp">
  <img alt="Fast tests, Burst: one job's 9,672 tests took 9 min 23 s on one 4-core machine and 1 min 33 s on 25 rented machines at once, drawn to scale, with the same failing tests both ways, for about $0.16 of machine time. It stays off until you say yes twice" src="assets/readme/burst-light.webp">
</picture>

**Your slow pytest suite, on many rented machines at once, back as one answer.** Burst is an optional add-on. On one project's job, 9,672 tests went from 9 min 23 s on one machine to 1 min 33 s on 25 machines, about 6 times faster, with the same failing tests, for about $0.16 of machine time.

- **Off until you say yes twice:** once to install it, once to the upload after you've seen the file list. Your code goes to [Daytona](https://www.daytona.io), which rents the machines. Secrets and anything git ignores never do, and your job records stay too, unless a test names the file or a page in `docs/` links to it.
- **It proves itself first.** The whole suite runs once on your machine and twice in the cloud, and only the same failing tests, at least twice as fast, switch it on.
- **Some runs always stay on your machine:** a few test files, coverage, tests that need your database, and any run the cloud can't answer whole (the output's first line then says why).
- **`/f-setup` offers it only when it would help:** when the whole suite takes over 5 minutes, and after your own machine's workers, which are free.

[Burst, step by step](https://toppingout.dev/guides/rented-test-machines.html) · [What it sends, and its limits](addons/burst/README.md)

## What it is not

- **Not autonomous by default.** You give the word for every push, PR, review round and merge. Autonomy comes only from an explicit grant: an autonomous run or a night shift, for the jobs it names, or a commission, for the goal its charter sets (`RULES.md`, "An autonomous run" and "A commission").
- **Not a guarantee.** Independent reviewers reduce failure modes; they don't promise correct code.
- **Not tied to one builder.** Any agent that can read a file, run a shell and write a report can build (`Builder-Playbook.md`).

## What software enforces, and what is only instructed

🔒 **Locked by a script:** the end-game lock, the merge-on-main check, the reviewer seated on another vendor's CLI (when used), the names check on records, the voice add-on's refusal of a bare "merge", under a commission the order guard (a hook in Claude Code, Codex or agy, while its hooks run), and with the optional bot its guard on every push and merge.

📋 **Site rule (the agents follow it):** waiting for your word (plus your tool's own permission prompts), and the acceptance ledger's PASS rows.

<details>
<summary>Each promise, and what isn't prevented</summary>

| Promise | Enforced today by | What is not prevented |
|---|---|---|
| Gated acts (push, merge, messages) wait for your word | **instruction** (`RULES.md`), plus your coding tool's own permission prompts. Without the optional bot, no hook blocks a gated act | an agent with push rights and pre-allowed commands can push; without the bot nothing in the package blocks it technically. `SETUP.md` §5 suggests a hook for migrations only, and `SETUP.md` §7 asks you to pre-allow `git push`, `gh pr create` and `gh pr merge` for an autonomous run |
| A voice message never stands in for your word | **a script in the voice add-on, plus instruction:** Topping Out Gaffer refuses to send a message that is only a gated act ("merge", "push", "open the PR", "greploop") and marks every message it sends `[voice]` (`addons/gaffer/brain.ts`); `RULES.md` says a `[voice]` message is never the owner's word | the refusal covers only a message that is the gated act alone; any other `[voice]` message reaches the session, where only the instruction stops it |
| What merged is what was reviewed | **a check the foreman runs:** the merged commit's tree must equal the reviewed and tested tree (`METHOD.md` §10 step 3), and `skills/f-signoff/endgame.mjs verify-merge` refuses a close whose merge isn't on the main branch | with one lane the tree comparison is not scripted (in lane mode `snippets/land_tested.sh` refuses to push a merge whose tree differs from the proven head's, and its `verify` checks the landed merge), and `verify-merge` checks only that the merge commit is on main (and runs because `/f-signoff` calls it); an edit after the final re-run invalidates the acceptance and is caught only if the foreman re-runs, as the rules require |
| Nothing new starts until a closed job's end game is done | **a script the skills run:** `endgame.mjs` keeps a lock file (one per lane with two lanes); the planning skills and work order 1 run its `check` and stop while it exists | an agent that skips the `check` call isn't stopped |
| The review is independent | **a script, when used:** `scripts/cross-review-dispatch.mjs` seats the reviewer on another vendor's CLI, in a separate process, from a brief (`/pack-review`) | the foreman (or the master builder) writes the brief, so it chooses what the reviewer is pointed at and told (the reviewer can also read the checkout, read-only); seats exist only for Claude, codex and Gemini hosts; this is separation, not adversarial isolation |
| The whole ask is done | **instruction plus a record:** the acceptance ledger lists every requirement and check with its evidence, and `/f-signoff` refuses unless every requirement and verification point is PASS. A page check or an exam the project has no tool for may stand as owed. A change to the ask is recorded in the owner's own words (`METHOD.md` §2) | the ledger is written and checked by agents; a wrong PASS is caught only by the reviews or by you |
| Under a commission, each order to the builder follows a fresh read of the job record and the charter | **a hook** in Claude Code, Codex or agy (`skills/f-commission/hooks/`), installed with the charter; the audit at each job close counts any send it didn't check | a hook that crashed, timed out or was never trusted lets the send through (the audit reports it); a read proves the text entered the session, not that it was weighed |
| With the optional bot, no push, merge or release goes out that the grant doesn't cover | **a hook, when used:** the bot's guard (`addons/superintendent-bot/engine/guard.mjs`) compares each one with the grant, the charter, the repository and what still waits for the owner, and refuses the rest | it doesn't judge the acceptance ledger, the inspections or Greptile's score: the Superintendent checks those before it merges. A merge inside a script file isn't seen, and the release and deploy commands are a list of the common ones |
| Builder names stay out of the records | **a script the foreman runs:** `skills/f-signoff/names-check.mjs` checks every staged record at the records push and exits non-zero on a hit | it runs only when the foreman calls it at the records push; it checks only the names in your names file, and skips allowed contexts and rendered board pages |

</details>

## Updating

Between jobs, type **`/f-setup`** in your project. It takes the newest Topping Out from `main`, shows what's new (`CHANGELOG.md`), applies it on your yes and keeps every file you've adapted. Check without changing anything: `node <path to toppingout>/skills/f-setup/install.mjs --repo . --check`.

## Read next

| If you are... | Read |
|---|---|
| The owner | this README → `METHOD.md`, "The owner's loop" |
| Running a commission | `Superintendent-Playbook.md` → `RULES.md`, "A commission" → `REHEARSAL.md` |
| Choosing a job's rehearsal level | `REHEARSAL.md` → `templates/REHEARSAL-PLAN.md` |
| Setting it up | `SETUP.md` |
| A new foreman | `RULES.md` → `METHOD.md` → `OVERRIDES.md` → `Foreman-Playbook.md` |
| Running a builder | `Builder-Playbook.md` |
| An AI tool | [toppingout.dev/llms.txt](https://toppingout.dev/llms.txt) |

<details>
<summary>Folder map, and which file wins</summary>

| Path | What it is |
|---|---|
| `METHOD.md` | the full method, stage by stage, with the "why" behind each step |
| `RULES.md` | the non-negotiables, and the acts that need the owner's word |
| `OVERRIDES.md` | where the method beats the bundled skills and agents |
| `SETUP.md` | installing, requirements, the tested setup |
| `Foreman-Playbook.md`, `Builder-Playbook.md` | how to do the foreman's part well, and how to run any builder |
| `Superintendent-Playbook.md`, `REHEARSAL.md` | running a whole board under a commission; the rehearsal level every job picks |
| `CHANGELOG.md`, `ROADMAP.md`, `CONTRIBUTING.md` | what changed, what's next, how to help |
| `DESIGN.md` | the look every Topping Out page shares |
| `flow.html` | the whole flow as one picture: 46 steps in seven stages |
| `skills/`, `agents/` | the 32 skills and the review lenses and helpers they call |
| `templates/`, `snippets/` | fill-in-the-blanks for every document the method writes, and code to copy |
| `scripts/` | the review dispatcher, the voice scripts and the generators for the site, the wiki and these pictures |
| `skills-wiki/` | the map of every skill and agent |
| `examples/example-board/` | a made-up project board: open `board.html` |
| `examples/example-commission/` | the same made-up board under a commission, with its charter and record |
| `foreman/` | the Logbook, the blueprints index and the job templates |
| `addons/deep-agents/` | optional: for an agent built on LangChain, LangGraph or Deep Agents |
| `addons/burst/` | optional: a slow pytest suite on many rented machines, only on your yes |
| `addons/gaffer/` | optional, in this repo only: Topping Out Gaffer, a voice agent for your boards and live sessions (`SETUP.md` §8c) |
| `addons/superintendent-bot/` | optional, in this repo only: the Superintendent as an Orca bot (`SETUP.md` §8d) |
| `site/`, `docs/`, `assets/` | the texts of toppingout.dev, the site `scripts/build_docs.py` makes of them, and its images |

**When two sources disagree:** the owner's own words → `RULES.md` → `METHOD.md` → `OVERRIDES.md` → `SETUP.md` → the playbooks → `templates/` → the bundled `skills/` and `agents/`.

</details>

**Contributing:** issues and pull requests welcome (`CONTRIBUTING.md`). If this saves you a babysitting session, a star helps others find it.

## Licence

MIT. See `LICENSE`.
