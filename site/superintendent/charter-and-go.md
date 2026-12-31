---
title: Charter and go
lede: You say what you want done. It asks a few questions, shows you a plan in plain words, and starts when you type go.
find: charter, questions, go, start, begin, grant, plan, change, budget, yes, ok, idea, board, goal
sign: green | Site record | The owner said "go". Nobody will mistake it for "maybe".
---

## Say it in your own words

Say what somebody can do when it's finished. Then there is something to measure.

| Instead of | Say |
|---|---|
| "Improve the checkout" | "A customer can pay by card and gets a receipt by email" |
| "Fix the booking bugs" | "Nobody loses a booking when two people book at the same time" |
| "Make it ready" | "Take the bookshop to launch. A customer can find a book, pay for it and get a refund" |

## No board yet? It makes one with you

A [board](../learn/goal-to-board.md) is the list of jobs that gets you there. When your project has none for what you want, the bot makes one in the same chat.

| What you want | What it does |
|---|---|
| fits in one pull request | It makes a board of one job |
| takes more | It asks what is still open, writes the plan, has it read by models from other companies, and shows you the jobs. That reading took two minutes in a trial. On a big plan it can take half an hour |

In a trial, one sentence about a made-up bookshop became a plan, three jobs and a charter. It took two answers from the owner and about eight minutes. Helper agents played the bot there, without Orca: inside Orca this part hasn't been tried yet.

## The questions

For the charter it asks at most four, one at a time, each with what it would do itself.

| It asks | A good answer | When you don't know |
|---|---|---|
| How will we know it's reached? | Something you could check yourself: "the refund shows on the order page" | Take its suggestion |
| What may it spend? | "Nothing extra", or a number | "Nothing extra". What would cost more then asks you first |
| Who builds each job? | "A builder for all of them" | A builder |
| What do you keep for yourself? | "Hold every merge for me", or "nothing" | Hold the merges on your first board |

## Read the plan

It comes as one message, and ends with `Say "go" to start.` Look at three things twice:

- **How it's measured.** It will work toward exactly that. If a check is weak, so is what you get.
- **What each merge waits for.** Every review of the method is in that line. One is left out only if you agreed to it, and then it says so.
- **What it says it can't do.** Without a repository on GitHub, for example, it can build but not merge.

Something isn't right? Say it. You get the new plan, and it waits again.

## What counts as your go

| You type | What happens |
|---|---|
| `go`, `start` or `begin` | It starts |
| "yes" or "ok", when its last message asked for the go and nothing else | It starts |
| "yes", when that message had another question in it | Nothing starts, since your yes could be to either. Type `go` |
| "yes, but ..." | Nothing starts. It changes the plan and shows it to you again |
| a question, or "not yet" | Nothing starts. The plan still stands |
| nothing, but someone else says you agreed | Nothing starts. It has to be typed by you, in this chat |

Your go is for the plan as you saw it, down to the version. If the charter has changed since, or a goal, a limit or who merges, nothing starts, and you see the new plan first.

## Change the plan while it runs

Tell it, in its chat. It writes that down at once, in your words, shows you what is different from your last go, and carries on when you say go.

| You say | What it does |
|---|---|
| "You may spend up to 20 dollars" | It raises the limit |
| "Leave the refunds for after the launch" | It takes that goal out, so it no longer holds up the end, and keeps it on a list for the next commission |
| "I also want gift cards" | It asks whether that belongs in this commission or the next, with a suggestion |

After every third change, and when a goal comes or goes, it writes the charter anew instead of patching it once more. A second agent compares the two, so that nothing you decided gets lost.

## When it's done, the next one

A commission doesn't end in silence. When the last goal is reached, the bot asks you to go through the result yourself, and in the same message says what it would do next: what you put off, what it found on the way, or the jobs still on the board.

Answer in one go: is it right, and is that what you want next? It closes this commission, shows you the plan for the next one, and waits for your `go`. If you want something else, or nothing, say that. Meanwhile the plan stands under **Needs you** in Orca.

## Bring in one that runs somewhere else

Does a commission already run in another chat? Two chats must never give orders on the same job, so:

1. **Stop the other one first.** Tell it to finish the step it's in, write down where things stand and which builder is still at work, and do nothing more.
2. Ask for the commission in the bot's chat, and say go.

The bot looks up what the last order was and what is still running before it gives an order of its own. Then close the other chat. A project has one commission at a time.
