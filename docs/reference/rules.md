# Rules

What always needs your word, what one go covers, and what a script holds when an agent forgets.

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

Working on one job at a time, each of these asks you, every time. A **go** is your yes to a whole [board](https://toppingout.dev/learn/commission.html), and it changes the first four.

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

- Enforced, or only instructed from the README
- Most of the method is instructions the agents follow; a few checks are scripts that refuse.
- 7 backed by a script 2 site rules
- 7 Backed by a script 7 of 9
- A script does some or all of the checking. Five of them cover only part, or only when used.
- Enforced Nothing new starts until a closed job's end game is done A script the skills run
- Script endgame.mjs
- How it holds A script the skills run. endgame.mjs keeps a lock file (one per lane with two lanes); the planning skills and work order 1 run its check and stop while it exists.
- What it doesn’t stop An agent that skips the check call isn't stopped.
- Enforced Under a commission, your go for a whole board, each order to the builder follows a fresh read of the job record and the charter A hook
- In hooks/
- How it holds A hook. In Claude Code, Codex or agy ( skills/f-commission/hooks/ ), installed with the charter; the audit at each job close counts any send it didn't check.
- What it doesn’t stop A hook that crashed, timed out or was never trusted lets the send through (the audit reports it); a read proves the text entered the session, not that it was weighed.
- In part A voice message never stands in for your word A script in the voice add-on, plus instruction
- Script brain.ts
- How it holds A script in the voice add-on, plus instruction. Topping Out Gaffer refuses to send a message that is only a gated act ("merge", "push", "open the PR", "greploop") and marks every message it sends [voice] ( addons/gaffer/brain.ts ); RULES.md says a [voice] message is never the owner's word.
- What it doesn’t stop The refusal covers only a message that is the gated act alone; any other [voice] message reaches the session, where only the instruction stops it.
- In part What merged is what was reviewed A check the foreman runs
- Script endgame.mjs verify-merge
- How it holds A check the foreman runs. The merged commit's tree must equal the reviewed and tested tree ( METHOD.md §10 step 3), and skills/f-signoff/endgame.mjs verify-merge refuses a close whose merge isn't on the main branch.
- What it doesn’t stop With one lane the tree comparison is not scripted (in lane mode snippets/land_tested.sh refuses to push a merge whose product files differ from the tested ones, and its verify checks the landed merge), and verify-merge checks only that the merge commit is on main (and runs because /f-signoff calls it); an edit after the final re-run invalidates the acceptance and is caught only if the foreman re-runs, as the rules require.
- In part The builder's model and tool stay out of the records A script the foreman runs
- Script names-check.mjs
- How it holds A script the foreman runs. skills/f-signoff/names-check.mjs checks every staged record at the records push and exits non-zero on a hit.
- What it doesn’t stop It runs only when the foreman calls it at the records push; it checks only the names in your names file, and skips allowed contexts and rendered board pages.
- When used The review is independent A script, when used
- Script cross-review-dispatch.mjs
- How it holds A script, when used. scripts/cross-review-dispatch.mjs seats the reviewer on another vendor's CLI, in a separate process, from a brief ( /pack-review ).
- What it doesn’t stop The foreman (or the master builder) writes the brief, so it chooses what the reviewer is pointed at and told (the reviewer can also read the checkout, read-only); seats exist only for Claude, codex and Gemini hosts; this is separation, not adversarial isolation.
- When used With the optional bot, no push, merge or release goes out that the grant doesn't cover, no merge before the job's reviews are done, and no next job before the last one is closed A hook, when used
- Script guard.mjs
- How it holds A hook, when used. The bot's guard ( addons/superintendent-bot/engine/guard.mjs ) compares each one with the grant, the charter, the repository and what still waits for the owner. For a merge it also reads the job's papers: the plan check, gate 2, both inspections, the acceptance ledger and Greptile. It holds the pushes and the merge of the next job while the last one is merged and not signed off, or its end game is open. It refuses the rest.
- What it doesn’t stop It sees that a review's paper says pass for this code, not whether the review was any good. A step you agreed to leave out isn't asked for. For a merge you kept for yourself, it sees that you have answered, not what you said. A merge inside a script file isn't seen, and the release and deploy commands are a list of the common ones.
- 2 Site rule 2 of 9
- The agents follow it. No script in the package holds it.
- Instruction Gated acts (push, merge, messages) wait for your word Written in RULES.md
- How it holds Instruction ( RULES.md ), plus your coding tool's own permission prompts. Without the optional bot, no hook blocks a gated act.
- What it doesn’t stop An agent with push rights and pre-allowed commands can push; without the bot nothing in the package blocks it technically. SETUP.md §5 suggests a hook for migrations only, and SETUP.md §7 asks you to pre-allow git push , gh pr create and gh pr merge for an autonomous run.
- Instruction The whole ask is done Instruction plus a record
- Skill /f-signoff
- How it holds Instruction plus a record. The acceptance ledger lists every requirement and check with its evidence, and /f-signoff refuses unless every requirement and verification point is PASS. A page check or an exam the project has no tool for may stand as owed. A change to the ask is recorded in the owner's own words ( METHOD.md §2).
- What it doesn’t stop The ledger is written and checked by agents; a wrong PASS is caught only by the reviews or by you.
- Open a row for how it holds, and what it doesn’t stop. The table in the README ↗

> [!NOTE]
> The guard comes only with the [Orca bot](https://toppingout.dev/superintendent/set-up-the-bot.html). It knows what your go covers, what still waits for you, and which reviews a job still owes. It can't tell whether a review was any good: that stays the Superintendent's to check before it merges.

The rules in full, with every exception, are in [RULES.md](https://github.com/kaithoughtarchitect/toppingout/blob/main/RULES.md).
