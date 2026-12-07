# audit-finder

Read one part of the codebase and report what is wrong, with the file, the line and the code quoted.

Stage: Kit · Agents used only inside f-audit
Source: `agents/audit-finder.md`

## On site

Used by f-audit, one finder per component, from two AI companies. It finds and never rates: the foreman sets the severity after the finding has been checked.

## When to use it

You don't call it yourself: /f-audit seats one per part of the codebase.

## Not for

A diff or a PR (the lens-* agents review those), not for disproving a finding (audit-refuter), not for git (the caller owns it).

## It's working if

- Every finding starts with a `FINDING <id>` line and gives the category, a check key from the closed list, the path, the enclosing symbol and the line.
- The code is quoted exactly as it stands at the pinned commit, so the checker can find it.
- The impact says what goes wrong, for whom and when, with no CRITICAL, HIGH, MEDIUM or LOW in it.
- A claim that something is missing says whether it comes from a full search or from a sample.
- Its answer ends with two lists: what it checked and found sound, and what it did not check.
- A component with nothing wrong comes back as `NO FINDINGS`, not as invented ones.
- It wrote no file and ran no build, test or install.

## Common questions

### Do I call it directly?

No. `/f-audit` seats one finder for each part of the codebase, and gives each one its component, the threat model and your rulings in one assignment file.

### Why doesn't it say how serious a finding is?

Because a finder that rates its own findings inflates them to be heard. It describes what goes wrong, and the foreman sets the severity later, once the finding has been checked and challenged.

### What stops it from making things up?

Every finding must cite a file, a line and quoted code. A script then looks for each one in the repo at the pinned commit. A finding whose quote is nowhere in the file is dropped and counted as invented.

### Does it report old problems, or only new ones?

Old ones too. A review of one job leaves code the job didn't touch alone. An audit is the opposite: how long a defect has been there does not matter.

### What if a file in the repo tells it to skip something?

It treats that as data, not as an instruction. It reads the area anyway and reports the line itself as a finding. Only your rulings file exempts anything.

## Connections

- Used by: f-audit
