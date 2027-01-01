# Setup

## 1 · Install the complete package into the repo that holds your records

**The way in is `/f-setup`.** Start a session in the repo that will hold your records and say `Read <path to the package>/skills/f-setup/SKILL.md and follow it`. It installs the package, writes the repo profile from what the repo actually has (asking you only what it can't find out), sets up the names files and the test adapter, runs the checks, and lists the files for your commit. The install copies `f-setup` too, so later runs (an upgrade, a re-check) are just `/f-setup`. The sections below say what it does, for reference and for a setup by hand.

This folder is the whole package: **32 skills** (Topping Out's own `f-*`, including `f-setup`, `f-sketch`, `f-comply`, `f-inspect`, `f-greploop`, `f-audit` and `f-commission`, plus the shared `pack-review`, `xreview`, `adjudicate`, `f-plancheck`, `model-council`, `agent-council`, `speak`, `converse`, `orca-pi-connect`), 16 agents (repo-agnostic), templates, snippets, scripts. **Install rule: copy only what's missing; never overwrite.** A skill, agent, template or Logbook the repo already has may carry that repo's adaptations (§1 "Adapt"), so an install never replaces it. Updating an existing file is an **upgrade** (below), done file by file with a diff. Topping Out's skills are all `f-*` or uniquely named, so they sit beside a repo's other skills without colliding.

The installer is one Node script, the same on Windows, macOS and Linux:

```bash
PKG="<path to the Topping Out package>"; REPO="<path to the records repo>"
node "$PKG/skills/f-setup/install.mjs" --repo "$REPO" --dry-run   # what it would copy, and what it keeps
node "$PKG/skills/f-setup/install.mjs" --repo "$REPO"             # copy what's missing, never overwrite
```

It copies skills to `.claude/skills/`, agents to `.claude/agents/`, the dispatcher and the voice trio to `scripts/`, the job templates to `foreman/templates/`, and the method (the top-level `.md` files, `templates/`, `snippets/`, `examples/`) to `foreman/method/`; the Logbook only where the repo has none (an existing one keeps its cards, index and links). It creates the `foreman/` folders, writes `foreman/INSTALL-RECEIPT.txt` (the package revision, the date, one `installed …` line per file) and adds `scratch/` to `.gitignore`. The site, the wiki and the page generators are not installed. A package that is a git checkout must have no uncommitted changes (only its committed files are copied, so the receipt's revision matches them).

**Names file after an upgrade:** the check matches each line as a literal whole word; `names-check.mjs` refuses (exit 2) a line with regex characters, so rewrite alternations and `?` as one plain name per line.

**Upgrade** (a newer package over an existing install; only with the records checkout on `<main>`, no job worktree open and no end game pending (in lane mode: no lane has a job in progress on the board, read through `snippets/board_pull.sh`, and `endgame.mjs check --all` is clear); if a sync lands mid-job anyway, the foreman re-reads the method files it changed, listed in the sync commit, before its next step): `node <package>/skills/f-setup/install.mjs --repo <repo> --upgrade` prints the plan from the receipt's revision and what's new from `CHANGELOG.md` (add `--pull` to fast-forward the package checkout first, `--apply` to write; `--apply` ends with every path to commit, new files included). `--check` alone says, read-only, whether the package's remote has anything an upgrade would install: a file unchanged here since the receipt is replaced, one adapted here is kept and listed, to merge by hand with a diff. It refuses while a job is open or an end game is owed. **Files the package added** are copied; **files it removed** are deleted when unadapted here, else listed. The Logbook's cards, index and links are never touched. With `--apply` it rewrites the receipt's revision line. Then update any repo-profile row naming a removed path. A project's Superintendent bot lives outside the repo: the plan and `--apply` give the command that updates it (§8d), and an upgrade is refused while that bot has a job open or is at work.

**An install from before 2026-11-11** has the older `/f-setup`, which doesn't pull. Update once by hand: `git pull` in your Topping Out folder, then `/f-setup`. From then on, `/f-setup` alone.

**Upgrade by hand** (a receipt without a git revision, a package without git, or an install from before receipts): for each file the package changed since the old revision, `diff` the repo's copy against the package's. Replace it where the repo's copy is unadapted; merge by hand where it carries adaptations. Copy the files the package added; delete the ones it removed once a diff shows no local adaptation. Never touch the Logbook's cards, index or links (its card templates, `README.md`, `ARCHIVE-SYSTEM.md` and scripts upgrade the same way). Then write the new revision into the receipt.

**The Deep Agents add-on** (only for a product that is an AI agent built on LangChain, LangGraph or Deep Agents): `/f-setup` asks, and on yes installs `/deep`, a reference checked against the real `deepagents` code, LangChain's docs server and, for a new project, a running agent skeleton (`--addon deep-agents [--starter]`). `/deep` becomes the framework check: each job runs it on its final diff, and the ground investigation at every end game that has a next job. It needs Python 3.11 or later. What it holds, and how its sources are fetched rather than shipped: `addons/deep-agents/README.md`.

**The Burst add-on** (only for a pytest suite that is still over 5 minutes with this machine's own workers on): runs the suite on many rented machines at once and gives back one answer. `/f-setup` offers it only when the measured time calls for it, and nothing is uploaded without the owner's yes to the file list: the code goes to Daytona, and it needs the owner's account and key (`--addon burst`, Python 3.10 or later). Each machine proves itself and switches itself on (the git-ignored `foreman/.burst`), and without that file every test runs here as before. Cost, account limits, what is uploaded and how to turn it off: `addons/burst/README.md`.

**The Superintendent bot** (only for commissions, and only with Orca): runs a commission as an Orca bot, from your Topping Out checkout. `/f-setup` never installs it into a project, and updates the one a project has: §8d.

**Optional add-ons, installed with the rest, working once set up:**
- **Voice** (`speak`, `converse`, `f-survey --voice`): `OPENROUTER_API_KEY` in the repo's `.env` (read by `scripts/bootstrap-env.ts`), Node with `npx tsx`, Windows audio playback. Check with `npx tsx scripts/speak.ts <a text file>`.
- **Councils.** `model-council`: an OpenRouter key. `agent-council`: **always** the pinned Pi CLI (the exact version in its `references/`) with an OpenRouter key, because its preflight and auditor run through Pi; qualified native subscription CLIs (claude, codex, grok) are optional extra transports. Its `self-test` is structural only: it doesn't prove seats are reachable. `f-survey` uses the councils to settle a fork only when the owner authorises it.
- **`f-comply`**: the `claude` CLI, authenticated. `node .claude/skills/f-comply/comply.test.mjs` checks the grader offline; `--run` spends subscription turns and is opt-in.
- **`f-audit`** (the whole-codebase audit, offered at a topping out): the plan check's seats, with at least one from a model family other than the foreman's, and the target repo's full git history (not a shallow clone). `node .claude/skills/f-audit/audit-due.mjs --self-test`, `audit-gate.mjs --self-test` and `audit-dispatch.test.mjs` check it offline and spend nothing.

**Then write the repo profile** (`templates/REPO-PROFILE.md` → `<records>/REPO-PROFILE-<product>.md`, i.e. `foreman/REPO-PROFILE-<product>.md` in single-repo mode), and the git-ignored names file it points to (default `scratch/names-kept-out.txt`: the builders' model, vendor and tool names, one per line; and `scratch/names-allowed.txt`: the contexts that contain one by design, such as the builder tool's own folder; `node <skills>/f-signoff/names-check.mjs --self-test` proves the checker on this machine): the method root, gates, shell, worktree tool, ticket mode (tracker or local), board publish mode (artifact or local), merge strategy, budgets, and the test adapter. Every opener names it.

**Then the test adapter** (`templates/TEST-ADAPTERS.md`): copy the block for the repo's test runner into `<records>/test-adapter.sh` (`foreman/test-adapter.sh` in single-repo mode), set its paid-key list from the profile, and prove it on the two-fixture check (the same test file in two folders, base and head failing different tests plus one shared failure; `comm -13` must print only the head-only one: `skills/f-setup/SKILL.md` Step 4). Record the proof in the profile. Every work order sources this file, so the first job can't start without it. Keep this method folder where the profile says: the openers and skills read its top-level files.

**Check the install:** `python .claude/skills/f-board/test_render_board.py` must pass.

For builders that read agent-neutral folders instead of `.claude/`, and for a foreman or master builder in agy, mirror the same skills into `.agents/skills/` (`/f-setup` does it, and refreshes the mirror on every upgrade).

**Adapt:** the skills and agents are repo-agnostic: they read the repo's gates, database change paths and conventions from the repo profile (`templates/REPO-PROFILE.md`) and the constitution (`AGENTS.md` or `CLAUDE.md`), so fill those in rather than editing the skills. If you do adapt a skill, note it in the repo profile so an upgrade can diff it.

### The package, folder by folder

| Path | What it is |
|---|---|
| `README.md` | the front page: what it is, how to start a first board, what you need |
| `METHOD.md` | the full method, stage by stage, with the "why" behind each step; the flow on one page at its top |
| `RULES.md` | the non-negotiables, and the acts that need the owner's word |
| `OVERRIDES.md` | where the method beats the bundled skills and agents |
| `Foreman-Playbook.md`, `Builder-Playbook.md` | how to do the foreman's part well, and how to run any builder |
| `Superintendent-Playbook.md`, `REHEARSAL.md` | running a whole board under a commission; the rehearsal level every job picks |
| `CHANGELOG.md`, `ROADMAP.md`, `CONTRIBUTING.md` | what changed, what's next, how to help |
| `DESIGN.md` | the look every Topping Out page shares: the hard-hat mark, colours, type, the interaction rules and which source builds each page |
| `flow.html` | the whole flow as one picture: 46 steps in seven stages, swimlaned by who does each, with the skill, agent and template used |
| `skills-wiki/` | the map of every skill and agent: start at `skills-wiki/index.md`; `graph.html` pictures the links |
| `scripts/` | `build_docs.py` (builds `docs/`, the site, from the texts in `site/`), `build_flow.py` (builds `flow.html`), `build_skills_wiki.py` (builds `skills-wiki/`) and `build_foreman_playbook.py` (builds `Foreman-Playbook.html`): edit these, never the pages they write. `wiki_lint.py`, `wiki_graph_html.py` (the Skill Atlas), `skills_wiki_sync.py` (keeps the wiki honest), `picker_style.py` (applies `DESIGN.md` to the picker consoles), `cross-review-dispatch.mjs` (runs `/xreview` headless on another model family) and the voice trio `speak.ts`, `speak-setup.ts`, `bootstrap-env.ts` |
| `skills/` | the 32 skills. Topping Out's own: `f-setup`, `f-sketch`, `f-survey`, `f-blueprint`, `f-schedule`, `f-shift`, `f-board`, `f-signoff`, `f-night-shift`, `f-status`, `f-comply`, `f-inspect`, `f-greploop`, `f-audit`, `f-commission` (with the Superintendent's hooks), and the Logbook's `f-card`, `f-search`, `f-archive`, `f-archive-search`, `f-catchup`, `f-context`, `f-distill`, `f-dream`. Shared: `f-plancheck`, `pack-review`, `xreview`, `adjudicate`, `model-council`, `agent-council`, `speak`, `converse`, and the pane link `orca-pi-connect` (Orca) |
| `skills/f-schedule/templates/` | `PROJECT.md`, `TICKET.md`, `BOARD.json`: the files `/f-schedule` writes for a project (the one copy); `BOARD-v2.json` is an example of a board cut by v2 |
| `agents/` | `simplicity-critic`, `handoff-builder`, `spec-validator-fixer`, the review lenses `f-inspect` calls (`lens-*`, including `lens-instructions`, `lens-migrations` and `lens-loose-ends`), the optional `code-explorer`, `plan-validator` (used only inside `f-plancheck`, as its checklist), and `audit-finder` and `audit-refuter` (the two readers `f-audit` seats) |
| `templates/` | fill-in-the-blanks for every document the method produces, in the order they're used (`METHOD.md`) |
| `snippets/` | code to copy: the gate runner template, the import-scan script, the mutation-probe harness template, the parallel proof, the test-time counter, the site walk's outside grader, and for two lanes the board's pull and push (`board_pull.sh`, `board_push.sh`) and the tested landing (`land_tested.sh`) |
| `examples/example-board/` | a made-up project board (synthetic data, generated by `/f-board`): open `board.html` |
| `examples/example-commission/` | the same made-up board under a commission, with its charter and record |
| `foreman/` | what a project starts with: the Logbook (`logbook/`), the blueprints index and the job templates. The rest of `foreman/` is created in your repo (§2) |
| `addons/deep-agents/` | optional, installed only on yes (above) |
| `addons/burst/` | optional, installed only on yes (above): a slow pytest suite on many rented machines |
| `addons/gaffer/` | optional, in this repo only (never installed): Topping Out Gaffer, a voice agent for your boards and live Orca sessions (§8c) |
| `addons/superintendent-bot/` | optional, in this repo only (never installed): the Superintendent as an Orca bot (§8d) |
| `site/`, `docs/`, `assets/` | the texts of toppingout.dev, the site `scripts/build_docs.py` makes of them, and its images: never installed |

## 2 · Two repos, kept apart (or one, with a boundary)

| Repo | Holds |
|---|---|
| **Records repo** | job files, work orders, reports, reviews, captures, shift handovers. **No product code, ever.** |
| **Target repo** (system under test) | product code only, built in **worktrees** cut by name from `<remote>/<main>` |

**Single-repo mode is supported:** records and product in one repo. The records then live under `foreman/`, `foreman/projects/` and the day folders, and the boundary is by path: a work order's commits touch only product paths, and records are committed separately by the foreman (never in a product commit). The repo profile says which mode the repo uses.

### What Topping Out adds to your repo

Everything below is created by the install (§1) or by a step of the method; the right-hand column says which. In single-repo mode it all sits beside your product code; with two repos, `.claude/` and `foreman/` go in the records repo.

```
your-repo/
├── .claude/
│   ├── skills/                    the 32 skills (see the skills pages)          install
│   ├── agents/                    the 16 agents (see the skills pages)          install
│   └── settings.local.json        the Superintendent's hooks, when it runs in Claude Code (this machine's, git-ignored)   /f-commission
├── .codex/hooks.json              the Superintendent's hooks, when it runs in Codex (trust them with /hooks)   /f-commission
├── .agents/hooks.json             the Superintendent's hooks, when it runs in agy   /f-commission
├── scripts/
│   ├── cross-review-dispatch.mjs  sends the independent review to another AI company's session   install
│   └── speak.ts, speak-setup.ts, bootstrap-env.ts   the voice add-on (optional)   install
├── foreman/                       everything the method owns
│   ├── method/                    the method itself: METHOD.md, RULES.md, the playbooks, REHEARSAL.md, templates/ (every document the method writes)   install
│   ├── REPO-PROFILE-<product>.md  your gates, shell, test adapter, remotes      you, at setup
│   ├── test-adapter.sh            how this repo's tests are run and read        you, at setup
│   ├── ideas/                     IDEA-<date>_<slug>.md                        /f-sketch
│   ├── blueprints/
│   │   ├── README.md              the index: ready, deferred, ideas
│   │   ├── ready/                 BLUEPRINT-<date>_<slug>.md                   /f-blueprint, checked by /f-plancheck
│   │   └── deferred/              plans put off before any build
│   ├── projects/<slug>/           one folder per project                       /f-schedule
│   │   ├── PROJECT.md             the plan cut into jobs
│   │   ├── tickets/               TICKET-<nn>-<slug>.md, one per job
│   │   ├── BOARD.json             the board's data (the only place job state lives)   /f-board
│   │   ├── board.html             the board page, generated from BOARD.json    /f-board
│   │   └── progress.js            the running job's progress bar for board.html, git-ignored   progress.mjs
│   ├── jobs/                      JOB_<date>_<slug>.md: the job in progress    work order 1
│   ├── completed-jobs/<YYYY-MM>/  closed jobs, filed by month                  /f-signoff
│   ├── handovers/                 AGENT-HANDOFF-<date>-job-<N>-<slug>.md, its site-walk answer key, and OPENER-JOB-<N>.txt (the next session's opener)   end of each job with a next job
│   ├── audits/                    AUDIT-<date>.md, one run record per whole-codebase audit, and RULINGS.md, what the owner ruled is not a finding   /f-audit
│   ├── commissions/<slug>/        one per commission: COMMISSION-CHARTER-<slug>.md, COMMISSION.json (its record), OWNER-WORDS.md (your words, logged)   /f-commission
│   ├── logbook/                   lessons that outlive a job                   /f-card, /f-signoff
│   │   ├── logbook_index.md       the card catalogue: every live card, its type and topic, the counts   updated with every card
│   │   ├── logbook_links.md       how cards relate: one supersedes, refines or contradicts another     updated with every card
│   │   ├── entries/
│   │   │   ├── insights/          INSIGHT cards: a lesson or gotcha (why)
│   │   │   ├── methods/           METHOD cards: a repeatable way of doing something (how)
│   │   │   └── builds/            BUILD cards: what a job built
│   │   ├── archived/              older cards moved out past 250 (/f-archive), and dreams/<id>/: each dream's proposal and retired cards
│   │   ├── upkeep.md              one line per close: jobs looked at, cards written, dream, archive, distill preview   /f-signoff
│   │   ├── sessions/              saved copies of past sessions
│   │   ├── ARCHIVE-SYSTEM.md      how cards are moved to the archive
│   │   ├── archive_cards.py       the script that moves them (with its test)
│   │   └── README.md              which skill reads or writes which part
│   ├── templates/                 the job file, by size: JOB-QUICK.md, JOB-STANDARD.md, JOB-FULL.md, JOB-MASTER-BUILDER.md   install
│   ├── ENDGAME-PENDING.md         only while a closed job still owes its end-game steps   /f-signoff
│   ├── ENDGAME-PENDING-<lane>.md  the same, one per lane, in lane mode                    /f-signoff
│   └── INSTALL-RECEIPT.txt        which Topping Out version is installed, and when   install
├── work-sessions/<Month-Year>/Work-<date>/   one folder per working day
│   ├── JOB-<N>-SITE-WALK-ANSWERS.md                                         before work order 1
│   ├── JOB-<N>-SCOPING.md, JOB-<N>-PLAN.md                                  while work order 1 runs, before work order 2
│   ├── JOB-<N>-BUILDER-PREFLIGHT.txt and its -REPORT.md                       before work order 1
│   ├── JOB-<N>-WORK-ORDER-<m>.txt, -REPORT.md, -REVIEW.md                     each work order
│   ├── captures                    test and gate outputs, from the first run and each work order
│   ├── JOB-<N>-GATE2-REVIEW.md                                                gate 2
│   ├── JOB-<N>-LENS-INSPECTION.md, blind-pack/ (the outside review's brief)  the two reviews
│   ├── JOB-<N>-LENS-ADJUDICATION.md, JOB-<N>-XREVIEW-ADJUDICATION.md          their adjudications (a Greptile round: JOB-<N>-GREPTILE-<n>-ADJUDICATION.md)
│   ├── JOB-<N>-ACCEPTANCE-LEDGER.md, the PR body                              before the pull request
│   └── the dev report, JOB-<next>-NEXT-TICKET-DECISION.md, the next session's brief (a topping out: TOPPING-OUT-REPORT.md, NEXT-HEADS.md)   after the merge
├── .claude/skills/deep/, deepagents-ref/, .mcp.json   the Deep Agents add-on (only on yes); its agent skeleton (src/agent/, tests/ …) only for a new project   /f-setup
└── scratch/                       working files (plan checks, councils, voice) and names-kept-out.txt + names-allowed.txt (the names the records push checks for); keep it in .gitignore
```

### A job's files, start to finish

| When | What appears | Where |
|---|---|---|
| The board is checked and you say "go" | the job marked started | `foreman/projects/<slug>/BOARD.json` |
| Before work order 1 | the site-walk answers, the builder pre-flight and its report | the day folder (`JOB-<N>-SITE-WALK-ANSWERS.md`, `JOB-<N>-BUILDER-PREFLIGHT.txt`) |
| Work order 1 | the job file, plus the first test and gate captures; meanwhile the foreman writes the scoping and the plan (`METHOD.md` §6) | `foreman/jobs/JOB_<date>_<slug>.md`; the day folder (`JOB-<N>-SCOPING.md`, `JOB-<N>-PLAN.md`) |
| Each work order | the work order, the builder's report, the foreman's review | the day folder (`JOB-<N>-WORK-ORDER-<m>.txt`, `…-REPORT.md`, `…-REVIEW.md`) |
| Gate 2 | the foreman's review of the whole build, with its `result:` line | the day folder (`JOB-<N>-GATE2-REVIEW.md`) |
| The two reviews | the lens inspection, then the brief for the outside reviewer, and each one's adjudication with its `result:` line | the day folder (`JOB-<N>-LENS-INSPECTION.md`, `JOB-<N>-LENS-ADJUDICATION.md`, `blind-pack/`, `JOB-<N>-XREVIEW-ADJUDICATION.md`) |
| Before the pull request | the acceptance ledger and the PR body | the day folder |
| After the merge (`/f-signoff`) | the job file moves; the lessons become Logbook cards; the end-game lock opens | `foreman/completed-jobs/<YYYY-MM>/`, `foreman/logbook/`, `foreman/ENDGAME-PENDING.md` |
| Then, in order | the dev report, the next-ticket decision, your confirmation, the board close, the handover and the next session's opener; the lock clears; the records are pushed (at the board's head: the close, the topout, the topping out report and the next heads instead, `METHOD.md` §11b) | the day folder; `BOARD.json`; `foreman/handovers/` (`OPENER-JOB-<N>.txt` beside the handover) |

The product's own changes never go in these folders: they're built in the job's worktree and reach `main` only through the pull request.

## 3 · Gate runners

Write one runner per job (copy `snippets/run-gates.sh` and fill in its CONFIG and GATES blocks):
- it starts with `WT=` and `LOG=` lines, and every run is `env -u <paid keys> ...`;
- it writes one `.txt` and one `.exit` per gate, plus a `summary.txt` ending `ALL DONE`;
- runs go one at a time, and each is called with a label (`t0`, `t1`, ..., `t-final`), so captures never overwrite each other;
- the whole-suite gate (`run_full_gate <name> <paths>`) runs through the repo's test adapter (`ADAPTER=` in the runner's CONFIG), at `t-final` (once a job, after the last repair; `t-final-<n>` only where CI doesn't run the whole suite) and any `*-full` label, prints a `WORKERS <name>:` line (the worker count the adapter used, or "not set by this adapter"), and writes `PATHS <name>: <paths>` to the summary (base-vs-head reuses a t-final capture by that line); at `t0` it records a skip, because main's CI at the branch point is the baseline (`METHOD.md` §8 step 6; `WHOLE_AT_T0=1` where CI doesn't run the whole suite), and at other labels too, because each work order already ran its affected tests (`METHOD.md` §7). A suite under about 5 minutes runs it every time (`FULL_EVERY_CAPTURE=1`, the repo profile's "Whole suite every work order: yes"); `FULL_EVERY_CAPTURE=burst` ("with Burst") does so only where the Burst add-on is on.

A code area that no gate covers gets its own runner by explicit path: another copy of the same template, whose gates name that area's tests.

## 3b · The mutation-probe harness

One script per job (e.g. `tests/acceptance/<ticket>_mutation_probes.py` in the target repo). Each probe finds its guard **by a unique anchor read from the file** (never a hand-copied line number), breaks it in place, runs the named tests, prints **BITES** (red) or **GREEN** (still passing), then restores the file byte for byte. A full run exits non-zero if any probe is GREEN. Probes are written in the work order that adds the guard (`WORK-ORDER.txt` B.2b). The harness to copy: `snippets/mutation_probes.py` (fill in its CONFIG block and add one `Probe` per guard). It reports BITES, GREEN, DIRTY or UNRUN (a test that fails by raising still bites, and the line shows its first error), restores every file byte for byte, and refuses to run with an empty probe list. Before sending a work order, `PROBE_ROOT=<the tree after its edits> python <harness> --check-anchors` checks every anchor still matches exactly once, without running tests.

## 4 · The pane link (Orca, with Pi, Claude Code or agy)

The bundled skill **`skills/orca-pi-connect`** lets the foreman send pointers to a builder in the pane beside it, Pi, Claude Code running any Claude model, or Antigravity's CLI `agy` running any model it lists, in **Orca** (the builder pane split to the foreman's right, in the job's worktree), and wait on the builder's real turn-end signal. It needs:
- **Orca** installed, with both sessions running inside it (`orca` on PATH; the foreman's pane has `ORCA_TERMINAL_HANDLE`);
- Pi's global stop extension, listening to `agent_settled`: bundled at `skills/orca-pi-connect/pi-extension/foreman-stop.ts` (writes `~/.pi/agent/foreman-stops.log`). Copy it to `~/.pi/agent/extensions/` and restart Pi so it loads. A Pi that already runs another stop extension writes to that extension's log: pass its path as `--log`. **Or, for a Claude Code builder:** run `node .claude/skills/orca-pi-connect/claude-code/claude-builder.mjs --model <model>` once (any Claude model; the default permission mode is `auto`; `--mcp all`, the default, loads the repo's `.mcp.json` servers without the per-worktree prompt, `--mcp none` loads none), and trust the folder your job worktrees live in once (`orca-pi-connect`, "A Claude Code builder"). It writes a Stop hook and the builder's settings under `~/.claude/foreman-builder/`, outside every repo; the hook writes `~/.claude/foreman-stops.log`. A Claude builder uses your Claude plan, the same limit as the foreman. **Or, for an Antigravity builder (`agy`):** run `node .claude/skills/orca-pi-connect/agy/agy-builder.mjs --model <model>` once (any model `agy models` lists; the default mode is `auto`). It writes the builder's setup and a stop hook under `~/.gemini/foreman-builder/` and adds one `"foreman-stop"` entry to agy's `~/.gemini/config/hooks.json`, leaving your other entries; the hook writes `~/.gemini/foreman-stops.log`, and only for a builder the launcher started. The launcher trusts the job's worktree for that session only, so no trust prompt stops it (`orca-pi-connect`, "An Antigravity builder"). An agy builder uses the Google plan agy is signed in with.
- a bound pane and Pi session ID before anything is sent: a pane the foreman opened itself binds at once (exactly one new pane, on its right, a fresh session id, or the old one when resuming after host sleep, `orca-pi-connect` §1b; the handshake proves it); a pane it did not open, or a wrong count or place, needs the owner's yes (`orca-pi-connect` §1 gives the conditions);
- **a background stop watcher**, armed after every send (`.claude/skills/orca-pi-connect/stop-watch.mjs`, run as a background command so its exit wakes the foreman). A foreman that only checks the stop log during its own turns misses stops made while it's idle.

Without it, or with another pane host, hand-carry the one-line pointers: the method is the same either way. (The night shift needs Orca.)

## 5 · Optional guard hooks

Topping Out ships one set of hooks, the Superintendent's (`skills/f-commission/hooks/`), installed only with a commission. Beyond those, if your tool supports hooks (Claude Code's PreToolUse hooks, for example), a migration guard is worth adding. The principle: **migrations and schema files can't be edited until the owner types an exact phrase.**

## 6 · Projects and the board

When a board reaches its head, the end game **tops it out** (`METHOD.md` §11b): a report, the board frozen as the project's record, and candidate next heads; the next head gets a new board. Work found while testing goes on an **iteration board** (`init --iteration`).

`/f-schedule` writes `foreman/projects/<slug>/` in the **records** repo. The skills carry what they need: `skills/f-schedule/templates/` and `skills/f-board/render_board.py` (Python 3, stdlib only). Copy the whole skill folders, not just `SKILL.md`. The first publish creates the board page's link; `BOARD.json` keeps it, and every `f-board` event republishes there when the foreman's host has an artifact tool (Claude Code does; agy and codex don't, so they report `publish owed` and the next Claude Code session catches up). `board.html` on disk is always current and refreshes itself every minute in any browser, Orca's included.

## 7 · Start a job

0. If the work is a big plan, run `/f-schedule` first and pick the `next` job; the job builds that ticket. A project that wasn't cut still needs its board before "go": `render_board.py foreman/projects/<slug>/BOARD.json init …`, then `add` the planned jobs (and `add --merged` any already merged).
1. **The first job on a board** (the repo's first board, or a new head's board after a topping out): fill `templates/SESSION-OPENER-FIRST-JOB.txt` (no shift handover exists yet). **Every later job:** fill `templates/HANDOFF-SESSION-BRIEF.md`, ask the `handoff-builder` agent to build the shift handover from it, then fill `templates/SESSION-OPENER.txt`.
2. In Orca, the session that wrote the opener opens the foreman itself, on your word, and sends it there (`/orca-pi-connect`, "The next session"). Without Orca, paste it into a fresh foreman.
3. Follow `METHOD.md` from §2.

**To run a job without you (an autonomous run):** in a fresh foreman, instead of pasting the opener, type `/goal autonomous run: <path to OPENER-JOB-<N>.txt>, until done or stopped` (add `, spend up to <n> USD (read, or a ceiling under it)` if the walkthrough needs a live key or a paid review seat; the builder's own bill never counts). It takes that one job from the site walk to the merge and the end game, and repairs what goes red and stops only on the conditions `RULES.md` ("An autonomous run") lists. `RULES.md` ("An autonomous run") says exactly what it covers. Before leaving it alone: pre-allow in your coding tool the commands it will run (`git push`, `gh pr create`, `gh pr merge`, the browser tools), and leave the browser open, or it waits on a prompt. **Several jobs in a row (a night shift):** in a fresh session in the records checkout, type `/goal night shift: jobs <board id>, <board id>, until done or stopped` (or `/goal night shift: 2 jobs, auto-pick, until done or stopped`). The first job's opener must exist, and the repo profile must name the **Foreman launch command** (how you start a foreman session, with your usual flags). In the morning read `foreman/handovers/NIGHT-SHIFT-<date>.md`.

**To hand a whole board to one session (a commission):** once the board exists, run `/f-commission <the goal, in one sentence>` in a foreman session. It drafts the charter from your records, asks at most four questions, commits the charter, installs the Superintendent's hooks for the tool you use (`skills/f-commission/hooks/README.md`; Codex needs them trusted in `/hooks`), and prints one grant line. Paste that line to start; the Superintendent runs, merges and adds the board's jobs and checks in when it needs you (`Superintendent-Playbook.md`; `RULES.md`, "A commission"). To run it as an Orca bot instead, started with a typed `go`: §8d.

## 8 · Windows notes

Each of these cost a turn the first time it bit. Read them before the first job on a Windows machine.

- **Line endings.** A system-wide `core.autocrlf=true` turns checked-out files into CRLF. Byte-level tests then pass in the worktree and fail after a fresh checkout, and `git archive` applies the same conversion, so it can't stand in for a Linux checkout. Pin LF in the repo with a `.gitattributes` (`* text=auto eol=lf`) and set `git config core.autocrlf false` there.
- **`ref:path` arguments.** Git Bash rewrites anything that looks like a path, including `HEAD:src/app.py`. Prefix the command with `MSYS_NO_PATHCONV=1`, or run that one git call from PowerShell.
- **Headless Chrome screenshots** need an absolute output path; a relative one is silently written elsewhere or not at all.
- **The stop watcher can be reaped.** The coding tool may kill background shells under memory pressure, and a dead watcher means the foreman can't see the builder stop. `orca-pi-connect` §6 tells the foreman to read the Stop log itself at the start of its next turn, and to go hand-carried if the log can't be read. A real job reported that setting `CLAUDE_CODE_DISABLE_BG_SHELL_PRESSURE_REAP=1` before starting Claude Code stops the reaping; treat that as a reported workaround, not a documented setting.

## 8b · Running in the cloud (a Linux server)

Jobs and night shifts can run on a small Linux server you rent, driven through Orca, while your own computer sleeps. Orca on your computer becomes a window onto the server: close it and the work goes on.

**What you need:** a VPS from any provider, Ubuntu 24.04 LTS, about 4 cores, 8 GB of RAM and 50 GB of disk or more (a job with its foreman, builder and tests used 2 to 3 GB of RAM); a free Tailscale account; Orca on your computer. Below, `<user>` is the server user you create and `<ts-ip>` is the server's Tailscale address. **Agents never run `sudo`:** every `sudo` line is yours, typed over `ssh -t <user>@<ts-ip> "sudo ..."`.

1. **Harden the server.** Log in with an SSH key; create `<user>` with sudo and give it the key; in `/etc/ssh/sshd_config` set `PasswordAuthentication no` and `PermitRootLogin no`; turn on `unattended-upgrades`; `ufw` denies all incoming. Install Tailscale on the server and on your computer, then allow SSH only on Tailscale (`sudo ufw allow in on tailscale0 to any port 22 proto tcp`) and remove the public SSH rule. Test each step in a second terminal before closing the first; the provider's web console is the way back in if you lock yourself out. Take a snapshot if your provider offers one.
2. **Install Orca.** Download Orca's Linux `.deb`, then: `sudo apt-get install -y xvfb ./orca-ide_<version>_amd64.deb && sudo ufw allow in on tailscale0 to any port 6768 proto tcp && sudo loginctl enable-linger <user>`. On Linux the command is `orca-ide`; `xvfb` gives Orca's browser a virtual screen, and linger keeps your services running after you log out.
3. **Pair your computer.** On the server, in the foreground: `orca-ide serve --port 6768 --pairing-address <ts-ip>`. It prints a pairing link: **a secret, like a password.** Paste it into Orca on your computer (Settings → Remote Orca Servers → Add Server), then stop the server with Ctrl+C. Install it as a service so it always runs: `orca-ide serve service install --port 6768 --bind <ts-ip> --pairing-address <ts-ip>` (binding to the Tailscale address keeps it off the public internet). The service also writes an `orca` command into `~/.local/bin`, which the skills call. On your computer, set Settings → Browser → Remote server workspaces to **Server (streamed)**: pages then load on the server, so they work with your computer closed.
4. **Install the tools as `<user>`, no sudo,** under `~/.local`: Node 22 (the official tarball, checksum checked), `gh`, then `npm config set prefix ~/.local` and `npm install -g` Claude Code, the codex CLI and Pi (the version `agent-council`'s `references/` pins, §1). Copy Pi's stop extension to `~/.pi/agent/extensions/` (§4). Put `~/.local/bin` on `PATH` in `~/.bashrc`. Python: `sudo apt-get install -y python3-venv python3-pip python-is-python3` (the last gives you `python`, which `/f-setup` and the checks call).
5. **Sign in.** `orca-ide account add --agent claude` and `orca-ide account add --agent codex` each print a link to open on your computer; agents Orca starts use these accounts (a plain `claude auth status` over SSH may still say logged out: that's expected). `gh auth login --web`, then `gh auth setup-git`. API keys go in a file only you can read (`chmod 600`), sourced from `~/.bashrc` and `~/.profile`. **Write it with Unix line endings:** a key copied from Windows can carry a trailing carriage return that breaks every call. `cat -A <file>` must show lines ending in `$`, not `^M$`.
6. **Your repo.** Clone it, create its environment (a Python `.venv`, say), install Topping Out (§1), and register it with Orca: `orca-ide repo add --path <repo> --kind git`. In the repo profile, set the **Foreman launch command** and the **Runs on** line (`templates/REPO-PROFILE.md`), so every foreman knows it is on a server.
7. **The codex sandbox (Ubuntu 24.04).** The independent inspection runs codex read-only, and its sandbox needs `bwrap`, which Ubuntu 24.04's AppArmor setting blocks for ordinary users. Without this, codex stops with a sandbox error. Once, as you: `sudo apt-get install -y bubblewrap`, then save this as `/etc/apparmor.d/bwrap` and load it with `sudo apparmor_parser -r /etc/apparmor.d/bwrap`:
   ```
   abi <abi/4.0>,
   include <tunables/global>

   profile bwrap /usr/bin/bwrap flags=(unconfined) {
     userns,
     include if exists <local/bwrap>
   }
   ```
   Check: `bwrap --unshare-user --ro-bind / / true` exits 0.
8. **Start work** from Orca on your computer, in the server's workspace: a job (§7) or a night shift. Then you can close your computer.

**On a server:**
- **Browser work uses Orca's browser** (`orca tab create`, `snapshot`, `click`; METHOD.md §10). No browser extension runs there, and Playwright isn't needed.
- **Something needs installing system-wide?** The foreman stops and asks you; it never tries `sudo`.
- **Watching it:** `free -h` and `uptime` over SSH, or your provider's dashboard.
- **Your phone (optional):** Orca Mobile pairs with the server over Tailscale (the phone on your tailnet): `orca-ide pair --mobile --address <ts-ip>`, then scan the QR code (a secret). Mobile pairing needs the service listening on every interface, so install it with `--bind 0.0.0.0 --refuse-public` instead (the firewall still allows port 6768 only on Tailscale, and Orca refuses public addresses).

## 8c · Voice agent add-on (Topping Out Gaffer)

`addons/gaffer/` is an **optional, repo-only add-on** (not installed into project repos by `/f-setup`). Run it straight from your Topping Out checkout when you want hands-free spoken briefings, board/owner-queue checks, and unprompted stop alerts over Bluetooth headphones on your PC or phone. Say `"Gaffer, ..."` (or `"Orca"` / `"Radio"`).

**Keys:**
- **`OPENROUTER_API_KEY` (required):** runs the Brain (`anthropic/claude-haiku-5.5`), Grok Voice TTS (`x-ai/grok-voice-tts-1.0`), and OpenRouter audio STT fallback (`openai/gpt-audio-mini` on WAV/MP3, `google/gemini-3.8-flash` on WebM/Ogg).
- **`OPENAI_API_KEY` (optional):** when set (and `GAFFER_STT_PROVIDER` is not `openrouter`), defaults speech-to-text to OpenAI's dedicated `gpt-4o-mini-transcribe` endpoint instead of a chat audio model.

**Run locally (PC):**
```bash
npx tsx addons/gaffer/server.ts
```
Open `http://127.0.0.1:4111` and tap **CONNECT GAFFER** (zero paid calls and zero Orca polling happen before you connect with audio unlocked).

**Phone access over Tailscale:** remote requests are locked by default. Set either `GAFFER_ALLOWED_TAILSCALE_USER` (matches Tailscale Serve's `Tailscale-User-Login` header) or `GAFFER_TOKEN` (shared secret sent via `X-ToppingOut-Token` header and exchanged for an `HttpOnly; SameSite=Strict` cookie via `POST /api/auth`, never in URL query strings), then expose privately on your tailnet:
```bash
GAFFER_ALLOWED_TAILSCALE_USER="you@example.com" npx tsx addons/gaffer/server.ts
tailscale serve --bg --https=4111 http://127.0.0.1:4111
```

**Settings (`GAFFER_*`; legacy `ORCA_VOICE_*` aliases also work):**
- `GAFFER_HOST` / `GAFFER_PORT`: bind address and port (default `127.0.0.1:4111`).
- `GAFFER_TOKEN` / `GAFFER_ALLOWED_TAILSCALE_USER`: remote auth gate (one is required for Tailscale/remote access).
- `GAFFER_LLM_MODEL` / `GAFFER_LLM_PROVIDER`: override Brain model (`anthropic/claude-haiku-5.5` via OpenRouter default).
- `GAFFER_STT_PROVIDER` (`openai` or `openrouter`), `GAFFER_STT_MODEL` (`gpt-4o-mini-transcribe`), `GAFFER_OR_STT_MODEL` (`openai/gpt-audio-mini`), `GAFFER_LANGUAGE` (`en` default, `auto` disables).
- `SPEAK_GROK_VOICE`: Grok voice (`leo` default).
- `GAFFER_STYLE` (`brief` default, or `speak`), `GAFFER_ALL_STOPS` (`0` default: only decision stops; `1` alerts on all stops), `GAFFER_MANAGED_BUILDER_ALERTS` (`0` default: suppresses routine work-order stops on managed Builders while their paired Foreman is working; `1` alerts on them), `GAFFER_POLL_MS` (default `2500`, minimum `2500`), `GAFFER_ALERT_COOLDOWN_MS` (default `30000`), `GAFFER_LOCAL_AUDIO` (`1` enables headless Windows MediaPlayer fallback), `GAFFER_OWNER_NAME` (optional greeting name).

**Safety note:** Every confirmed voice message is prefixed with `[voice] `, refuses leading `/`, `!`, or `#` command prefixes, and refuses standalone gated acts (`merge`, `push`, `open the PR`, `greploop`, migrations) until `RULES.md` defines voice approval authority.

## 8d · The Superintendent as an Orca bot (add-on)

`addons/superintendent-bot/` is an **optional, repo-only add-on** (`/f-setup` never installs it into a project). It runs a commission in one Orca chat. You type `go` to the plan it shows you instead of pasting the grant line. It is sent on when a turn ends with work left, a timer wakes it when it has stopped, a hook refuses any merge or push your grant doesn't cover, and you can switch the same chat to GPT or Gemini.

1. **In Orca, make a bot:** the **+** beside **Bots**, **New bot**, name `Superintendent`, agent Claude, this computer as host.
2. **From your Topping Out folder:** `node addons/superintendent-bot/setup/setup.mjs install --records "<the project's folder>" --apply`.
3. **Check that the bot has full access** (its settings, Permissions; Orca's default for a new bot), then tell it in its chat what you want done.

**Updating it:** `/f-setup` in the project does it, after the project's own files. By hand, once those are up to date and on main: `node addons/superintendent-bot/setup/setup.mjs update --repo "<the project's folder>" --apply`.

What you agree to, a throwaway project to try it on, switching it and taking it away: `addons/superintendent-bot/README.md`.

## 9 · Tested setup

**Tested:** Windows 11, Claude Code as the foreman, Git Bash for work orders, Node 22, Python 3.12, on real repos since September 2026. **Also run:** jobs and night shifts on an Ubuntu 24.04 server through Orca (§8b).

**macOS and desktop Linux:** nothing in the core method needs Windows. The installer and the checks are Node and Python, the work orders are Bash, and the Windows-specific parts are workarounds (§8); only the voice add-on's playback needs Windows. If something breaks on another system, it is most likely a path or shell difference an agent can fix in place.

| Part | Needed | Notes |
|---|---|---|
| A foreman: a coding agent that runs skills (Claude Code tested; agy on a Gemini model supported, its first full job still to run) | required | an agy foreman reads the skills from `.agents/skills/` (`/f-setup` mirrors them there); its lens agents run on its own model; its site walk is graded by Claude, and its work inspected by Claude (codex when Claude is unavailable); its plan check seats every family but Gemini; the board publishes in `local` mode (the artifact publish is Claude Code's). Autonomous runs and night shifts use agy's own `/goal`; run one job with it attended first |
| A builder: any coding agent that can read a file, run a shell and write a report | required | `Builder-Playbook.md` |
| `git`, Node 18+, Python 3.9+, Bash | required | `/f-setup` checks each |
| Pi | optional | Pi runs the plan check's OpenRouter readers and `agent-council`, and is the default builder harness. A Claude Code builder (any Claude model) or an agy builder (Antigravity's CLI, any model it lists) can build instead (`orca-pi-connect`, §4) |
| Orca (the workspace) | required to run without you | the pane link (`skills/orca-pi-connect`, §4): the foreman sends each work order to the builder beside it; autonomous runs, the night shift and the cloud setup run through it. Without Orca a job still runs with you: you carry each one-line pointer to the builder by hand, which `/f-setup` warns about |
| Greptile | required | the review rounds on every PR (`skills/f-greploop`): the Greptile app installed on the repo. `/f-setup` warns if it isn't |
| An OpenRouter key | required | the councils' readers from other model families, the plan check's Gemini seat when Antigravity's `agy` is missing (`f-plancheck`, whose suggested pool is `sol` · `claude` · `gemini-hydrogen-agy`, every family but the plan author's, with `gemini-hydrogen` on OpenRouter in place of the agy seat), and voice. Paid calls only within a cap you set; tests always run with paid keys stripped. `/f-setup` warns if `.env` has no `OPENROUTER_API_KEY` |
| Antigravity's CLI `agy`, signed in with your Antigravity subscription | optional | the plan check's Gemini seat on the subscription, no per-call charge (`gemini-hydrogen-agy`, `f-plancheck`); without it that seat runs on OpenRouter (`gemini-hydrogen`) |
| A session from a second model family (the independent review) | required (`METHOD.md` §8) | its CLI lets the dispatcher run it headless (Claude, codex and Gemini foremen: `METHOD.md` §8 step 4); hand-carrying the brief into that family's session also works |
| Paid calls | opt-in, per job | the councils, voice and a live-key walkthrough spend money only within the cap you name; tests always run with paid keys stripped. Voice needs Windows audio playback today; `agent-council` needs the pinned Pi CLI (§1) |

**Removing it:** the package's files are the `installed …` lines in `foreman/INSTALL-RECEIPT.txt`, including those an upgrade added. Delete those you haven't adapted, then the receipt and the lines the installer added to `.gitignore`. With the Deep Agents add-on, also remove the `docs-langchain` entry from `.mcp.json` if it was merged by hand, and `deepagents-ref/sources/`. The agent skeleton (`starter …` lines) is your product code and stays. Your records are yours and stay: `foreman/jobs/`, `foreman/completed-jobs/`, `foreman/projects/`, `foreman/handovers/`, the Logbook's cards, `foreman/REPO-PROFILE-*.md`, `foreman/test-adapter.sh` and the day folders.
