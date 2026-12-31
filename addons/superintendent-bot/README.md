# Superintendent bot

**Topping Out's Superintendent as an Orca bot. Say what you want done, look at the plan it shows you, type `go`, and it runs the board in one chat until the goal is met or it needs you.** Every job goes through the whole method, each step with its own skill, as in a session in your project. Optional: without it, a commission runs as it always did.

| | A commission in any session | With this bot |
|---|---|---|
| You start it | by pasting the grant line | by typing `go` to the plan it shows you |
| Its turn ends with work left | `/goal` sends it on, while that session is open | it is sent on, and a timer wakes it when that wasn't enough |
| Its chat gets long and forgets where it is | after a compaction its hooks put the grant and the last line of work back | that, and each time it is sent on or woken they name the next step of the job, by its papers, and the skill that does it |
| It needs you | you see it when you look | it says so in its chat, and without an answer it shows under **Needs you** in Orca |
| A merge or a push your grant doesn't cover | its instructions forbid it | a hook refuses it as well |
| A merge while a review of the job is missing | its instructions forbid it | the same hook refuses it, and names the review |
| The next job, while the last one is merged and not closed | the end-game lock stops some of it | the same hook holds its pushes and its merge |
| Your Claude plan is used up | it waits for the reset | it waits, or you switch the same chat to GPT or Gemini |

**Status: new.** It has run one real board on Windows 11, on Claude, since 29 December 2026: it merged its first job by itself, the timer woke it three times, and the guard refused two commands, which it then put right. Starting with a typed `go` has been tried on throwaway projects only, inside Orca too. On Linux and macOS only its tests have run. The full list: [HOW-IT-WORKS.md](HOW-IT-WORKS.md), "What was tried, and what wasn't".

## What you agree to

- **It works with full access while nobody is there,** like any agent you let run alone. A guard checks its merges, pushes and releases, and the commission's own files, and refuses what your grant doesn't cover. It is a guard rail, not a sandbox: it reads the commands it is given, so a merge inside a script file isn't seen. Protect `main` on GitHub as well, where your plan has that.
- **It merges by itself,** once every check of the method has passed. To keep merging for yourself, tell it when it drafts the charter: each pull request then waits for your yes.
- **It runs on your own plans,** with no key or account of its own. The timer's check reads files and uses no model, so looking costs nothing.
- **It works by your project's own rules,** its `AGENTS.md` or `CLAUDE.md`, as every session there does. It keeps a copy of them in its own folder, which follows yours.
- **What it adds is in the bot's own folder,** `~/.orca/bots/<bot>/`. Your project gets only what any Superintendent writes there. One thing goes elsewhere, and only when you run it: `approve`, for GPT, below.

## What you need

- Orca 1.4.326 or later, with its `orca` command switched on (search Orca's settings for "Orca CLI")
- Claude Code and Codex, both signed in on this computer. With Claude in charge, Codex does the method's independent inspection, and nothing is merged without it. To switch to Gemini, also Antigravity (`agy`)
- Node 18+, Python 3.9+, `git`, and `gh`, signed in
- this checkout of Topping Out, and a project with a repository on GitHub where Topping Out is installed (`/f-setup`), its files committed and pushed

## Set it up

1. **In Orca, make the bot:** the **+** beside **Bots** in the sidebar, then **New bot**. Name it `Superintendent`, choose Claude as its agent and this computer as its host, and leave the box "Who it is and what it does" empty.
2. **Run one command,** from your Topping Out folder. Without `--apply` it only says what it would do:

   ```sh
   node addons/superintendent-bot/setup/setup.mjs install --records "<the project's folder>" --apply
   ```

   It puts its files in the bot's folder, makes the timer, switches Orca's "Look around" off for this bot, which would only wake it for nothing, and opens a new chat with it.
3. **Check that it has full access:** the bot's settings, **Permissions**. That is what Orca gives a new bot, and it needs it to work while nobody is there. The guard comes with step 2, so give it no work before that.

That is all. In its chat, say what you want done.

**Try it on a throwaway project first.** `node addons/superintendent-bot/setup/trial.mjs <new folder>` makes one in a few seconds and prints the steps. Its commission writes three lines in a file, and its remote is a folder on your computer.

**If other sessions work in the project's main folder,** give the bot a working copy of its own first (`git worktree add -b superintendent <new folder> origin/main`, or a new worktree in Orca), and install with that folder and `--project <the project's name>`.

**A second project takes a second bot,** with another name. Add `--bot <its name>` to every command here.

## Work with it

- **Starting:** say what you want done. Is there no board for it yet? Then it makes one with you, in the same chat: it asks what is still open, writes the plan, has models from other companies look for holes in it, and shows you the jobs. For something small it makes a board of one job. Then it drafts a charter with you, shows you the plan in plain words (the goal, who builds each job, the money, who merges), and ends with: say "go". Type `go`, and it starts; a plain "yes" or "ok" to that message does too. A question, a "yes, but" or a "not yet" starts nothing, and the plan stands until it changes.
- **While it works** it goes on by itself. What it needs from you it says in its chat, and that is where you answer. After 10 to 20 minutes without an answer it shows under **Needs you** in Orca too. The yellow notes there that begin with `[crew]` are its hooks talking to it, and need nothing from you.
- **Changing the plan:** tell it. It changes the charter, shows you what is different, and waits for your `go`.
- **Only what you type in its chat counts.** A voice message, another agent's message, an answer on an Orca item or a note from the timer starts, approves and answers nothing.
- **One commission per project at a time.** To move one that runs in another session into the bot's chat, ask for that there, and say `go`.
- **Without a repository on GitHub** it can build and push branches, but not merge: code lands only through a pull request. It says so before you say `go`.

| To | Run `node addons/superintendent-bot/setup/setup.mjs` with |
|---|---|
| see what is installed, running, waiting for you, woken and refused | `status` |
| repair it | the `install` line again; it keeps its chat and its work |
| stop the waking, and start it again | `hold --why "..."` and `resume` |
| let it be switched to GPT | `approve --apply`, below |
| take it all away | `remove --apply`; your project and the bot stay |

**To update it,** type `/f-setup` in a normal session in the project's folder, not in the bot's chat, between two jobs. It fetches the new version, shows what's new, and on your yes updates the project, commits and pushes that, and then updates the bot, which keeps its chat and its work. While a job is open it refuses, and gives you the words to type in the bot's chat. By hand, once the project is up to date: `update --repo "<the project's folder>" --apply`.

## Switch it between Claude, GPT and Gemini

For when a plan is used up, or whenever you like. The chat, the timer and the commission stay.

1. **Once, before the first switch to GPT:** `node addons/superintendent-bot/setup/setup.mjs approve --apply`. Codex skips a folder's hooks, the guard among them, until you have approved them in your own Codex settings. This approves the bot's folder and its hooks there, nothing else, and `remove` takes it back. When an update changes a hook, it is needed again, and `status` says so.
2. **In the bot's chat, pick the other agent** at the message box, and confirm. Best while it isn't working.
3. **Write to it,** anything, for example `go on`. The commission goes on there with that message, and its first reply is a recovery report.

A model of the same company needs none of this: change it in the chat at any time. It never switches by itself.

## In this folder

| Path | Holds |
|---|---|
| `setup/` | installing, updating and removing it, Codex's approval, the throwaway project |
| `bot/` | what the bot reads: `SOUL.md` (who it is), `WAKE.md` (what to do when woken), `FRESH-LOOK.md` (the brief for a fresh reader after each job) |
| `engine/` | its hooks, the guard and the wake check, copied into the bot's folder. Node only, no packages |
| `test/` | `bash addons/superintendent-bot/run-tests.sh`, or with file names |

In the code, and in the notes its hooks give the bot, all of this is called the crew: `[crew]` at the start of a note, and `crew/` for its files in the bot's folder.
