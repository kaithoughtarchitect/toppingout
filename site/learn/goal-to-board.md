---
title: From goal to board
line: How an idea turns into a plan, and the plan into jobs.
lede: You name one outcome. It is planned once, read by strangers, and cut into jobs small enough to finish.
find: idea, plan, blueprint, survey, ticket, backlog, sketch, head, split, cut
sign: green | Site record | Drawings first. The digger waits.
---

With the bot you type none of the commands on this page. You say what you want in its chat, and for anything bigger than one **pull request**, one change that is reviewed and merged in one go, it goes through these four steps, asking as it goes. This is what happens behind your one sentence.

Something small gets a board with one job. That job is planned, and its plan is read, when it runs.

<!-- part: plan-steps -->

## Settle what is still open

`/f-survey` finds the holes in the idea. A hole left open is filled by the builder, with a guess.

It looks up the facts itself, in your project. What it asks you is only what you alone can decide, each with a suggested answer. At the end there's a short brief, and no open question in it.

Not ready to decide anything? `/f-sketch` keeps the idea for later.

## Write the plan

`/f-blueprint` writes the whole plan before any code. It names one outcome, called the **head**, and the test that says it has been reached. Every decision is made here: what is in, what is out, and how each requirement will be proved.

## Have strangers read it

`/f-plancheck` gives the plan to models from other companies. They haven't seen your chat, so they can't fill a gap from memory. They look for what would go wrong if somebody built exactly this.

In a trial with a made-up bookshop, that read found a refund that could be paid twice and a list of orders without a password. There was no code yet, so putting it right took a few lines of text.

> [!NOTE]
> A plan is normally read once. A reader that's asked again finds something more, and every round pulls the plan further from what you decided. Only when a finding changes the design itself is it read a second time, and only if you say so.

## Cut it into jobs

`/f-schedule` cuts the plan into jobs. A job that builds something is one branch and one pull request. You see the cut before anything is written.

| The rule | Why |
|---|---|
| Every requirement belongs to a job, word for word | Nothing gets lost, and nothing gets softer on the way |
| A decision only you can make is a job of its own | It waits where you can see it, and doesn't hold up the rest. Your answer finishes it: there's nothing to build or to merge |
| A job says what it needs from others, and starts only when that is merged | Nobody builds on something that isn't there yet |

Small jobs also fail small. One early job stopped with three parts ready to build, stuck behind two open questions. As jobs of their own, those three would have gone ahead.

## Read the board

The board is a page that opens in your browser. The jobs run toward the head like bones toward the head of a fish.

| On the board | It means |
|---|---|
| **Merged** | Built, checked and on `main`, with its record |
| **Now** | Being built. The bar counts the steps that have left proof, not what the agent thinks |
| **Next** | The one that comes after |
| **Ready** or **blocked** | Everything it needs is merged, or it waits for another job |
| **Needs a decision** | It waits for you |

A job has two numbers. Its number on the board starts again with every board. Its J-number, such as J12, is its name for good, and it's on the branch, the pull request and the record.

[A whole board, live](../superintendent/while-it-runs.md#the-board-page), is on the page about what the bot does while it runs.

## The day it tops out

<!-- part: topped-out -->

When every job is merged or settled, the board can top out. You get a report on what was built, what was learned and what was left, with three to five ideas for the next head. Which one comes next is always yours to say.

When you run the jobs one by one, the last job does this by itself. After a go for the whole board it waits for you: [say "top it out"](commission.md#how-it-ends).

## In one line

**It stops the builder from guessing what you meant.**
