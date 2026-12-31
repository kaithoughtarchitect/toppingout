---
title: Set up the Orca bot
lede: Three steps, once. Then everything else about having it: looking after it, a second project, an update, and taking it away.
find: install, update, upgrade, remove, uninstall, orca, bot, hooks, timer, status, hold, resume, permissions, second project, worktree, folder
sign: yellow | New on site | The new superintendent works nights. Please don't feed it.
---

Your project needs Topping Out first: that's [step 1 of your first board](../start/first-board.md#put-topping-out-in-your-project). The commands below are run in your project's folder.

<!-- steps -->

### Make the bot in Orca

Press the **+** beside **Bots** in Orca's sidebar, then **New bot**. Name it `Superintendent`, choose Claude as its agent and this computer as its host, and leave the text box empty. [Here it is with pictures](../start/first-board.md#make-the-bot-in-orca).

### Run one command

```sh
node scratch/topping-out-package/addons/superintendent-bot/setup/setup.mjs install --records . --apply
```

Without `--apply` it changes nothing and only says what it would do.

| What it does | Why |
|---|---|
| Puts its instructions, its hooks and its guard in the bot's own folder, `~/.orca/bots/` | Your project gets none of it |
| Links your project's skills and inspectors to it | It works by the version your project has |
| Keeps a copy of your project's rules, its `AGENTS.md` or `CLAUDE.md`, in the bot's folder | It has them in front of it like any session in your project, and the copy follows yours |
| Makes a timer in Orca | It wakes the bot when it has stopped with work left |
| Switches Orca's "Look around" off for this bot | That would wake it for nothing |
| Opens a new chat with it | The hooks load when a chat begins |

### Check that it has full access

Open the bot's settings and look under **Permissions**. Orca gives a new bot full access, and it needs that to work while nobody is there. Don't give it work before step 2 is done: the guard comes with it.

<!-- /steps -->

> [!DONE]
> You write "What do you see in this project?" in its chat, and the answer is about your project.

## Look after it

Every command starts the same. Only the end changes:

```sh
node scratch/topping-out-package/addons/superintendent-bot/setup/setup.mjs status
```

| You want to | Put this at the end |
|---|---|
| see what it's doing, what waits for you, when it was woken and what was refused | `status` |
| stop the timer from waking it, and let it again | `hold --why "holiday"`, then `resume` |
| let it be [switched to GPT](switch-program.md) | `approve --apply` |
| repair it | `install --records . --apply` |
| take it away | `remove --apply` |

## Update it

Open a normal session in your project's folder, not the bot's chat, and type `/f-setup`. It fetches the new version, tells you what's new, and changes nothing before you say yes. Then it updates your project's files, commits and pushes them, and updates the bot. The bot keeps its chat and its work.

Do it between two jobs: while one is open, it refuses. Is the bot at work? Then type this in its chat first, and wait until it says that it has stopped:

```paste
Stop when this job is done and its records are pushed. I want to update Topping Out.
```

Afterwards type `go on` there. A finished board counts as open until you have [topped it out](../learn/commission.md#how-it-ends).

Does the bot have [a working copy of its own](#when-others-work-in-the-same-folder)? Then type `/f-setup` in your project's main folder. The update goes into that copy as well.

If an update changes a hook, GPT needs [your approval](switch-program.md) once more. It says so when that happens.

## A second project

A second project takes a second bot. Make it in Orca under another name, and add that name to each command:

```sh
node scratch/topping-out-package/addons/superintendent-bot/setup/setup.mjs install --records . --bot "Bookshop" --apply
```

## When others work in the same folder

Do you, or other agents, work in the project's main folder while the bot does? Then give it a working copy of its own first, or your files and its files end up in one heap.

```sh
git fetch origin
git worktree add -b superintendent ../bookshop-bot origin/main
node scratch/topping-out-package/addons/superintendent-bot/setup/setup.mjs install --records ../bookshop-bot --project bookshop --apply
```

`bookshop` is your project's name here, and `../bookshop-bot` the new folder.

## Take it away

`remove --apply` takes away the timer, the hooks, the links and its instructions. Your project stays as it is, with all its records. The bot itself stays in Orca, and you can delete it there.
