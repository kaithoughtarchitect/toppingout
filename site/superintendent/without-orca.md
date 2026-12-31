---
title: Without Orca
lede: The Superintendent also runs in an ordinary session of Claude Code, Codex or agy. What the bot does by itself, you do by hand.
find: goal, grant line, f-commission, terminal, commission, no bot, survey, blueprint, plancheck, schedule, four commands
sign: green | Site access | No crane today. Bring gloves.
---

It's the same Superintendent, with the same jobs and the same checks. What changes is how much of it needs you.

| You have | How it goes |
|---|---|
| **Orca, but you don't want a bot** | Start the session in a terminal in Orca. It opens the builder beside itself and sends it the orders |
| **No Orca at all** | You carry the orders. For each one it gives you a line to paste into the builder's session, and you tell it when the builder is done |

<!-- steps -->

### Put Topping Out in your project

As in [step 1 of your first board](../start/first-board.md#put-topping-out-in-your-project). Commit and push the files it adds.

### Make a board

Type these one after the other in your coding agent, in your project's folder:

| Type | What happens |
|---|---|
| `/f-survey` and your idea | It asks about everything that is still open |
| `/f-blueprint` | It writes the plan |
| `/f-plancheck` | Models from other companies look for holes in it |
| `/f-schedule` | It cuts the plan into jobs and shows you the cut. Say go, and it writes the board |

[Lesson 3](../learn/goal-to-board.md) goes through the four.

### Write the charter

```text In your coding agent
/f-commission A customer can find a book, pay for it and get a refund
```

It reads your board, asks at most four questions, writes the [charter](../learn/commission.md) and commits it. It also puts its hooks in your project. In Codex, open `/hooks` once and trust them: until then Codex skips them, without saying so.

### Paste the line it gives you

```text That line is your go
/goal commission: foreman/commissions/<name>/COMMISSION-CHARTER-<name>.md @ <commit>, until done or stopped
```

Paste it as a message of its own, exactly as it was printed. The commit in it pins the charter to the version you read.

### Leave the session open

`/goal` keeps it going while the program is open. Have a look now and then: a question waits in the session, and nothing tells you about it.

<!-- /steps -->

## What you do without the bot

| | With the bot | Without it |
|---|---|---|
| Start | You type go | You paste the line |
| Making the board | It does it in the chat | You type four commands |
| Orders to the builder | It sends them | In Orca it sends them. Without Orca you paste a line for each |
| It stops with work left | A timer wakes it | You notice, and write to it |
| It needs you | It shows in Orca | You see it when you look |
| A merge your go doesn't cover | A hook refuses it | Its instructions forbid it |
| Its chat was squeezed | Hooks put your go, the last line of work and the next step back | Hooks put your go and the last line of work back. Your project's rules stay in front of it either way |
| Your plan is used up | It waits, or you switch the chat | It waits. A new session in another program takes the same line |

Everything else is the same: the jobs, the checks, the records, and what stays yours. A [night shift](../guides/night-shift.md) needs Orca too.

## Move it into the bot later

[Set up the bot](set-up-the-bot.md), stop this session at a clean point, then ask for the commission in the bot's chat and say go. [Charter and go](charter-and-go.md#bring-in-one-that-runs-somewhere-else) has the order of it.
