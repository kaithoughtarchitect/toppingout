---
name: f-setup
description: >
  Install Topping Out into a repo, or upgrade an existing install and the
  project's Superintendent bot with it, then fill in the repo profile, the names
  files and the test adapter, and prove the install. Use when the user runs
  /f-setup, says "set up Topping Out here", "install the method", "upgrade Topping
  Out", "update Topping Out", "update the bot", "is there a new version", or
  points at the package and asks to install it. Commits and pushes an upgrade
  only on the owner's word; never overwrites a file the repo already has, except
  an unadapted one during an upgrade.
---

# Topping Out: Setup

One command from an empty repo to a repo ready for its first job: the files installed, the repo profile written from what the repo actually has, the names files, the test adapter proved, and the checks run.

**First run, before the skill is installed:** start a session in the repo and say `Read <package>/skills/f-setup/SKILL.md and follow it`. The install copies this skill too, so every later run (an upgrade, a re-check) is just `/f-setup`.

**The contract:**
- **Copy only what's missing; never overwrite.** A file the repo already has may carry its adaptations (`SETUP.md` §1 "Adapt"). The installer's upgrade mode is the only path that replaces a file, and only one unchanged since the last install.
- **Find out before asking.** Read the repo for every profile field it can answer; ask the owner only what it can't, in one batch.
- **Git custody:** setup never stages, commits or pushes on its own. An install ends with the list of files for the owner's commit. An upgrade asks for each of those acts by name, in one question (Step 1b item 5): on the owner's word it stages exactly the installer's `== to commit` list, commits it, and pushes it or opens its PR.
- **Secrets:** read the names of keys in `.env` files, never their values; never print a value. Never echo the names kept out of records (Step 3) into chat or a tracked file.
- Ends with one line: `F-SETUP: READY <profile path>` or `F-SETUP: HALTED <specific reason>`.

---

## Step 0 · Where things are

- **The repo:** the current working repo. If it isn't a git repo, HALT: `not a git repo`. **Never from the Superintendent bot's own chat** (your own folder is then one under `~/.orca/bots/`): an update changes the bot's instructions and its hooks, and its guard lets only records go to main. Change nothing, tell the owner to open a normal session in the project's main folder and type `/f-setup` there, which updates the project and the bot, and HALT: `run it in the project's main folder`.
- **The package:** a folder holding `METHOD.md` and `skills/`:
  - the path the owner gave, or the folder this file sits in (`<package>/skills/f-setup/`);
  - an installed copy (`.claude/skills/f-setup/`) is not the package. If no package folder is at hand (the skills came from a skills installer, or this is an upgrade), clone it: `git clone <the package's repo URL> scratch/topping-out-package` (the URL the owner gives, or the one in the receipt's `package:` line). Use a full clone, not `--depth 1`: an upgrade diffs against the receipt's old revision.
- **Mode:**
  - `foreman/INSTALL-RECEIPT.txt` exists → **upgrade** (Step 1b).
  - No receipt, but `foreman/method/` or Topping Out skills in `.claude/skills/` already present → an install from before receipts. Don't run install mode (it would stamp today's revision over older files). Ask the owner for the package revision it came from, write a receipt with that `revision:` line, then upgrade. If nobody knows it, upgrade by hand (`SETUP.md` §1, "Upgrade by hand").
  - Neither → **install** (Step 1a).
- **The one question asked first** (at an install; an upgrade asks nothing here, it keeps the add-ons in the receipt's `addons:` line): "Is this product an AI agent built on LangChain, LangGraph or Deep Agents?" (yes / no / not sure; the repo's `requirements.txt`, `pyproject.toml` or `package.json` naming `deepagents`, `langgraph` or `langchain` makes yes the default; "not sure" is answered from those files, and none of them naming one means no). Yes adds the Deep Agents add-on (Step 1c); no skips it, and the profile's framework check is `none` unless the owner names another.
- **Prerequisites:** `git`, `node` (18 or later), `python` (3.9 or later), and a Bash shell (Git Bash on Windows): work orders run in Bash (`templates/REPO-PROFILE.md`, "Shell for work orders"). Check each with `--version`; a missing one is a HALT naming it.
- **Required tools, checked and warned about (never a HALT):** Pi (`pi --version`: the plan check's OpenRouter readers and `agent-council` run on it, and it is the default builder), Orca (`orca --version`; on Linux, outside an Orca terminal, `orca-ide --version`: a plain `orca` there is the GNOME screen reader), the Greptile app on the repo (the repo's installed GitHub apps, or ask the owner once), and an OpenRouter key (the name `OPENROUTER_API_KEY` in `.env`, never its value). Each one missing gets one loud line, `REQUIRED BUT MISSING: <tool>: <what it costs you>` (Pi or Orca: work orders carried by hand unless the builder is Claude Code or agy, and no OpenRouter plan-check readers without Pi, no autonomous run or night shift; Greptile: no review rounds on PRs; OpenRouter: no plan-check readers from other model families), repeated in the final report. Setup still finishes.

## Step 1a · Install

1. `node <package>/skills/f-setup/install.mjs --repo <repo> --dry-run`: show the owner the count and the `kept …` lines (files the repo already has, which are never replaced; a skill kept under the same name may be the repo's own, so say which).
2. `node <package>/skills/f-setup/install.mjs --repo <repo>`: copies what's missing, creates the `foreman/` folders, writes `foreman/INSTALL-RECEIPT.txt` with the `installed …` lines, and adds `scratch/` and `foreman/projects/*/progress.js` (the running job's progress bar file, written beside `board.html` by `skills/f-board/progress.mjs`) to `.gitignore` unless git already ignores them. Exit 2 with "uncommitted changes" means the package checkout is dirty: report it and HALT (the receipt would name a revision that doesn't match the files).
3. **Tools that read `.agents/skills/`** instead of `.claude/`: if the repo has an `.agents/` folder, the owner names such a builder, or **the foreman or master builder runs in agy** (agy finds a workspace's skills only in `.agents/skills/*/SKILL.md`, never in `.claude/`), mirror `.claude/skills/` there the same way (copy only what's missing).

## Step 1b · Upgrade (also: "update Topping Out", "update the bot")

The owner types `/f-setup`; everything below is this skill's work. Say what each step found in one line.

1. **A clean point:** the repo on its main branch (`git branch --show-current`), no tracked changes in the files the upgrade touches. Not clean: say what's open and HALT. Whether a job is open is item 4's to say: its refusal has the words for the owner.
   - **Level with its remote,** where it has one: `git fetch`, and when it is behind, as it is when a Superintendent bot pushes from a working copy of its own, `git merge --ff-only @{u}`. When both sides have new commits, say so, and merge on the owner's word, never a rebase.
   - **Other working copies** (`git worktree list`): the bot's own, which item 4 names, is no job's. One that no job file names isn't either, as far as the method can tell (`RULES.md` rule 15): name those in item 5's message, so that the owner can say otherwise, and don't stop for them.
2. **The package on this machine:** the receipt's `package:` path if it exists here and is a git checkout of the receipt's URL; otherwise `scratch/topping-out-package` (clone it from the receipt's URL, full clone, if it isn't there).
3. **Is there anything new?** `node <package>/skills/f-setup/install.mjs --repo <repo> --pkg <package> --check` (read-only: it fetches the package's remote, and looks at the project's Superintendent bot as well, where this computer has one). `UP TO DATE`: say so and stop with `F-SETUP: READY` (an add-on that asks for the newest revision: item 4 and `--upgrade --apply` all the same, which then only moves the receipt). `UPDATE AVAILABLE for this project's Orca bot`: only the bot is behind, so nothing is written or committed in the repo, and `--upgrade --apply` isn't run. Run item 4, which brings the package up to date, then item 8b's command without `--apply`. Tell the owner what's new and what that says changes, ask for the bot alone, run it with `--apply` on their yes, and end with item 9 and Step 6.
4. **The plan, with the newest package:** `node <package>/skills/f-setup/install.mjs --repo <repo> --pkg <package> --upgrade --pull`. It fast-forwards the package checkout, then prints the plan and **what's new** (the `CHANGELOG.md` lines this install hasn't seen), writing nothing in the repo.
   - Exit 1: a job is open (`foreman/jobs/JOB_*.md`) or an end game is owed (`foreman/ENDGAME-PENDING.md`, or a lane's `foreman/ENDGAME-PENDING-<lane>.md`), or the project's bot isn't between two jobs. Report it, with the words the line gives to type in the bot's chat, and HALT.
   - **Go by the newest text:** when it prints that this skill's own text is newer in the package, read that file and go on by it from here. What you have done so far stands.
   - **Lane mode** (the repo profile's "Lanes" row names lanes, not `none`): the installer sees only this machine's files, so before applying also read the board through `snippets/board_pull.sh <remote> <board path>` for every board on `foreman-lanes`, and run `endgame.mjs check --all`. Any job in progress on either lane, or any lock open: report it and HALT. Upgrade only when both lanes are idle.
   - Exit 2: report the installer's line. A diverged package checkout: clone a fresh one into `scratch/`. A receipt without a git revision, or a package without that revision: upgrade by hand (`SETUP.md` §1, "Upgrade by hand").
   - **Run the package's installer**, never the installed copy in `.claude/skills/f-setup/`: the package's is the new one.
5. **Show the owner, then ask once.** Show what's new in plain words, the plan's counts (added, replaced, kept for a hand merge, removed), the merge you propose for each adapted file (item 6), and the bot where the plan names one: it gets the new version too, and keeps its chat and its work. The question names each act by itself: update the project's files; commit them; push them to main (or open the pull request, where the repo merges through those); then, after those three, update the bot, with main merged into its own working copy where it has one. A yes covers the acts you named and no other, and the owner may take only some. On it: `… --upgrade --apply`. An install from before the progress bar also gets `foreman/projects/*/progress.js` added to `.gitignore`, listed under `== to commit`.
6. **Adapted files** (changed here and in the package): for each, diff the repo's copy against the package's and merge the package's change into the adaptation by hand. The owner sees each merge before it is written, in item 5's message. **Gone from the package but adapted here:** ask the owner, keep or delete. **Added back:** a file listed under "add" that the repo once had and deleted on purpose (the voice trio, say): ask before keeping it.
6b. **The `.agents/skills/` mirror** (Step 1 item 3), if the repo has one: copy each Topping Out skill the upgrade added or replaced over its mirror, and remove the mirror of one the upgrade removed, so a foreman in agy never runs an older skill than one in Claude Code. A mirrored skill that differs from its `.claude/` copy before the upgrade was adapted there: keep it and name it in the report.
7. Any repo-profile row that names a path the upgrade removed: update it. Re-read the profile against the current `templates/REPO-PROFILE.md` and add any row the template gained since the old revision (e.g. "Test time", "Parallel workers", "Burst", "Runs on", and the four audit rows: "Audit every", "Threat model", "Audit rulings", "Audit tools"), found out the same way as Step 2. **Every board re-rendered** when the upgrade replaced `render_board.py` or `commission_view.py`, which draw its page: `python .claude/skills/f-board/render_board.py <each>/BOARD.json render` for every project board (`<records>/projects/*/BOARD.json`; never the method's example board or a scratch copy) (topped-out boards too: they get no more events, so without this they keep the old page for good); the changed `board.html` files go in the step 8 commit. Then the names files (Step 3: make what is missing, then its check) and Step 5.
8. **Commit and push, on the owner's word:** stage exactly the paths under the installer's `== to commit` (`git add -A -- <each path>`, so new files and removals are included), plus the files steps 6 and 7 changed (the re-rendered boards included); then `git status --short` must show none of those paths unstaged or untracked. Commit with a subject only, no trailer (`Topping Out <old> to <new>: <what's new, in a few words>`). A file that item 6 merged by hand goes in only once they have seen that merge. Then push it, or open the PR, where item 5 got a yes to that; otherwise that stays the owner's.
8b. **The Superintendent bot,** where the plan names one: it lives in Orca's folder, outside the repo. Run the `update` command the installer printed. Without `--apply` it writes nothing and says one of these:
   - `An update is ready`: on the yes from item 5, run it again with `--apply`. Where the bot has a working copy of its own, that merges main into it first, as the bot does itself before it pushes records.
   - `is up to date`: nothing to do.
   - `can't be updated yet`: it names what comes first. Do what is yours of that (the project's files, their push) and run it again. Where it waits for the owner or for a pull request, say which, and that `/f-setup` does the rest after that.
   - Hooks for Codex that wait for approval are a question of their own, since the answer changes the owner's Codex settings. It is only needed before they switch the bot to GPT.
9. **New switches the update brought:** offer each that applies, one line each, never run without a yes. Today: **the hang guard** in the test adapter (the new `TEST_TIMEOUT` and `no_paid` lines and the `124` check in `ran_ok`, from `templates/TEST-ADAPTERS.md`, merged into the repo's adapted copy; set the timeout to about twice one whole-suite run); **the line-endings rule** (Step 4 item 2) when this machine checks text files out CRLF; **the two test-plan rows** of the profile ("CI runs the whole suite", "Base green here", Step 5) for a profile that lacks them; **the parallel test proof** when the adapter is pytest and the profile's "Parallel workers" row isn't proven on this machine (`bash foreman/method/snippets/parallel_proof.sh <adapter> <cores minus 1, at most 6> <test paths>`, 20 to 30 minutes, between jobs; only on PROVED write the number into the git-ignored `foreman/.test-workers` and record the line in the profile); **Burst** only when the speed check offers it (Step 1d, the first two items), never as a feature to try; **the Superintendent**, when the upgrade brings it: one line on what a commission is (one session runs a whole board toward a goal the owner sets, merges each job, and checks in when it needs the owner) and how to start one (`/f-commission <the goal>` once a board exists; its hooks install then, so nothing is set up now).

**A newer package mid-job:** never upgrade then. The foreman's site walk runs `--check` and only reports it; the upgrade waits for the end of the job.

## Step 1c · The Deep Agents add-on (only on yes)

0. **Needs** Python 3.11 or later (deepagents requires it). On an existing install, upgrade first (Step 1b): the installer refuses an add-on while the receipt's revision is older than the package's, since the add-on's files would then look adapted at the next upgrade.
1. `node <package>/skills/f-setup/install.mjs --repo <repo> --addon deep-agents` adds `/deep`, `deepagents-ref/` and `.mcp.json` (only if the repo has none; otherwise add its `docs-langchain` entry to the existing file and show the owner the edit). The receipt's `addons:` line records it, so later upgrades include it.
2. **A new agent project** (no product code yet): offer the running skeleton too, `… --addon deep-agents --starter` (`src/agent/`, tests, `langgraph.json`, `requirements.txt`, a CI workflow, an `AGENTS.md` to fill in). It copies only missing files and is never upgraded: from here on it's product code.
3. `python deepagents-ref/scripts/setup_sources.py` fetches what the wiki cites (the `deepagents` package at the pinned version, the live docs). Needs network and pip. The lint it runs may report STALE pages or missing sources: that's drift since the wiki was last checked, not a failure; say how many, and point to `deepagents-ref/MAINTAINING.md`. Exit 1 means the package couldn't be fetched, or no docs page arrived at all: report the line it printed (pip, network, the Python version) and HALT the add-on step; pages that fail one by one are reported as drift and don't fail it.
4. The profile's framework check row: `/deep`. A Pi builder reads `.agents/skills/`: mirror `deep` there too.
5. With the skeleton: `python -m venv .venv`, then install with the venv's own Python (`.venv/Scripts/python -m pip install -r requirements.txt`; macOS/Linux `.venv/bin/python`). After Step 4, the tests through the adapter must show 6 passed; `.env` gets `OPENROUTER_API_KEY` from the owner, never from chat (they paste it into the file).

See `addons/deep-agents/README.md` in the package for what each part does.

## Step 1d · Speed: local workers first, then the Burst add-on (only when the time calls for it, only on yes)

Runs last, after Step 5's whole-suite check, because it needs a measured time. Pytest only.

1. **The check:** `python foreman/method/snippets/run_times.py scratch/f-setup --suggest --profile <the repo profile>`, plus `--service <gate name>` for each gate that needs a database or another service (the profile's "Disposable databases / services", or the tests themselves, say which). It prints nothing (under 5 minutes, already in Burst, or a recorded no): say nothing and go on.
2. **It names local workers:** they are free, so they come first. Offer the parallel proof (Step 1b item 9) and run this check again afterwards. **It says Burst won't help** (mostly database tests): pass that on, with `TEST-ADAPTERS.md`, "A throwaway database is often the slow part". **It names Burst:** ask the owner the first of two questions, in two lines: may it be installed here, to see what it would upload? That copies files into the repo and sends nothing. They asked for Burst themselves: that is this yes. Anything but a clear yes is a no, written as in 4.
3. **Look before asking.** None of this uploads anything. When the receipt's `revision:` is older than the package's, upgrade first (Step 1b: the installer refuses an add-on on an older install). Then `node <package>/skills/f-setup/install.mjs --repo <repo> --addon burst`, and `python foreman/burst/burst_snapshot.py init`, which lists what to check. Check every line of `foreman/burst/burst.json` against the CI workflow (with no CI, against this machine's own environment, which the proof compares with): the Python version, the install command, the packages, `pytest_args` (it must hold every flag the adapter's own `run_tests` adds: `init` copies them, and a run stays here while one is missing), and above all `keep_local_markers` and `keep_local_env` (the tests that need a service on this machine; a whole-suite run whose test files name such a marker stays here unless its `-m` leaves the marker out, so keep a marker only when its tests fail without the service: tests that skip without it need only their variable in `keep_local_env`). A folder `init` names as big goes in `skip` when no test reads it; a data file it names goes in `allow_data` when a test opens it (a fixture database, say). Then `python foreman/burst/burst_snapshot.py files --all` and read both lists: everything under "would be uploaded" leaves the machine, and a file a test needs that is under "stays on this machine" makes the cloud run fail. A file it lists as holding text shaped like a key: look at it (never print the text) and name it to the owner.
4. **Ask the owner again, now about the upload, in plain words,** with the time the check printed and `files`' folder summary in front of them (the full list on request): "Your suite takes <the check's time>. Burst can run it on many rented machines at once. For that, <n> files (<MB>) of this repo are uploaded to Daytona, whose docs don't say where the copy is stored. Secret files stay here, but a key typed inside a code file would go along<; these files hold text shaped like a key: …>. You need an account there and a key. A run like yours costs machine time: about $0.16 for 9,672 tests on 25 machines. A new account (the first tier) fits 5 small machines; 25 need the second tier (a linked card and a $25 top-up). Nothing else changes, and you can turn it off at any time. Yes or no, and which tier is your account on?" Anything but a clear yes is a no: write `no (<date>, "<their words>", whole suite <n> min)` in the profile's "Burst" row, delete `foreman/burst/` if it was installed only for this question (and `burst` from the receipt's `addons:` line), and go on.
5. **On yes:** `python foreman/burst/burst_snapshot.py yes "<their words>"`. The owner makes the account and the key, and puts the key in `~/.daytona_api_key` themselves: never ask for it in chat, never read or print it. `init` wrote the first tier's numbers (`"machines": 5, "workers": 2, "cpu": 2, "memory": 2, "disk": 4`); on the second tier, `25, 4, 4, 8, 10` (`addons/burst/README.md`).
6. `python -m venv .venv-burst` (Python 3.10 or later), then `<.venv-burst python> -m pip install -r foreman/burst/requirements-burst.txt`, where `<.venv-burst python>` is `.venv-burst/Scripts/python` on Windows and `.venv-burst/bin/python` elsewhere. Never add the Daytona client to the project's requirements.
7. `<.venv-burst python> foreman/burst/burst_snapshot.py build`, which uploads the repo and installs its dependencies. `READY` goes on; anything else is reported with its line, and Burst stays off.
8. Add the one line from `TEST-ADAPTERS.md`, "Burst", as the **last** line of `foreman/test-adapter.sh`.
9. **The proof**, between jobs, with no other test run going: `PROOF_DIR="$PWD/scratch/burst-proof" bash foreman/burst/prove-burst.sh foreman/test-adapter.sh <the whole-suite gate's paths>` (the outputs stay in `scratch/`). It takes one whole run here and two in the cloud, so run it in the background and wait. **PROVED:** write `1` into the git-ignored `foreman/.burst`; write the profile's "Burst" row as `` `on` · <the PROVED line> · the owner's yes, <date>: "<their words>" · <n> machines `` (it must start with `on`: the speed check reads that word); and in the "Test time" row set **Whole suite every work order** to `with Burst` when the slower cloud run is under 5 minutes. **NOT PROVED:** the switch stays off; name the tests it lists. A test that differs is a finding, never run again until it agrees.
10. For the owner's commit: `foreman/burst/` (its scripts, `README.md`, `requirements-burst.txt` and `burst.json`), `foreman/test-adapter.sh`, `.gitignore`, the receipt and the profile. When `.gitattributes` has no `*.sh text eol=lf` yet, propose it again (Step 4 item 2): Burst's two scripts break in Bash on a checkout that turns them CRLF. Another machine of the same project does 5 (the key), 6 and 9 for itself.

**Turning it off:** delete `foreman/.burst` (this machine), or the adapter's Burst line (the project); `burst_snapshot.py remove` also deletes the uploaded code, whose storage Daytona bills for as long as it exists. See `addons/burst/README.md` in the package.

## Step 2 · The repo profile

Write `foreman/REPO-PROFILE-<product>.md` from `foreman/method/templates/REPO-PROFILE.md`: every row filled, none left with a template blank. A row nothing can answer yet says `not recorded` and why.

**Find out first** (read-only):

| Row | Where to look |
|---|---|
| Method root | the installed `foreman/method/` (absolute path) |
| Records repo, single or two repos | single-repo is the default: this repo holds both, records under `foreman/`. Ask only if the product lives in another repo |
| Constitution | `AGENTS.md` or `CLAUDE.md` at the root (or `none yet`) |
| Measurement / eval harness | `package.json` scripts named `eval`/`bench`, an `evals/` or `benchmarks/` folder; else `none` |
| Target repo, remote, main branch | `git remote -v`, `git symbolic-ref refs/remotes/origin/HEAD` (fall back to `main`/`master`) |
| Worktree tool | `orca` on PATH → `orca`; else `git worktree`, root beside the repo |
| Gates and test runner | `package.json` scripts (`test`, `lint`, `typecheck`, `build`), `pyproject.toml`/`pytest.ini`/`setup.cfg`, `go.mod`, `Cargo.toml`, `Makefile` targets, CI workflow files (`.github/workflows/*`: the commands CI runs are the gates) |
| Dirty-file allowlist | after the dependency install the gates need, `git status --porcelain` in a fresh worktree: the files that show up and are never staged (an untracked lockfile, say); else `none` |
| CI runner shape | the CI workflow's `runs-on` and install steps (system packages it adds); else `not recorded` |
| Blocker fixes | the template's default: `pages` the budget page of the account that pays for the repo's Actions (`gh repo view --json owner,isInOrganization`: the personal page, or the organization's), `fallbacks` `none` |
| Standing grant (acts 8 and 9) | `none`. The setup never fills in a grant: only the owner's own typed words create it (`RULES.md`, "A standing grant for acts 8 and 9") |
| Paid keys to strip | key **names** in `.env`, `.env.example`, the code's environment reads (`process.env.X`, `os.environ["X"]`) that look like provider keys (`*_API_KEY`, `*_TOKEN`) |
| Database change paths | `migrations/`, `db/`, `alembic/`, `prisma/`, `supabase/migrations/` |
| Disposable databases | `docker-compose*.yml` services and ports |
| PR review bot | `.greptile*` config, or a Greptile comment on a recent PR (`gh pr list --state merged -L 5`, then its comments) |
| Host merge strategy | `gh repo view --json mergeCommitAllowed,squashMergeAllowed,rebaseMergeAllowed` |
| Builder delivery | `orca` on PATH and the owner's builder: Pi (`pi` on PATH) → `pane link (pi)`; Claude Code with a Claude model → `pane link (claude-code)`, then have the owner run `claude-builder.mjs --model <model>` and check it with `claude-builder.mjs --check` (READY) and trust the folder the job worktrees live in, once (`orca-pi-connect`, "A Claude Code builder"); Antigravity's CLI (`agy` on PATH) → `pane link (agy)`, then have the owner run `agy-builder.mjs --model <model>` and check it with `agy-builder.mjs --check` (READY) (`orca-pi-connect`, "An Antigravity builder"); neither → `hand-carried pointer` (the fallback; Step 0 already warned) |
| Builders | `one builder` (the delivery above) unless the owner names a second, then `standard = <delivery>`, `strong = <delivery>` and the default for autonomous runs; labels only, never a model (`METHOD.md` §2 step 3a) |
| Max work orders per job | `9` (the default) unless the owner names another |
| Cutting a plan (`/f-schedule` v2) | noise files: `CHANGELOG.md` and `README.md` where they exist, plus any docs test every job appends to (`tests/test_docs.py`); hot files: `none` until a job finds one; re-proof allowance `2` |
| Foreman launch command | the command running this session (`claude`, or `agy` with its model flag, with the flags the owner uses) |
| Runs on | `uname -s` (or the platform this session reports): Windows, macOS or Linux; on Linux with no desktop session (`$DISPLAY` and `$WAYLAND_DISPLAY` empty) and Orca running as a service (`systemctl --user is-active orca-serve`), `a Linux server through Orca (SETUP.md §8b)` |
| This machine has | what answers here, from the list in `skills/f-schedule`: `docker` when `docker info` answers, `postgres` when `psql --version` does, `gpu` when `nvidia-smi` does, the OS name, `screen` with a desktop session, `browser` when the browser tools load in this session; `not recorded` when unsure |
| Logins file | `.env` when it exists and `git check-ignore -q .env` confirms it is ignored; otherwise `environment only` |
| Burst (optional add-on) | `off`; Step 1d changes it, with the owner's words |
| Framework check | `/deep` when the add-on went in (Step 1c); otherwise `none`, or a skill the owner names that checks plans against their framework |
| Audit every | `100` merged jobs (the default) unless the owner names another |
| Threat model | `not recorded`: `/f-audit` asks the owner for it at the first audit. Never written from what the repo's own documents say |
| Audit rulings | `foreman/audits/RULINGS.md` (the default path). Don't create the file here: `/f-audit` copies `templates/AUDIT-RULINGS.md` there at the first audit, and only the owner's quoted words add a row |
| Audit tools | the commands the repo already has, each `none` if absent, never guessed: a linter and a type checker from `package.json` scripts, `pyproject.toml`, the `Makefile` or the CI workflow; a dependency audit the stack ships with (e.g. `npm audit`, `pip-audit` when installed); static analysis and a secrets scanner only when the repo or its CI already runs one |

**Then ask the owner, in one batch**, only what's left; typically: the product name (for the file name), ticket mode (`local` unless they use a tracker), board publish mode (`local` or `artifact`; `local` when the foreman runs in agy, since the artifact publish is Claude Code's), the plan check seats (suggest the pool `sol · claude · gemini-hydrogen-agy` when `agy` is on PATH, else `sol · claude · gemini-hydrogen`: each run drops the plan author's family, so two read; or leave to the first plan check), **lanes** (`🛣️ one`, the default, or `🛣️🛣️ two`: which two machines; `/f-schedule` asks again on every head either way), the three budgets (repair work orders, default 3 per task; wall time; foreman tokens), the builders' names for Step 3, and anything the reading left ambiguous (two candidate gate commands, say). Offer the found answer as the default in each question.

## Step 3 · The names files

The records never name the builders' model, vendor or tool (`RULES.md`). The names live in a git-ignored file the records push checks against (`METHOD.md` §10 step 9), where an empty or unreadable file is exit 2, never a pass.

1. Write `scratch/names-kept-out.txt` (the profile's default path): the names the owner gave, one plain name per line, no regex characters. **Never leave it empty:** if the owner names none, seed it from the builders the profile names and the builder harness the owner said they run, as `/f-signoff` does, and say so. Write `scratch/names-allowed.txt` too: contexts that contain a name by design, such as a builder tool's own folder (`.pi/`); empty is fine. Confirm `git check-ignore scratch/names-kept-out.txt` succeeds.
2. `node .claude/skills/f-signoff/names-check.mjs --self-test` must print `ok scan  ok clean  ok cli`.
3. **Start clean:** `node .claude/skills/f-signoff/names-check.mjs --names scratch/names-kept-out.txt --allow scratch/names-allowed.txt $(git ls-files <method root>) <the repo profile>` must exit 0, so that the first records push that stages one of these files doesn't stop on a hit nobody wrote in a record. Exit 2 is a broken names file (empty, or a regex line): fix it and run again. Exit 1, each hit by its kind (report the count and the kinds, never the hit lines):
   - **A package line** (in `foreman/method/`, e.g. `RULES.md`'s seat commands): the method names a tool by design. Add the whole command or phrase there (e.g. `codex exec --sandbox read-only`), never the bare name, to `scratch/names-allowed.txt`: a context is blanked out of every record the check reads, so a short one would hide a real hit; never edit the package file, which would make it adapted at every upgrade.
   - **A launch command or path in the profile** (the foreman's launch command, a delivery label such as `pane link (claude-code)`, a builder tool's folder or environment variable, a skill path): the same, an allowed context, whole.
   - **A model or vendor named in a profile row** (the builder's model written into "Builder delivery", say; that model lives in the builder's own settings file, never the profile): rewrite the row to name the role ("the builder", "the pane link"), never the model. The profile is tracked, so the names never go in it (`templates/REPO-PROFILE.md`, "Names kept out of records").
   Run again until it exits 0.
4. The profile holds only the paths, never the names.

## Step 4 · The test adapter

1. From `foreman/method/templates/TEST-ADAPTERS.md`, copy the block for the profile's runner into `foreman/test-adapter.sh`; set its paid-key list from the profile.
2. **Line endings:** `git check-attr eol -- foreman/test-adapter.sh`. If it isn't `lf` and the machine has `core.autocrlf=true`, a checkout turns the script CRLF and Bash breaks on it: propose `*.sh text eol=lf` in `.gitattributes` (for the owner's commit) and say why (`SETUP.md` §8).
   **The whole repo, the same way:** with `git config core.autocrlf` = `true` (Git for Windows sets it system-wide) and no `eol` rule for text files (`git check-attr eol -- <any tracked source file>` says `unspecified`), every text file is checked out CRLF while git stores LF, and any test that reads a file byte for byte (a script with no CR, a file's hash, a page compared with its source) fails on this machine and passes on CI. First `git ls-files --eol | grep -c 'i/crlf'`: 0 means git already stores LF, so the fix changes no file's contents. Then propose, for the owner's commit, `* text=auto eol=lf` at the top of `.gitattributes`, plus `*.bat text eol=crlf` / `*.cmd text eol=crlf` if the repo has such files, and a one-time refresh of this checkout (`git rm -r --cached -q . && git reset -q --hard`, only with a clean tree).
3. **Prove it** (the two-fixture check the template asks for): two folders holding the **same** test file, placed where the runner collects tests (jest `roots`/`testMatch` and Go packages may not look in `scratch/`), with tests A, B and C. In the base folder A and C fail; in the head folder B and C fail. Run each from its own folder under the money guard (`( cd <base> && env -u <each paid key> bash -c 'source foreman/test-adapter.sh; run_tests …' )`, the same for head), check `ran_ok` on both, then `comm -13 <(failed_ids <base output>) <(failed_ids <head output>)` must print **only B**: C proves a shared failure isn't reported, and the same file in both proves the IDs are stable. Delete the fixtures after.
4. In the profile's "Test adapter" row record the runner, the proof (command, date, the line `comm` printed), the branch-coverage command and how new tests run against the previous commit's code (defaults for each runner: `TEST-ADAPTERS.md`, "Coverage and the old-code check").
5. A runner with no block in the template: write the three functions (`run_tests`, `failed_ids`, `ran_ok`) to the same contract and prove them the same way; say so in the report.

## Step 5 · The checks

Run each, read its exit code (a crash is not a pass), and report the line:

| Check | Pass |
|---|---|
| `python .claude/skills/f-board/test_render_board.py` | `OK` |
| `node .claude/skills/f-board/progress.mjs --self-test` | `progress self-test: <n>/<n> passed`, the two numbers equal |
| `node .claude/skills/f-signoff/names-check.mjs --self-test` | `ok scan  ok clean  ok cli` |
| `node .claude/skills/f-setup/install.mjs --self-test` | every line `ok` |
| `node .claude/skills/f-setup/install.mjs --repo . --pkg <package> --dry-run` | `0 file(s) would be installed` (a file the repo deleted on purpose shows here: name it, it isn't a failure) |
| no template blank left in the profile | `grep -nF -f <(grep -o '<[^>]*>' foreman/method/templates/REPO-PROFILE.md | sort -u | grep -vxE '<(remote|main|records|product|nn)>') foreman/REPO-PROFILE-<product>.md` prints nothing (the five left out are the template's own wording, e.g. `<remote>/<main>`, not blanks) |
| the gates named in the profile run | each gate command once, under the money guard, its output saved as `scratch/f-setup/<gate name>.txt` (Step 1d reads the times of those that need a database or another service); a red gate is recorded as the repo's starting state, not a setup failure |
| the whole suite on a clean main, here and on CI | the profile's "Base green here" and "CI runs the whole suite" rows filled from what ran: here, the whole-suite gate through the adapter (`run_tests scratch/f-setup/<its name>.txt scratch/f-setup/<its name>.exit <its paths>`, which Step 1d reads), the whole-suite gate's failing tests (none: `yes`); on CI, `gh run list --branch <main> --limit 1` and whether its workflow runs every test. Tests red here and green on CI are a red baseline: name them and propose a sweep job for the board (`foreman/method/Foreman-Playbook.md`, "A red baseline") |

## Step 6 · Report

- What was installed or upgraded (counts, and any adapted files merged or left).
- The profile path and the rows marked `not recorded`.
- The Superintendent bot, where there is one: updated, up to date, or what it still waits for. If it stopped for the update, tell the owner to type `go on` in its chat.
- The speed check's line, if it printed one, and what the owner answered (Step 1d).
- The optional add-ons and what each still needs (`SETUP.md` §1: voice, `f-comply`), and every `REQUIRED BUT MISSING` line from Step 0 again.
- **For the owner's commit,** after an install: the exact paths setup created or changed (never `scratch/`). Setup doesn't commit those. After an upgrade: its commit (Step 1b item 8), and whether it is on main.
- **Next:** the first job (`SETUP.md` §7): `/f-sketch` for an idea, `/f-schedule` for a big plan, or the first-job opener.
- **Three ways to work**, one line each, so the owner knows the choice is there: job by job with you (the opener); unattended (an autonomous run for one job, a night shift for a list); or a **commission**, where one Superintendent runs a whole board toward a goal you set, merges each job, and checks in when it needs you (`/f-commission <the goal>` once a board exists; `Superintendent-Playbook.md`).

Then the terminal line: `F-SETUP: READY foreman/REPO-PROFILE-<product>.md`.
