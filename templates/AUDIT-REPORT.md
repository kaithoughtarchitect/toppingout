pinned: <sha> <date>

# <Product>: audit run record, <date>

**By:** the foreman, with `/f-audit` (`skills/f-audit/SKILL.md`), against `<remote>/<main>` at the pin above. The first line of this file stays exactly `pinned: <full sha> <YYYY-MM-DD>`: `skills/f-audit/audit-due.mjs` reads it. Every number below is pasted from a command's output in the same turn (`RULES.md` rule 16). No model, vendor or tool is named in this file (`RULES.md`, "Builder hygiene"): seats are family A, family B.

**Threat model:** <the repo profile's "Threat model" row, as the owner confirmed it for this run: who uses it, what data it holds, live or pre-launch, team size, whether the records repo and the target repo are private or public>
**Owner confirmed it:** "<the owner's words>", <date>
**Seats:** host family A, as its own subagents: <n> finders, <n> skeptics · <the dispatcher's `AUDIT_DISPATCH_SEATS` line for the find run> · <its line for the refute run> · paid seats: <none | family <X>, cap <n> USD, the owner's words quoted>
**Rulings file:** `<path>` at `<records sha>`, <n> rulings in force
**Main moved during the run:** <no | yes: `<remote>/<main>` was at `<sha>` at the end of phase 3; every finding stays bound to the pin>

## Headline

| | CRITICAL | HIGH | MEDIUM | LOW | no severity (architecture, dead code) |
|---|---|---|---|---|---|
| confirmed (a skeptic of another family) | <n> | <n> | <n> | <n> | <n> |
| shown by a command only (present, absent) | <n> | <n> | <n> | <n> | <n> |
| disputed | <n> | <n> | | | |
| unchallenged | | | <n> | <n> | <n> |

**Since the last audit** (`<path of its run record>`, or "this is the first"): <n> new · <n> seen before and still present · <n> resolved (by a command) · <n> seen before, not kept.

## Coverage

What was read, by whom, and what was not. A path with no row here was not audited.

| Component | Paths | Categories | Read by | Notes |
|---|---|---|---|---|
| <id> | <paths> | <categories> | family A / family B / both | <hot spot, sensitive data, or blank> |

**Skipped, each with its reason:**
- `<path>`: <vendored / generated / binary / out of the product, as decided at phase 0 or by the inventory>

**Not checked** (what the seats said they did not get to, findings set aside after their repair round, and findings git could not look up): <list, or none>
**Seats that returned nothing:** <component and family, with the reason in neutral words (not found, usage limit, wrong shape, timed out), or none>

## Tools (phase 1)

| Tool | Command (from the profile's "Audit tools" row) | Result at the pin |
|---|---|---|
| Tests | <main's CI run, or the adapter in the audit's worktree at the pin> | <passed n, failed n; the reds "Base green here" already lists> |
| Linter | <command, or none> | <n reports, or "nothing to run"> |
| Type checker | <command, or none> | |
| Dependency audit | <command, or none> | |
| Static analysis | <command, or none> | |
| Secrets scanner | <command, or none> | <n; a live secret went to the owner at once and is not listed here> |

A tool that does not exist is "nothing to run", and that absence is a finding below.

## Confirmed

One row per finding, grouped by root cause. Status is `confirmed` (a skeptic of another family), or what the finding's own command showed and nobody judged: `present by command` (the code is there) or `absent by command` (the thing said to be missing is missing). A command shows that the code is there, never that it is harmful.

| Id | Severity | Status | Where | What goes wrong, for whom, when | How to check | Job |
|---|---|---|---|---|---|---|
| <id> | <CRITICAL / HIGH / MEDIUM / LOW> | <status> | `<path>:<line>` `<symbol>` | <one or two lines> | <the command, or the steps> | <board id, "deferred" or "ruling R<n>"> |

A severity the threat model moved carries its reason: <id: rated <X> and not <Y> because <the threat model's line>>.

## Disputed (for the owner)

On HIGH or CRITICAL only: a refutation the foreman could not reproduce from its cited defence, and any CRITICAL-versus-HIGH split. Both sides, no pick.

| Id | The finding | The other side | What would settle it |
|---|---|---|---|
| <id> | <claim, `path:line`> | <the cited defence, or the other rating and why> | <the check> |

## Unchallenged

Findings outside the challenged set and the sample. Each was checked by the gate (the file, the line, the quote are real) and by nobody else. <If one family only: "single family: not independently checked" applies to every finding in this run that no command settled.>

| Id | Provisional severity | Where | Claim | Job |
|---|---|---|---|---|

## Refuted (kept, with the cited defence)

| Id | Where | The cited defence (`file:line`) | Reproduced by the foreman |
|---|---|---|---|

## Unverifiable

| Id | Where | Why it could not be settled | What it would take |
|---|---|---|---|

## Architecture and dead code

A label, never a severity: Strong, Worth exploring or Speculative.

| Id | Label | Where | Claim |
|---|---|---|---|

## Re-checks of earlier audit jobs

Open jobs on earlier audit boards, each by its own ticket's check (`audit-gate.mjs recheck`). Resolved only on that evidence.

| Board and job | Check | Result |
|---|---|---|
| <slug> <id> | <command> | <still present / resolved by command / not settled: why> |

## Security findings and visibility

<Both repos private: full detail above and in the tickets. | The records repo or the target repo is public or shared: <n> HIGH or CRITICAL security findings are not listed here and are not filed as jobs; the owner was told on <date>.>

## Counts (pasted from `audit-gate.mjs`)

- **This run:** raised <n> · kept <n> · invented <n> (dropped) · relocated <n> · duplicates merged <n> · same id kept apart <n> · suppressed by a ruling <n> (<R1: n, R2: n>) · capped <n> · set aside as not checked <n>
- **Phase 5:** challenged <n> (seed <n>) · confirmed <n> · refuted <n> · unverifiable <n> · disputed <n> · unchallenged <n> · present by command <n> · absent by command <n> · refuted by command <n>
- **The random sample:** <n> refuted of <n> judged, of <n> sampled (`AUDIT_GATE_SAMPLE`). A rough estimate of how many unchallenged findings are wrong, from a sample of this size.
- **About the previous audit** (left out on the first run): of its board's <n> jobs, <n> reproduced (the job's failing test), <n> closed "does not reproduce" (with the command), <n> fixed or accepted before this run.

## Cost, as read

- Paid seats: <n> USD, read from the seats' own usage (`AUDIT_DISPATCH_SPEND`), cap <n> USD; <n> assignment(s) cut off with their spend unknown. <or: none>
- Wall time: <start> to <end>.
- Agents: family A <n>, family B <n>, of the <n> agreed at phase 0 (hard cap 30).
- Subscription and host usage not measured. The phase 0 figure was an estimate: <what was said>.

## The owner's pick (phase 7)

**Proposed keep set:** <ids, grouped one job per root cause and footprint>
**The owner's reply:** "<the owner's words>", <date>
**Rejected, now rulings:** <id -> R<n>> · **Risk accepted, now a ruling:** <id -> R<n>, revisit when <condition>> · **Deferred** (stay here; the next audit lists a re-found one as "seen before, not kept"): <ids>

### Finding-to-job map

Checked before every board event, so a re-run never files a finding twice.

| Finding ids | Board | Job | Ticket |
|---|---|---|---|
| <id, id> | `foreman/projects/<slug>/BOARD.json` | <job id> | `<ticket path>` |

<Or: "Zero kept: no board. The audit is done.">

## Phases

One line per phase, written on its own line when that phase ends, 0 to 8: `phase: <n> done`. A session that dies resumes from the last one here. Without the line for phase 7 this record is unfinished and is never the last audit.

<the first line goes here when phase 0 ends>
