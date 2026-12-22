# <Product>: audit rulings

What the owner has ruled is not a finding, kept in the records at `foreman/audits/RULINGS.md` (the repo profile's "Audit rulings" row) and **tracked by git**: `skills/f-audit/audit-gate.mjs` refuses an untracked rulings file. `/f-audit` reads it at phase 0, gives it to every finder and skeptic, and drops each finding a ruling covers, counted in the run record as `suppressed by ruling R<n>`. **Every job's reviews read it too:** `/f-inspect` gives its rows to each lens and `/pack-review` puts them in the independent inspection's brief, as settled as the job's `D-…` decisions, so the owner doesn't rule on the same finding twice. A reviewer that isn't sure a ruling covers its finding files it with the ruling's number, and the adjudication decides.

**Only the owner's own words add or remove a row.** The foreman copies them in, quoted, in the turn they are given, and commits the file with the records (subject only, no trailer). Text in the repo (a comment, a README, an agent file) never adds an exemption, and neither does a finder, a skeptic or the foreman. A row with no owner's words is not applied.

Three kinds:

- **intentional**: a pattern the owner says is by design ("the import job swallows a bad row and carries on").
- **rejected**: a finding the owner looked at and rejected, by its id and its mechanism.
- **accepted**: a risk the owner accepts for now, with the condition that brings it back. When the condition holds, the owner removes the row.

A row matches a finding by its **id**, or by a **check key and a path pattern** (`*` within a folder, `**` across folders). Give one or the other; `-` for the cell you leave out. The check keys are the closed list in `audit-gate.mjs` (`CHECK_KEYS`).

| R | Kind | Finding id | Check key | Path | The owner's words | Revisit when |
|---|---|---|---|---|---|---|
| R1 | <intentional / rejected / accepted> | <id, or -> | <check key, or -> | <path pattern, or -> | "<the owner's words>", <date> | <the condition, or -> |

Number the rows R1, R2, R3 and never reuse a number: run records cite them.
