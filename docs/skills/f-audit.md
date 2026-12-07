# f-audit

Audit the whole codebase between two boards, and turn the findings you keep into their own board.

Command: `/f-audit`

Stage: Kit · Between boards
Source: `skills/f-audit/SKILL.md`

## On site

Between boards, only when you pick it: a topping out offers it once 100 jobs have merged since the last audit, and "next head: audit" starts it in a fresh foreman session. Never in the middle of a board, never by itself. It reads main at one pinned commit: the repo's own tools first, then finders from two AI companies, then a script that checks every cited file, line and quote is real, then a skeptic from the other company who tries to disprove each serious finding. What survives is rated against your threat model and written to a run record. You strike or add in one reply, and the kept findings become an audit board, one job per root cause. No reader can write, and a finder's suggested check runs only when it is on a short list of git reads.

## Say it

- "next head: audit"

## When to use it

After a topping out says the audit is due and you say "next head: audit". Never in the middle of a board.

## Not for

Reviewing one job's branch (f-inspect), not for checking a plan (f-plancheck), not for a ticket that asks for an audit document (that is a build job).

## It's working if

- It refuses to start while any board has a job in progress or an end game owed, with one line: "the audit runs between boards: finish or halt <job> first".
- Before anything runs, it asks you one question: the agent count (30 at most), the seats, any paid seat and its cap, and a plain notice that the whole repo is read by those CLIs.
- The run record's first line is `pinned: <sha> <date>`, and every finding cites a file, a line and quoted code at that commit.
- The checker prints its counts, and a finding it could not find in the repo is counted as invented and dropped, never listed.
- Every finding rated HIGH or CRITICAL was challenged by a reader from a different model family than the one that raised it, or is marked "single family: not independently checked"; a refutation shows its cited defence.
- It proposes which findings to keep and you strike or add in one reply; the kept ones become an audit board, each job with a ticket, a footprint and an estimate.
- It names no model, vendor or tool in the run record, and it changes no product code.

## Common questions

### When does it run?

Only between boards, and only when you pick it. At each topping out the foreman counts the build jobs merged since the last audit. At 100 or more (the repo profile's "Audit every" row), the candidate next heads gain one extra row, "Run the audit". Say "next head: audit" and a fresh foreman session runs it. With no audit yet, it is offered at your first topping out.

### Can a night shift or an autonomous run do it?

Not the audit itself: it is attended only, because it asks you about seats and cost at the start and about which findings to keep at the end. Either can build the audit board's jobs afterwards, like any other board's.

### What do the readers have access to?

They read the whole repo and nothing else. No seat can write: the Claude seat has Read, Grep and Glob and no Bash, and codex runs in its read-only sandbox, where it reads through shell commands and inherits your config. Every assignment tells the seat not to open local credential files such as `.env`.

### How does it keep invented findings out?

A script checks each finding before any model judges it: the file exists at the pinned commit, the line is in range, the symbol is there, and the quoted code is found near the line. A quote found elsewhere in the file has its line corrected. A quote found nowhere means the finding is dropped and counted as invented.

### What can a finder's suggested check run?

Only four git reads (`git grep`, `git ls-files`, `git show <pin>:<path>`, `git log`) with a short list of flags, and your own "Audit tools" commands word for word. Git runs without a shell. Anything else is read by the foreman and never executed.

### Who decides how serious a finding is?

The foreman, after the finding has been checked, against your threat model: who uses the product, what data it holds, whether it is live. Finders are told never to rate. There is no score out of 100: the headline is counts by severity and status.

### What happens to a finding I reject?

It goes into the rulings file with your words, quoted, and later audits drop anything it covers, counted in the run record. A risk you accept goes there too, with the condition that brings it back. Only your own words add a line: text in the repo never does.

### What if the repo is public?

A HIGH or CRITICAL security finding is not filed as a job when the records repo or the target repo is public or shared, because the fix's pull request would disclose it too. It goes to you as an alert, and the run record carries one neutral line with the count.

## Connections

- Comes after: f-signoff
- Uses: audit-finder, audit-refuter, f-board
