# <Project title>: candidate next heads

**By:** the foreman, <date>, after the topping out report (`<path>`). The owner picks one (or names another); the full cycle then starts again for it: `/f-survey` → `/f-blueprint` → `/f-plancheck` → `/f-schedule` → a new board in `foreman/projects/<new slug>/`; the foreman then writes the first job's opener from `templates/SESSION-OPENER-FIRST-JOB.txt` (`METHOD.md` §11b). Start it in a fresh foreman session.

**Audit:** due (<n> jobs since <date>) | not due (<n>/<threshold>) | not checked: <why>

That line is pasted from `node <skills>/f-audit/audit-due.mjs --records <records repo> --repo <target repo> --threshold <the profile's "Audit every"> --main <remote>/<main>` (its `Audit: …` line, as printed; in lane mode after `snippets/board_pull.sh`). When it stops on an error, write `Audit: not checked: <its reason>`. The end game refuses this file while the line is unfilled (`skills/f-signoff/endgame.mjs`).

| # | Head (the outcome, in one line) | Why now | Comes from | Shape |
|---|---|---|---|---|
| 1 | <outcome> | <one line> | <carried job, owed item, card, or the owner's stated direction> | project (a blueprint and a board) or iteration board (small jobs added as found); either can run as a commission once its board exists |
| audit | Run the audit (<n> jobs since the last one) | the whole codebase is checked every <threshold> merged jobs | `audit-due`, above | audit (`/f-audit`, then its own board) |

3 to 5 numbered rows, the evidence's pick first. A head with one outcome you can measure and two or more jobs suits a **commission**: once `/f-schedule` has cut its board, `/f-commission <the outcome>` drafts the charter, and one Superintendent runs the board (`Superintendent-Playbook.md`). **The `audit` row is there only when the line above says `due`**; it is not one of the 3 to 5, and it never goes to `/f-survey`. **To start one:** say "next head: <#>"; the foreman then runs `/f-survey` on it (a project), or starts an iteration board with `render_board.py foreman/projects/<slug>/BOARD.json init … --iteration` (small jobs). **To run the audit:** say "next head: audit"; a fresh foreman session then runs `/f-audit`, and what you keep of its findings becomes its own board. The heads you didn't pick are carried onto that board's own candidate next heads, so they come back.
