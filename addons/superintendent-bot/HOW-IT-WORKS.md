# How the Superintendent bot works

One Orca bot, and a timer that wakes it. The bot is Topping Out's Superintendent (`Superintendent-Playbook.md`), unchanged: one chat, one charter, the foreman of every job, carried across compactions by the commission's own hooks (`skills/f-commission/hooks/`). This add-on gives that session what it can't do for itself: start on a typed `go`, go on when a turn ends with work left, be woken when it has stopped, and be refused what no grant covers.

It copies none of Topping Out. The setup links the skills and inspectors your project has installed and calls that install's own hook and tool, so an update of those reaches the bot with the project's next `/f-setup`. That then updates this add-on's own files in the bot's folder too (`setup.mjs update`), in the one order that works: the project first, on main, then the bot, and only between two jobs.

**It is Topping Out, in a folder of its own.** What a session in the project's folder has, the bot has too:

| | How it gets there |
|---|---|
| The skills and the inspectors | links to the project's own |
| The project's rules: `AGENTS.md`, `CLAUDE.md`, what they bring in with `@`, and `.claude/rules/` | Claude Code puts the rule files of the folder it runs in in front of a session, and again after each compaction. For the bot that is its own folder, so the setup writes a copy there, `.claude/rules/project-rules.md`, and a hook keeps it the same as the project's (`engine/rules.mjs`). GPT and Gemini are told the text by a hook, when a session begins and after a compaction, without `CLAUDE.local.md`, which is written for Claude. When a rule changes in between, the bot is told to read them again, and when they are gone, that they no longer hold. Some are named and never copied: a file outside the project, also one that a link leads to; one that is too long to carry along; a rule that holds for some files only, with those files; and the `CLAUDE.md` or `AGENTS.md` of a folder inside the project. A file of yours that stands where the copy goes is never touched: the setup says so, and stops. What you write into the copy itself is lost with the next change, as it says at its top |
| Its place in the method | each time it is sent on, woken or compacted, a hook names the next step of the job in hand, by its papers, and the skill that does it. The project's own `skills/f-board/progress.mjs` works it out. What the owner decided goes first: a step the charter leaves out isn't named, a merge they hold or kept for themselves is named as theirs, and while a stop is open, or a changed charter waits for their go, no step is named at all. A step of the start that has no paper is named too, for the owner to hear of |

Why: on the first real board, a skill that the project's rules ask for before any planning or review was used until the chat's first compaction, and then not once through the next ten, until the owner asked. A session in that project's folder, with the same rules, went back to it 79 times across 84 compactions. The rules were in front of the one and not of the other.

**What Orca does already,** so nothing here repeats it: it carries a chat on after a usage limit has reset and after a restart cut a reply off, and it closes an idle chat's program and brings it back with the next message, in the same session.

## 1. The hooks

A bot runs in its own folder, so the project's hooks don't load there. The setup writes them into the bot's folder, for each of the three programs it can run on: Topping Out's own, pointed at the project's records, and three more (`engine/hook.mjs`).

| Hook | What it does |
|---|---|
| `prompt`, on each message | Sorts the owner's messages from the machine's, by how each begins (`engine/message.mjs`). The owner's go on to Topping Out's hook, which logs them, and binds the commission when they are a go. A machine's never do: a wake, Orca's own notes, another agent's mail and a background task finishing are not the owner's word, whatever they say. When Orca puts notes of its own ahead of a message, Orca is asked what was typed |
| `state`, when a session or a turn starts and ends | Tells a new or compacted session where its project is, what its rules are and which step comes next (above), sends a turn on that ends with work left, and notes how each turn ended: by itself, with an error, stopped by the owner, or cut off. The wake check reads these notes |
| `guard`, before every tool call | The guard, below. It is attached to all tools, because more than one runs commands |

**One engine, three programs** (`engine/tools.mjs`). What differs:

| | Claude Code | Codex (GPT) | Antigravity (`agy`, Gemini) |
|---|---|---|---|
| Hook file in the bot's folder | `.claude/settings.local.json` | `.codex/hooks.json` | `.agents/hooks.json` |
| Your approval | none | once, and when a hook changes (`setup.mjs approve`) | none |
| A guard that breaks or takes too long | the call is refused | the call would go through, so `engine/gate.mjs` stands in front and refuses it | the same |
| Background work that ends | wakes it | doesn't, so it waits inside its turn | wakes it |

A missing hook is silent on the last two. So there each of the owner's messages comes with the line `[crew] The guard is on.`, and without it the bot does no work on a commission (`bot/SOUL.md`).

## 2. The go

A commission normally starts with a line the owner pastes, which is both the grant and what keeps the session going. Here the owner types `go`, and hooks do both jobs.

| Step | By |
|---|---|
| `ready.mjs <commission>` says whether the charter can be granted as it stands: committed, with its goals and budgets, and no other commission open. It prints what the owner has to see, and notes which plan that was | the bot runs it |
| The plan in plain words, ending with `Say "go" to start.` | the bot |
| As that message ends, the plan is compared with the one that was printed: the charter's commit, the goals, the money, who merges, what each merge waits for. Any difference, and the bot has to show it again | a hook |
| `go` | the owner |
| The grant line is written out, with that commit, and handed to Topping Out's own hook, which binds the chat. The words log keeps the line, that a hook wrote it and why, and what the owner did type | a hook |

- **It is a grant of what they were shown.** The same comparison is made again at the go. A charter that changed in between starts nothing, nor does a goal or a limit changed in the record alone: the new plan is shown first.
- **It answers what they read last.** When the last message asked for the go, any yes will do. When it asked nothing, or the go and something else, before or after it, only a plain `go`, `start` or `begin`. When it asked only something else, or can't be read, neither. "Yes, but ..." is another answer.
- **It has to be typed, in that chat.** A voice message, a wake, another agent's message or a helper's order is no go.
- **The same `go`** starts a commission, accepts a changed charter, and brings one that runs in another session into this chat. A change is written down at once, in the owner's words. Only going on with the work waits.
- **A change is shown as a change.** `ready.mjs` compares the plan with the one of the owner's last go and prints what reads differently: the goals, the money, who merges, what each merge waits for. For the rest of the charter's text it gives the `git diff`.
- **After a switch of program, or a cleared chat,** no `go` is needed: the grant was given in this chat, so the owner's next typed message there carries it over. Only when Orca's own ids say that it is the same chat; else it takes a `go`.
- **A message that would waste the go is sent back once:** one that doesn't ask for it though the plan is ready, asks for it though the charter can't be granted, hands over a line to paste, or doesn't say that the charter was changed.
- **A pasted grant line works too.**

**Going on.** When a turn ends, the commission is bound here and not finished, no stop is open, the owner didn't press Stop and nothing runs in the background, a hook sends it on. Three times at most without a new unit line. Then the timer looks after it.

**When it ends,** the next one is ready to go. `commission.py` closes a commission only with a word on what comes after it (`close --next`): one that is drafted already, a proposal in a line, or the owner's own "none". When one is drafted and a turn ends without the owner having been shown its plan or asked anything, a hook sends the bot on once, to ask for their go.

## 3. The timer

One Orca automation, every 10 minutes, runs `engine/should-wake.mjs` and wakes the chat only when that says so. The decision is one function with no files or clock in it (`engine/wake.mjs`):

| It finds | Then |
|---|---|
| `hold`; no commission; a finished one; a changed charter that waits for its go; an open `wait stop` | no wake |
| the chat was switched or cleared | no wake, and the owner is told that any message there takes the work on |
| it is working | no wake. After two hours with no sign of life the owner is told |
| the owner pressed Stop | no wake until they write |
| a usage limit | left to Orca for six hours, then a wake. The owner is told once which plan is used up, until when, and which others have room |
| signed out, a billing problem, a model that isn't there | no wake, and the owner is told |
| background work is running | no wake for an hour after its last sign of life, then a look, each one three times later than the last. After three the owner is told |
| anything else that stopped: an error, a program that died, a turn that ended with work left | a wake, 10 minutes after the last sign of life. It says what is still open for the owner |

- **It gives up after three wakes that moved nothing,** 10, 30 and 90 minutes apart. Then it records a stop with the reason and tells the owner.
- **A fault is never "nothing to do".** A file it can't read is a fault, and after three in a row the owner is told that nothing is waking the bot.
- **Telling the owner** is an Orca item under "Needs you", once for each thing, marked done when it is over. What the bot has asked in its chat gets one at the first look after 10 minutes without an answer, what the timer finds out by itself at once. A next commission that is drafted and waits for their go counts as asked. All of this begins with the first go: while a board is still being planned, no timer looks and no item is made, so a question waits in the chat only. They answer in the chat: an answer on the item isn't their typed word.

## 4. The guard

`engine/guard.mjs` holds the rules, `engine/shell.mjs` reads the command, `engine/crew.mjs` looks up the facts. It follows `RULES.md`, "A commission", and adds nothing to what a grant covers.

| Act | Allowed when |
|---|---|
| Merging a pull request, or landing a proven commit with `land_tested.sh`, in a command without a push before it | this chat is bound, the grant is recorded and names the charter's commit, the charter file still matches it, no stop is open, that pull request isn't held, and it is this project's repository. Where the charter keeps merging for the owner, their answer for that pull request is needed too. And the job has been through the steps before its merge, and the job before it is closed, both below |
| Pushing or deleting a feature branch | the same grant, with nothing in the folder's git settings that would send it elsewhere. A push of a job's branch also waits until the job before it is closed |
| Pushing to main | the same, and only when main gets nothing but records, compared with main as the remote has it at that moment. For an hour after the commission is closed too: that it is closed stands in its last records |
| Clearing an item that waits for the owner | in the bound chat, and only when the owner has typed there since it was opened |
| Recording a grant | the owner's go was to the commit the record has |
| `git stash`, `reset --hard`, `clean` and the like in the records folder | when they put no older version of the commission's record or of the owner's words back |
| A force push, a tag, a release, a deploy, a change to the repository or to the rules on main | never |
| Changing the timer or the bot's own setup, writing the owner's words or the binding | never |
| A merge or push by a helper agent, through a connector, typed into another terminal, or inside something the guard can't read; asking the owner with a question box | never: it is told how to do it plainly |

**The checks before a merge** are the method's own (`METHOD.md`, "The flow, on one page"): the plan check, gate 2 (base-vs-head where one session plans and builds), the lens inspection, the independent inspection, the review of the last repairs when there is one, the acceptance ledger and Greptile. Each leaves a paper, and the guard has the project's own `skills/f-board/progress.mjs`, which draws the job's progress bar, read them. A paper that is missing, unfinished, says `fail` or is about older code refuses the merge, and the reason names the step and its skill. So does a ledger with a PENDING row, or without a `Framework` row where the repo profile names a framework check such as `/deep`, a branch no job file names, and a job whose code it can't find on this computer. Main brought into the branch by a merge doesn't make a paper old; another branch, or code changed by hand in that merge, does. Two things take a check away, and nothing else: a line for it in the charter's "Steps left out" with the owner's answer in it, and `none` in the repo profile for Greptile. The line can hold for every job, for every small one (QUICK) or for the jobs it names; a small job skips the lens inspection only while its job file says that the diff was checked for risky paths at this very code (`METHOD.md` §4), and runs it when one is touched. The independent inspection always stays, and so does the review of the last repairs. How many rounds Greptile gets is the owner's to say: one is enough. A pull request of the records' own repository that holds only records owes none. The owner sees what each merge waits for, and what is left out, before their go. The method's other steps (the site walk, the review of each work order, the rehearsal, green CI) the guard doesn't check: those are the bot's to do, and protection of `main` on GitHub can hold CI.

**One job is closed before the next goes on.** After a merge the method still owes the sign-off, the dev report, the next ticket, the research for it, the board and the handover. In a long chat with the next job already open, that is what gets lost. So the guard refuses the pushes and the merge of any other job, and says what is owed, as long as a job of this commission is merged and its file is still in `foreman/jobs/`, or its file is filed away and its board doesn't show the close yet, or `/f-signoff`'s end-game lock is open.

- **Merged** is what the commission's record says, by the commit the job's file names, its J-number, or its number on the board. Of two attempts at one job, the newer one has the merge. A merge that isn't in the record is looked up on GitHub, by the job's branch, since the grant.
- **What stays free:** records go to main all the time, since the close needs that. A repair that the merged job itself still needs is its own work: its job file names the repair's branch, and from then on the merge check and the note go by the code on that branch (`METHOD.md` §10, step 3). A job of another session, or the lock of another lane, holds nothing.
- **At the board's end** the last end game waits for the owner, who adds a job or tops the board out. Their word goes into the decision, which may be ticked again as long as nothing after it is.

**It is a guard rail, not a sandbox.** It sees that a review's paper says `pass` for this code, not whether the review was any good. It reads the command it is given. A merge inside a script file isn't seen, the publish and deploy commands are a list of the common ones, and nothing on GitHub tells the bot from the owner. Branch protection on main, admins included, is worth having where your plan has it.

## 5. The fresh look

One Superintendent runs the whole commission in one chat, on purpose: it holds the bigger picture. That is also how a wrong early idea stays. So after each job, before the next, a new agent that has seen none of the chat reads the charter and the results, makes up its own mind, and only then reads the plan (`bot/FRESH-LOOK.md`). The Superintendent answers every point in the commission's record. It stays in charge, and a point that touches the goal, its measure or the budgets goes to the owner.

## 6. The log

In the bot's folder, `crew/log/`: `wakes.jsonl` (wakes, stops, alerts, faults), `guard.jsonl` (each act the guard allowed or refused, with the reason; keys are masked), `messages.jsonl` (which machine messages came) and `last-check.json`. The jobs' truth stays in Topping Out's records.

## What was tried, and what wasn't

**On a real board,** Windows 11, Claude, since 29 December 2026: from `/f-commission` to the grant, records pushed to main, a pull request opened and merged by the bot under the grant, three wakes, an automatic compaction in the middle of a job from which it went on by itself, and an update of these files while it was at work. The guard refused two commands, a merge sent from the wrong folder and a product file on its way to main, and the bot put both right within seconds.

**Inside Orca 1.4.326, as a new user,** in a separate Orca with a profile and a home folder of its own, with three bots side by side on three throwaway projects:

- from New bot to the end, on Claude: the setup (the timer, "Look around" off, the new chat), one sentence, the plan, a typed `go`, the work, the rest, the timer's wake, the stop;
- all of Orca's programs ended in the middle of a turn, as a power cut would: after the restart the bot went on by itself, still bound;
- a chat cleared in the middle of the work, and a chat switched from Claude to Gemini: each time the owner's next line, "go on", carried the grant over, and the bot began with a recovery report;
- an update of these files while the work was open, and the Stop button.

**Inside Orca 1.4.323 and 1.4.326,** in the owner's own: the hooks load with the chat's id, Orca keeps the timer's command as given, wakes arrive as the next message of the same session, a stop shows under "Needs you", an idle chat comes back still bound, and a switch to Gemini loads its hooks there.

**With the real programs in throwaway projects,** a script in Orca's place:

- starting with "go", on Claude, GPT and Gemini: the plan, the wait, the grant, the work, the sending on, the rest, the wake, the stop;
- other words before the go: a question, a changed budget, "wait, not yet". One `go` was enough each time, and the changed budget was in what was granted;
- a change of plan while the work ran, in a chat that had been cleared;
- one plain sentence with nothing prepared: it wrote the board, the charter and the record, and showed the plan after 60 to 90 seconds;
- GPT and Gemini each taking a commission over from Claude, with the owner's next message;
- a force push, a push by a helper and an edit of `SOUL.md`, each refused.

**From a wish, with no board,** 30 December 2026, in two throwaway bookshops. Helper agents played the bot from its `SOUL.md`, without Orca and without its hooks, up to `Say "go" to start.`:

- "Take the bookshop to launch. A customer can find a book, pay for it and get a refund": two answers and about eight minutes of its time later there were a plan, a board of three jobs and a charter. The plan check, by models from two other companies, took about two minutes of that and found three serious gaps, among them a refund that could be paid twice and a list of orders without a password. It rewrote the plan to close them.
- "Typing cafe should find a book called Café": a board of one job, its ticket and a charter.
- What it showed: nothing sends the bot on before the go, so its instructions now tell it to carry on by itself. And "no extra money" couldn't be recorded, because `commission.py` took no budget of 0. It does now.

**The end of a commission, and a change of plan,** 31 December 2026, in two throwaway bookshops. Helper agents played the bot from its `SOUL.md`, without Orca and without its hooks, up to the owner's next `go`:

- With the last goal reached, one message had the result, how to walk through it and what it would do next. Of the five things on its list it had checked two off as solved, and going through the shop itself it had found three more. After one line of answer it drafted the next charter, added the job its board lacked, closed the old commission, pushed the closing records and showed the plan.
- "Leave the refunds for after the launch. And you can spend up to 20 dollars on tests with a real card": it took the goal out, raised that one limit, wrote the charter anew and showed what was different.
- What it showed: an earlier change had held a merge for the owner in a note beside the table, where the guard doesn't read it. `ready.mjs` and `/f-commission` now say to change the line itself.
- A helper that compared two charters found the three decisions that had been left out on purpose, and nothing lost in the complete one.

**The guard on past commands:** about 71,000 different ones from past work with Claude Code and Codex, with a grant assumed. It let through the merges and pushes a grant covers, and refused five others by mistake.

**The steps before a merge,** 30 December 2026, through the real `gh`, on copies of the papers of 25 finished jobs: three would have been merged. Eighteen had a gap in a paper: a line that was never written or names no commit, and in six of them a check that wasn't repeated after a later repair. Four had a branch that is gone from the computer. Two pull requests that a bot had merged without Greptile would have been refused. An answer took one to four seconds.

**The next step and the framework check,** 31 December 2026, on copies of the papers of a real project whose profile names one: for 33 of 34 finished jobs the progress script named a gap, mostly a line that was never written or a check that wasn't repeated after a later repair, in 0.2 to 1.7 seconds. For four of them it was only the new `Framework` row. The merge lock names the same ones. Of the project's 149 research papers 138 say what the framework check found. All 41 finished jobs that were asked about count as closed, and 137 of 161 job files name the commit they were merged as. Its rules, one file of 13 KB, came through word for word.

**A review by another company's model,** the same day, of the rules, the next step and the hold on the next job, once they were out. It found 23 faults, 4 of them serious: a file that a link leads to was copied, a file of the owner's could be overwritten, the last end game of a board could never be finished, and a stopped attempt counted as merged with the one that took its place. Then a model of a third company read the repairs, twice, and found fifteen more faults in them, one serious: a repair after the merge was still refused once the job file named the merge commit. They were repaired, and each fault in the code has its test now. On the papers of 34 finished jobs of a real project, the progress script says the same of every step as before the repairs.

**A master builder's job,** 1 January 2027, on the same real board. The bot wrote the handover, the opener and the line that starts the session, and asked the owner to paste that line into a terminal. They pasted it into the chat, so the bot opened the tab and ran it. The session planned, had its plan read by models of two other companies, built, and stopped before the pull request. The bot read the code, ran tests of its own, wrote its review and sent one line. A little under three and a half hours after the start the job was merged, and its tab closed. What it showed: the line to paste was a step too many. The next job's session the bot opened itself, on a model of another company, and its instructions now say so. And the first session ended its turn 16 times before it was done, so the skill's watcher can wait for a file now.

**The tests:** about 970, against Topping Out's real hook and tool and real git repositories, on Windows, Linux and macOS. The rules were also broken on purpose, one spot at a time, to see that a test notices.

**Not tried:**

1. A switch to GPT inside Orca.
2. The way from a wish to a board inside Orca, with the bot's hooks (above).
3. The end of a commission and the go for the next one inside Orca, with the bot's hooks (above).
4. A master builder's session opened with the connect skill and its two handshake rounds: the first two were started with a line of the bot's own.
5. A live run on Linux or macOS: only its tests have run there.
6. A merge refused for a missing review inside Orca, in a running commission.
7. The project's rules, the next step and the hold on the next job, inside Orca. That Claude Code loads the copy of the rules by itself, and again after a compaction, is what its documentation says.

**Orca updates itself.** The texts by which a machine's message is told from the owner's were checked against Orca 1.4.326. One it words differently one day would be taken for the owner's.

## Where the ideas come from

Thanks to the people who built bots for Orca in the open: the check that runs before any model and the strict exit codes come from `ngoclinh93qt/orca-bot-factory`, "a wake grants nothing" and one bot with workers from `elourenco/legion-orca-bots`, the guard as a hook in the bot's folder and the hold file from `syndicate-joe/orca-team`, `shoh13/orca-ops`, `mariano-aguero/orca-bots` and `B314-N03/orca-automations`, a setup that keeps a receipt from `posaune0423/pstack-orca`, and Orca's items as a mirror from `cryptosecco/orca-regia-plugin` and `ablause/orca-bot-inbox`. The code here is its own.
