# TICKET-<nn>: <title>

**Project:** `<project-slug>` · **Board:** <nn> · **Tracker key:** <an existing key, or "none (this file is the ticket)"> · **State:** see `BOARD.json` / the board page (never kept here)
**Needs:** <each job that must be merged first, with what this job uses from it: `03` (RecordStore in src/records/store.py); or "none"> · **Lands after (gates):** <order-only rules: a job or decision that must land first though nothing is used from it; or "none"> · **Unblocks:** <job ids>

## Why this job
<What it makes possible for the head, in two or three sentences.>

## Acceptance (verbatim from the project's plan)
- <VPn, or the part of it this job carries, quoted exactly>
- <the negative controls it must pass, quoted exactly>

## Inherited decisions
<D-ids from the project that bind this ticket, each with its one-line text. The job's scoping may not reopen them.>

## Traps and sources
<Only what binds this ticket; "none" if nothing does. No code paths or line numbers. A small exact value, field, enum or state shape from a live probe or a prototype goes inside its line when it says the rule better than prose, e.g. `notify: "none"`.>
- **Trap:** <one line: the known behaviour that breaks the obvious way> ([source](<link>))
- **Must not:** <one line> ([source](<link>))
- **Wording and screens:** <what it is> ([source](<link>)): a link only, never copied here, so it can't go out of date

## Scope
**In:** <the module area and files it owns>.
**Out:** <what neighbouring jobs own, with their ids>.
**Footprint:** <module folders, `src` and `tests` together, e.g. `src/catalogue/`, `tests/catalogue/`; never a file list>.
**Barriers:** <`migrations`, `deps`, `ci`, `config`, `schema`, `outside:<name>`, a hot file; or "none">.
**Consumes:** <interfaces read from other modules: a function, a type, a table; or "none">.
**Requires:** <what its machine must have: `screen`, `browser`, `owner`, `windows`, `macos`, `linux`, `docker`, `postgres`, `gpu`, `reach:<name>`; or "any machine">.
**Estimated work orders:** <n>, under the repo profile's "Max work orders per job".
**Difficulty:** <1-5> (<the checklist items that apply, `METHOD.md` §2 step 3a>) · **Builder recommended:** <standard / strong>. How hard, not how big: the owner picks the builder at the site walk, and it keeps the job to the end.
**Decisions this job owns:** <the shared questions it settles (a name, a format, an error policy), from the project's decision list; or "none">.

## Starting point (measured, with the commands)
<What the repository already holds for this job: files, partial work, tests. Updated whenever the ticket is picked.>
**Port or rewrite:** <proven code outside this branch, from the blueprint's line for this task: where it is, `port` / `adapt` / `rewrite`, and why; or "none". Its traps stand above, with a link inside this repo.>

## Fits one PR
One PR, one module area, roughly 8–9 work orders at most. If scoping shows it's bigger, split the job (`/f-schedule --split <project> <nn>`) rather than stretching the job.

## For a decision job only
**To decide:** <the question>. **Owner:** <who>. **Options and evidence:** <each option, what it costs, what it unblocks>. **Until decided:** <what stays visibly unavailable>.

## Record (filled at close)
Job: <J-number, archived job file> · PR: <#n> · Merge: <sha> · Verified: `M^{tree}` `<tree>` = the reviewed head's tree `<tree>` (`METHOD.md` §10 step 3) · Footprint misses: <files, or none> · Difficulty: <held / off: rated n, went like m / not valid: builder swapped>
