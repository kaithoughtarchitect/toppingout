# Night shift

A few jobs in a row while you sleep, without a commission. One line before bed, a report in the morning.

- 22:00 · Before bed The line you typed
- It runs inside Orca: on your computer, or on a server of your own , so your computer can sleep too.
- > /goal night shift: jobs 11, 12, 13 , until done or stopped jobs 11, 12, 13
- Your yes, for these jobs and nothing else. Or let it pick: 3 jobs, auto-pick .
- until done or stopped
- Done means every job merged. Any stop in a job ends the shift.
- 07:00 · The morning report foreman/handovers/NIGHT-SHIFT-<date>.md
- 3 jobs merged. The list is done.
- An example morning, from a made-up project, laid out for reading. The record quotes your line, then lists every job.
- Job PR / merge Spend Owed to you Result
- J11 J11 · board 11: sign-in with a magic link every ledger row PASS Greptile 5/5 merged 00:30
- Spend
- 0 USD Owed to you
- Nothing Merged
- J12 J12 · board 12: magic-link emails, retried and logged every ledger row PASS Greptile 5/5 merged 03:20
- Spend
- 0 USD Owed to you
- Nothing Merged
- J13 J13 · board 13: sessions that expire and renew every ledger row PASS Greptile 5/5 merged 05:50
- Spend
- 0 USD Owed to you
- 1 call ↓ Merged
- 🚧 Your call J13 picked one default without you Sessions renew for 14 days. A cold second opinion from the other model family agreed, and the pick stays inside the board's entry.
- Marked decided under the autonomous run, second opinion agreed
- ★ Keep it
- Reverse it in a later job
- Next What runs next is always your pick.
- Night shift rules All workers · every night
- What ends the shift
- Any of these. It says why in one line, and waits for you.
- A security finding, or a critical one left unresolved
- The same failure still red after two repair rounds
- Greptile under 5/5 after three rounds
- A walkthrough failure it can't repair
- A question the cold second opinion doesn't settle
- The merge not matching what was reviewed
- Spend reaching the cap you named
- A job past 16 hours, or one idle for 90 minutes
- An answer beyond the board’s entry, with no option inside it
- Main’s CI red after a merge
- A next job that isn’t the next one on your list
- Your line never covers
- These stay yours, whatever the goal says.
- A force push
- A fourth Greptile round
- Spend over the cap
- A message to a stakeholder, or a ticket-tracker change
- A file outside the ticket, or a migration, without your standing grant
- A payment method, a plan or a credential
- A change that makes a check easier to pass
- Adding or removing jobs on the board
- Done means merged, never "done" in the chat.
- A usage limit pauses the shift, if it resets within six hours.
- The board tops out: the shift ends, and the next head is your pick.

## Night shift or commission?

With the [Superintendent bot](https://toppingout.dev/superintendent/set-up-the-bot.html) you seldom need a night shift. It's for a few jobs that you have already picked.

| | Night shift | Commission |
|---|---|---|
| It works on | the jobs you name | a goal, and the jobs that get there |
| Each job | gets a session of its own | runs in the same chat |
| It changes the list | It keeps your order. A job that turns out too big is cut in two, and each half counts as a job | It may add, split and reorder jobs, within limits |
| When something needs you | the shift ends | it asks, and goes on with other work |

## Before the first one

- Run [one job by hand](https://toppingout.dev/guides/one-job-by-hand.html) first. Then you know what a job on your project looks like.
- It needs Orca, and your computer has to stay awake. [On a server](https://toppingout.dev/guides/on-a-server.html) it doesn't.
- The first job has to be prepared. Each job ends by writing the opener for the next one: look at the newest `OPENER-JOB-<N>.txt` in `foreman/handovers/`. Its first line names a board number, and your list has to begin with that one. For another, ask the last foreman to write its opener.
- Let your coding agent run `git push`, `gh pr create` and `gh pr merge` without asking. Otherwise it waits for a click until the morning.

## Start it

### Open a fresh session in Orca

In your project's folder. Has a job just ended? Then answer **C** when it asks how the next one should run, and it opens the shift for you.

### Type one line

```text Before bed
/goal night shift: jobs 11, 12, 13, until done or stopped
```

The numbers are the ones on the board, and the first is the one with the opener. You can say more in the same line:

| Add or change | It means |
|---|---|
| `3 jobs, auto-pick` in place of the numbers | Each job picks the next one |
| `, spend up to 5 USD` | Extra calls may cost that much, and so may clearing the way: topping up a key it already uses, or raising your GitHub Actions budget. If a budget is still raised in the morning, the report says so. Without this, nothing is spent. A builder that you pay by use isn't in it |
| `12 (master builder)` | One strong model plans and builds that job |

### Wait until it has begun

First it looks whether the night can work: your accounts, the minutes left for the checks on GitHub, the logins the jobs need. If something is missing it tells you in one line, and waits a quarter of an hour for you.

### Read the report in the morning

It's in your project, at `foreman/handovers/NIGHT-SHIFT-<date>.md`: how many jobs were merged, why the shift ended, and what is owed to you.
