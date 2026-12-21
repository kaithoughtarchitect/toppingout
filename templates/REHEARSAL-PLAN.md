# Rehearsal plan: J<n>

Kept in the job folder beside `PLAN.md` (whose section 5b carries its first line), written before the first work order and frozen before any official run. In every mode: "the one running the job" is the Foreman, the Master Builder or the Superintendent.

## Level

- **Level:** <0 | 1 | 2 | 3>
- **The question that decided it:** <the matching question from `REHEARSAL.md` section 2>
- **Level set by the charter or an earlier plan, if any:** <level, or none>. Going below it needs the owner's word.
- **If level 0, why a deterministic check proves the whole requirement:** <reason>

## Who builds, and what the run proves

- **Crew:** <Foreman + Builder | Master Builder | Superintendent + Builder | planner + builder in a harness>
- **Kind of proof:** <retained implementation | clean rebuild | bounded check>
- **Status of this combination** (`REHEARSAL.md` section 3): <practised | practised once | proposed, untried>
- **If a bounded check:** what it proves, and the wider proof still owed: <…>
- **Explore, prove or ship stage:** <…>
- **Who reads sealed triage:** the one running the job (shape-checks first); the Builder gets the failure category and a public example only

## Frozen before official runs

| Item | Value |
|---|---|
| Behaviour contract | `<path>` (`templates/BEHAVIOUR-CONTRACT.md`) |
| Revision under test | <sha> |
| Settings and models of the product | <…> |
| Scorer and its version | <…> |
| Pass criteria and denominators | <…> |
| Safety stops | <…> |
| Budget for exams, triage and repair loops | <USD, used plus booked> |
| Exam access | who may see which world; what stays sealed |

## Worlds

| World | Kind | Writer family | Key solved blind by | Status in the freshness ledger |
|---|---|---|---|---|
| W<n> | <calibration / blind sealed / in-run eval / open / held-out / final> | `checked against the rule` | `checked against the rule` | <unseen / counts seen / triaged / spent> |

Open worlds: per-case results go to whoever decides repairs, and repairs follow the rule a case breaks, never its ids. Held-out worlds: counts only. Final world: one attempt.

- **Always-drawn traps:** <list>
- **Regression cases from earlier jobs** (in a commission, every earlier job's): <list or path>
- **Seats:** `seat families: checked against the rule`. The names, models and efforts of the writer, solver, judge, critic and triage seats go only in a git-ignored file under `scratch/` (`RULES.md`, "Never name the builder": vendors listed beside "never the Builder's" name it by elimination)

## Clean means here

<The definition from `REHEARSAL.md` section 7 that applies, and the final world rule.>

## Owner decisions this plan already holds

<Any exception or level change the owner has ruled on, with the owner's words.>
