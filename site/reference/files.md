---
title: Files it writes
lede: Every folder and file it adds to your project, who writes it, and at which step. All of it is plain text that you can open.
find: folder, directory, structure, foreman, records, repository, where, path, location, private, uninstall
sign: green | Site record | If it isn't in the folder, it didn't happen.
---

## Three places

| Where | What is in it |
|---|---|
| `.claude/` | The tools: the skills and the inspectors |
| `foreman/` | The records: plans, boards, handovers and the Logbook |
| `work-sessions/` | Each job's papers, one folder for each day |

Looking for one thing?

| You want to see | Open |
|---|---|
| What is done, and what is next | `foreman/projects/<board>/board.html` |
| Why a job was merged | `JOB-<N>-ACCEPTANCE-LEDGER.md`, in the folder of that day |
| What you agreed to | `foreman/commissions/<name>/`, with the charter and your own words |
| What was learned | `foreman/logbook/logbook_index.md` |

## Every file

<!-- part: folders -->

## What it leaves alone

- **Your own files.** The setup never writes over a file you have, and commits nothing on its own. It lists what it added, and the commit is yours.
- **Your history.** Code and records never share a commit.
- **What you changed in Topping Out itself.** An update keeps it, and asks you first.

> [!CAUTION]
> The records go to GitHub with the rest of your repository. Is it public? Then so are your plans. They can also live in a repository of their own: [SETUP.md](https://github.com/kaithoughtarchitect/toppingout/blob/main/SETUP.md) tells how, in part 2.
