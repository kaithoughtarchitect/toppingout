---
title: Problems
lede: What you see, why, and what to do.
find: error, stuck, help, broken, fix, trouble, not working, refused, quiet, hooks, codex, fails, troubleshooting
sign: red | Mind the gap | It was working a minute ago.
---

Start with this, in your project's folder. Most answers are in it:

```sh
node scratch/topping-out-package/addons/superintendent-bot/setup/setup.mjs status
```

## While it works

### It has gone quiet

| `status` says | What it means |
|---|---|
| `last check` a few minutes ago, with work going on | It's building or testing. Leave it |
| something under `for you` | It asked you something. The question is in its chat |
| `hold: on` | You, or someone, held the timer. `resume` lets it go again |
| a plan that is used up | It goes on after the reset. Or [switch it](switch-program.md) |
| no `last check` for more than half an hour | Orca is closed, or the timer is off or failing. Open Orca and find the bot's timer in its automations: switch it on if it's off, and look at its last runs for an error. If it isn't there, run the install line again |

If you pressed Stop, it waits until you write to it.

### The guard refused something

The reason stands in its chat, and most of the time it puts it right by itself. When it can't, the reason is usually one of these:

- the charter was changed after your go: read the new plan and say go
- the job is held for you: answer the question
- a step of the job is missing, a review for example: it does that step now. To leave a step out for good, tell it: that goes into the charter, and takes a new go
- the job before it is merged but not closed: it finishes that one first, which takes the report, the next ticket and the research for it
- the pull request is in another repository than the one the bot was set up for

You can always merge a pull request yourself, on GitHub.

### It wants a go I already gave

Your go is for the plan as you saw it. If the plan has changed since, it needs a new one. A go also doesn't count when it answered another question, or was typed in another chat. And a plain "yes" isn't enough when its last message asked you two things.

### It asks for the same thing again

Then your answer didn't reach it as your word. It has to be typed in its chat: an answer on the item in Orca doesn't count.

### It won't run /f-setup

That's on purpose: an update changes its own instructions and its guard. Open a normal session in your project's folder and type `/f-setup` there. That [updates the bot too](set-up-the-bot.md#update-it).

### It says that its hooks don't run here

After a switch to GPT, or after an update that changed a hook. Run `approve --apply`, as in [Switch to GPT or Gemini](switch-program.md). Until then it does no work, and that's on purpose: without its hooks there's no guard.

## Before it starts

### Nothing happens after my go

Its answer says why. Often it is one of these: another commission is still open in this project, the charter isn't committed yet, or a limit on the money was never set.

### It can't merge

| Missing | What to do |
|---|---|
| A repository on GitHub | Create one and push your project. Then run the install line again: the bot notes the repository when it is set up |
| `gh`, signed in | `gh auth login` |
| Codex, signed in | Install it and sign in. Nothing is merged without the inspection by another company |

### Setup says that Orca has no bot by that name

Make it in Orca first, as in [Set up the bot](set-up-the-bot.md). If it has another name, add `--bot` and that name.

### Setup finds no orca command

Switch it on in Orca's settings: search them for "Orca CLI". Then open a new terminal, and run the line again.

### Setup says that my project has no Topping Out

You are in another folder, or step 1 was left out. Go to your project's folder and run [step 1](../start/first-board.md#put-topping-out-in-your-project).

## Still stuck?

Its log is in the bot's folder, `~/.orca/bots/<bot>/crew/log/`: when it was woken, and what was allowed or refused, each with the reason. Give that to your coding agent and ask. Or [open an issue on GitHub](https://github.com/kaithoughtarchitect/toppingout/issues): say what you saw and what `status` shows, and leave out anything private.
