---
title: Switch to GPT or Gemini
lede: For when your Claude plan is used up, or whenever you like. The chat, the timer and the commission stay.
find: codex, gpt, gemini, antigravity, agy, limit, quota, model, usage, change agent
sign: yellow | Change of shift | Same hat, same plan, other head.
---

<!-- steps -->

### Once, before the first switch to GPT

```sh
node scratch/topping-out-package/addons/superintendent-bot/setup/setup.mjs approve --apply
```

GPT runs in Codex, and Codex skips a folder's hooks until you have approved them. The guard is one of those hooks. This line approves the bot's folder and its hooks in your own Codex settings, and nothing else. For Gemini you don't need it.

### Pick the other agent

In the bot's chat, at the message box. Best while it isn't working.

### Write to it

Anything will do, such as `go on`. The commission goes on there with that message, and you don't have to say go again. Its first answer is a report: where things stand, and what it checked to know that.

<!-- /steps -->

> [!DONE]
> Its first answer is that report. If it says that its hooks don't run here, it does no work until they do: go back to step 1, or switch back.

## What is different there

| | Claude | GPT, in Codex | Gemini, in `agy` |
|---|---|---|---|
| Your approval | none | once, and again when an update changes a hook | none |
| Who inspects its jobs | Codex | Claude | Claude, or Codex when Claude can't |
| While a builder works | It sleeps, and is woken when the builder stops | It waits inside its turn | It sleeps, and is woken when the builder stops |

## Is your Claude plan the one that's used up?

Then Gemini is the better pick. Nothing is merged without an inspection by another company. On GPT that is always Claude, so the jobs get built, and their merges wait for Claude's reset.

On Gemini, Codex may do it when Claude can't. But the script that starts the inspection takes Claude whenever it's installed, and can't see that a plan is used up. So tell the bot, in your first message, to do it by hand:

```here
Go on. My Claude plan is used up until this evening, so let Codex inspect, in an Orca pane of its own.
```

## Back to Claude

The same way: pick Claude, and write to it.

Another model of the same company needs none of this. Change it in the chat whenever you like. And it never switches by itself.

> [!NOTE]
> A switch from Claude to Gemini has been tried inside Orca. A switch to GPT has been tried with the real Codex, but not inside Orca yet. Codex as the inspector for Gemini hasn't been tried.
