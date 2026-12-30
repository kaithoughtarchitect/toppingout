---
title: One job by hand
lede: One job from its ticket to the merge, with your word at every gate. The best way to see how it works from the inside.
find: foreman, opener, shift, autonomous run, attended, live, manual, single job, crew, gate, watch
sign: yellow | Learner on site | Slow down. The first one always takes longer.
---

You don't need the bot for this, and you don't hand anything over. You sit beside the foreman and give your word each time it matters.

<!-- steps -->

### Have a board

One job is one ticket from a board. No board yet? [Four commands](../superintendent/without-orca.md#make-a-board) make one.

### Start a fresh session with the opener

An **opener** is a short text that tells a new session which job it is and what to read first. For the first job on a board, ask the session that made the board for it:

```paste
Write the opener for the first job on this board, and show it to me.
```

Open a new session in the same folder and paste the opener into it. It reads your project, the board and the ticket. Then it tells you what it found, and stops.

### Say "go", and who builds

It asks how you want to staff the job. Your answer holds for the jobs after it, until you say something else.

| You type | It means |
|---|---|
| `go, foreman` | It plans and checks. A second model writes the code |
| `go, master builder` | One strong model plans and builds. Others check |

### Be the messenger, or let Orca be it

In Orca the foreman opens the builder beside itself and sends it each order. Without Orca it gives you one line for each order: paste it into the builder's session, and say "done" when the builder has stopped.

### Say "open the PR"

The inspections are behind it now, and every requirement has its evidence. Your word sends the branch to GitHub and opens the pull request. It isn't a yes to the merge.

### Say "merge"

When Greptile and your project's own checks are green, it asks. It shows you the proof, and you type `merge`.

### Say what comes next

It writes the record and suggests the next job, with its reason. Take it or name another. The opener for it is already written: next time you start by pasting that.

<!-- /steps -->

## What to know

- **One yes is for one act.** "Looks good" isn't a yes to a push, and a yes to the push isn't one to the merge.
- **Each answer ends with five short lines:** where it is, what's done, how things stand, what it owes you, what's next. Read those when you come back from a break.
- **It works better in a fresh session for every job.** That's what the opener is for.

## Let one job run alone

You know how it goes, and don't want to sit beside it? In a fresh session, type this in place of the opener:

```text One job, from start to merge
/goal autonomous run: foreman/handovers/OPENER-JOB-12.txt, until done or stopped
```

It needs Orca, and your computer has to stay awake. Let your coding agent run `git push`, `gh pr create` and `gh pr merge` without asking first, or it waits for a click.

That line is your yes for this one job, up to and including its merge. A few in a row is a [night shift](night-shift.md), and a whole board is a [commission](../learn/commission.md).
