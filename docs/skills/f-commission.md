# f-commission

Start a commission: one Superintendent runs the rest of a board toward a goal you set.

## What it does

Between jobs, when a board has two or more jobs toward one outcome you can measure: f-signoff's card offers it as option D, and f-schedule names it once a board is cut. It drafts the charter from your records, asks you at most four questions, commits it, installs the Superintendent's hooks for the tool you use, and prints one grant line. Nothing starts until you paste it. The Superintendent then runs each job as its foreman, merges it, and checks in when it needs you. The role: Superintendent-Playbook.md.

## When to reach for it

When you want one session to run the rest of a board toward one goal, merging each job, and to hear from it only at check-ins. Not for: Running the commission (that is the Superintendent, from the grant), a single job (the opener), or a board (f-schedule).

## It's working if

- It reads your records before it asks you anything, and asks at most four questions, each with its recommendation and the evidence behind it.
- Every field of the charter that states a decision quotes your own words.
- It commits the charter, then asks for your yes: a typed `go` in the Superintendent bot's chat, or a grant line to paste in any other session. It never gives that yes itself.
- Outside the bot, it installs the hooks for the tool the Superintendent will run in, and for Codex tells you to trust them with `/hooks`.
- Nothing starts before your yes.

## Common questions

### What is a commission?

A written charter you approve, for one goal across a board's jobs. One session, the Superintendent, then runs each job as its foreman, by the method in full: the site walk, the plan check, the builder, both inspections, Greptile and the ledger. It merges each job itself once every gate and review has passed, adds or splits jobs within the charter's guards, and checks in with one card when it needs you. You keep the final walk through the goal on the real product.

### How do I start one?

Once the board exists, tell the Superintendent bot what you want done, read the plan it shows you and type `go`. Without the bot, type `/f-commission <the goal, in one sentence>` in a foreman session, answer its questions, read the summary, and paste the grant line it prints: `/goal commission: <charter> @ <commit>, until done or stopped`. The job-close card offers it as option D.

### What does the grant cover, and what never?

Starting each next job, the go, the survey's starred answers, the PR, Greptile rounds 1 to 3, the walkthrough within the spend cap, each merge and the records pushes. Never a force push, a fourth Greptile round, removing or merging jobs, topping out the board, spend over either budget, any change to the charter, a production deploy or real customer data. `RULES.md`, "A commission", has the full table; the charter can only narrow it.

### When does it stop and ask me?

On a product decision, a security-class finding, a finding it would defer to a later job (that job is held before its merge), half of either budget spent and each further quarter, no measured progress on a goal after the number of jobs the charter sets, the board grown past the charter's number, and every stop an autonomous run has. While it waits, it carries on with work that doesn't depend on your answer.

### What keeps one long session from drifting?

Hooks for Claude Code, Codex and agy log every message you send, put the recovery back after each compaction without you pasting anything, and refuse each order to the builder until the job record and the charter were read again. Each was tried on real sessions in a scratch repo; the hooks' README lists what was proved and what wasn't. After every compaction the recovery checks the charter against its commit and cross-checks your words.

### How do I see how it is going?

The board page shows the commission while it holds the board: who runs it and since when, each goal from its start to its target, what needs you, and the budgets. Ask the Superintendent any time; it answers from the records.

### Can I change the charter later?

Yes, for a raised budget, a changed goal or trigger, or an act you want back. Tell the bot, and it shows you what is different and waits for your `go`. Without the bot, `/f-commission --amend <slug>` takes your change in your words, commits it, records it, and prints a new grant line. The commission waits until you paste it; the board page shows it ready to paste.

### Is it ready to rely on?

It is marked experimental. The method under it is the one every job already runs. What it adds: one session across many jobs, the Superintendent merging each job itself, the charter and its check-in triggers, and adding or splitting jobs on its own. `Superintendent-Playbook.md` says what hasn't been practised yet.

## Where it fits

- Comes after: f-schedule, f-signoff
- Uses: f-board
