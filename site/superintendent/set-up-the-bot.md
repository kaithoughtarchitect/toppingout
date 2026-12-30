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
| repair it, or finish an [update](#update-it) | `install --records . --apply` |
| take it away | `remove --apply` |

## Update it

Do it between two jobs. While one is open, the update refuses. A finished board counts as open until you have [topped it out](../learn/commission.md#how-it-ends).

1. Type `/f-setup` in your coding agent, in your project. It fetches the new version of Topping Out, tells you what's new and updates your project's files on your yes.
2. Commit and push what it lists.
3. Fetch the newest bot and run the install line again, even when `/f-setup` says you're up to date: it doesn't look at the bot. The bot keeps its chat and its work.

```sh
git -C scratch/topping-out-package pull --ff-only
node scratch/topping-out-package/addons/superintendent-bot/setup/setup.mjs install --records . --apply
```

If an update changes a hook, it says that GPT needs your approval once more.

Does the bot have [a working copy of its own](#when-others-work-in-the-same-folder)? Then do steps 1 and 2 in your project's main folder. If the setup asks about that copy, it isn't a job. Bring the update over while the bot rests. Step 3 uses the install line you used for that copy:

```sh
git -C ../bookshop-bot pull --ff-only origin main
git -C scratch/topping-out-package pull --ff-only
node scratch/topping-out-package/addons/superintendent-bot/setup/setup.mjs install --records ../bookshop-bot --project bookshop --apply
```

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
