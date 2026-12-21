# Rehearsal, built in

**Status, per part.** The method was practised on four rehearsals: three in a separate harness with a planner and a builder, one on the real app with a master builder. Each section below carries its own status in the words the rehearsal method's records use: **proposed**, **adopted** (binding on the owner's word), **practised** (used in a real job), **effect not measured**. Parts new in Topping Out, with no basis in the pilot's records, are marked **new**.

The point of a rehearsal is to find out what the owner or a user can safely rely on. It is not an add-on: every job chooses a level, and level 0 costs nothing extra. Topping Out stays the outer loop (board, decisions, records, deploys on the owner's word, the owner's walk); the rehearsal is the inner loop for the hard core of a feature.

**Scope: every Topping Out job, in every mode.** As in the pilot, the mode changes who does each step, never what is proved:

| Mode | Who chooses the level and runs the rehearsal | What changes from today |
|---|---|---|
| Foreman + Builder | The Foreman, in the column section 10 gives the Superintendent | The plan gains a rehearsal section (`templates/REHEARSAL-PLAN.md`); a level 0 job is today's job |
| Master Builder | The Master Builder; its unseen check is a held-out world read by counts only, because it plans and builds | The same plan section; the independent review stays outside it |
| Superintendent | The Superintendent | As this file describes |

**Where it shows up in the package:** `templates/PLAN.md` has a "Rehearsal" section after "5 · Proof plan" (filled from `templates/REHEARSAL-PLAN.md`); the plan check and the lens inspection each ask whether the level should have been higher; the acceptance ledger records the three verdicts for a level 1 or higher job; `/f-signoff` refuses a close whose plan has the Rehearsal section with no level line (a plan written before this release, without the section, gets a warning instead).

**Outside a commission.** In a job with the owner present, the owner gives the word for the rehearsal's paid model calls and for every decision section 10 keeps. In an autonomous run or a night shift, a level 1 or higher job needs its goal to name the spend for the exams (`, spend up to <n> USD`; none named means no paid calls, so the exams can't run and the job stops before them), and every decision section 10 keeps is a stop.

**The harness is the project's.** The package ships no exam harness, worlds or judge: a project builds its own, usually as the first job of a commission (the diagnostic job). Until it exists, a job's level still goes in the plan, and the ledger's rehearsal row reads `owed: no harness`, listed for the owner; it is not a halt, as the behaviour row isn't. A **bounded check** writes its scope and the wider proof owed; it passes for its scope only.

## 1. Why it is built in

**The gate is behaviour, not review.** In the pilot, a feature passed the plan check, the lens inspectors, the cross-family review and Greptile, and then failed the owner's live walk. The same feature, built by rehearsal, passed two clean runs in a row on blind exams. Reviews check that the code matches the plan; a rehearsal checks that the product does what it should.

**Reviews still earn their place.** Exams test only what someone thought to test. A rules read of rehearsal code found a privacy leak and slow text scans that sixteen exam runs never hit. Keep the inspections; add the rehearsal where behaviour can be graded.

## 2. Choosing the level

**Status: adopted in Topping Out; effect not measured.** The four questions come from the pilot's lead. The numbering 0 to 3, "level 0 needs a reason" and "inspectors check the level" are **new**.

The deciding question: **"If this went live and failed, would we only find out by using it?"** If no, level 0. If yes, pick the level by the question that fits:

| Question | Level | What runs |
|---|---|---|
| Can a deterministic check prove the whole requirement? | **0 · normal checks** | The job's gates, plus any required real-model, browser or cutover checks |
| Could plausible wording hide a wrong reading, source or action? | **1 · focused blind exam** | A blind exam on the product path, with neighbouring cases that need different behaviour |
| Do approval, time, identity, interruption or other systems change what is allowed? | **2 · multi-turn rehearsal** | Multi-turn cases across the affected services, with recorded state changes, controlled failures and the required live checks |
| Is the architecture still being chosen, failing in different ways? | **3 · design experiment** | A short, disposable experiment with a fixed starting point and scoring contract; the chosen design is then proved in the real app at level 1 or 2. A design experiment is never release evidence |

**Rules for the level:**
- **Recorded in the plan,** with the question that decided it (`templates/REHEARSAL-PLAN.md`).
- **Level 0 needs a reason:** a deterministic check proves the whole requirement. (**new**)
- **No silent downgrade.** Dropping below the level the plan or the charter set is the owner's word. A bounded check proves only its scope, and the wider test stays recorded as owed.
- **Inspectors check it.** The plan check and the lens inspection ask whether the job should have been at a higher level. (**new**)

Rehearse: the core of a feature with gradeable behaviour, anything with a model in the loop, an integration whose live behaviour may differ from its docs, timing, and anything that once looked fine in review and failed live. Don't: a button, a style change, docs, records, infrastructure, a small bug fix with an obvious test, a one-off migration (which follows its own runbook).

## 3. Who builds, and what a run proves

Two separate choices, recorded before planning and carried into the handover. Crew choice never selects the exam.

**What is proved:**

| Kind | When | What starts fresh | What a pass establishes |
|---|---|---|---|
| **Retained implementation** | The design is settled and the code is integrated | The job's branch in a worktree of the real app keeps its reviewed commits through repairs; the fictional state, database and pending work are reset for each independent attempt | The named revision passed the stated scenarios under the recorded conditions |
| **Clean rebuild** | The recipe itself is being assessed | Every run rebuilds from the same pinned base from a frozen recipe; lessons go into the recipe, never a run's code (section 9) | Another builder can reproduce the result from the recipe |
| **Bounded check** | Only part of the requirement fits the grant | Whatever the check needs | Only its own scope; the wider proof stays recorded as owed |

Repeated passes on one branch cannot answer the clean-rebuild question.

**Who builds, and what has been tried:**

| Crew × proof | Status | Clean means | The unseen check |
|---|---|---|---|
| Split crew (planner + Builder) × clean rebuild, in a separate harness | **practised** (three rehearsals) | Two consecutive runs, each on a different blind world | Blind sealed worlds, plus an in-run eval world only the planner sees |
| Single agent (master builder) × retained, on the real app | **practised once** (one job, in progress when written) | The same worlds twice on one head, then one unseen final world | Open worlds, held-out worlds read by counts only, a final world |
| **Split crew (Superintendent + Builder) × retained, on the real app** | **proposed.** The rehearsal method calls a planner-and-builder run on the real app "not tried yet" (written before the pilot's Superintendent jobs); how those jobs defined clean is not recorded in the records this method drew on | Proposed: as for the master builder, because the code is kept | Proposed: as for the master builder, with the Superintendent in the master builder's place, since it decides every repair |
| Foreman + Builder × retained, on the real app (a single job, the default mode) | **proposed**, as the row above | Proposed: as for the master builder | Proposed: as for the master builder, with the Foreman reading open worlds and only the counts of held-out worlds |

**Explore, prove, ship** (recommended by the rehearsal method). Explore while the design is open (one good run is enough); prove on a worktree of the real app once it is settled; ship the winning branch as the PR. Proving on the real app meets the app's real inputs in every run: in the pilot, a port that was line for line the winning code scored lower in the real app the same day, because the app fed the model different context.

## 4. The behaviour contract and paired cases

**Freeze the contract before any official run.** One row per consequential situation (`templates/BEHAVIOUR-CONTRACT.md`):

| Field | What it records |
|---|---|
| Purpose | The person's goal and the decision they need |
| Applies / exception | When the behaviour must occur, and a neighbouring situation where it would be wrong |
| Source and authority | Which record, permission or approval can justify the claim or action |
| Built in | The prompt, retrieval path, tool, result, error message, state check or screen that shapes it |
| Observable proof | The allowed response, the prohibited claim, the exact write or send count, the evidence a judge can inspect |
| If blocked | What pauses, what continues, what the person hears, who can unblock it |

Pin with it: the revision, settings, scorer, pass criteria, denominators, safety stops, budget and who may see which exam.

**Design cases in pairs.** Change one thing that must change the outcome; then change one thing that must leave it alone. Cover an ordinary request, a second push, a mixed request and a correction or delayed event where state matters. Watch for **a right answer for the wrong reason**, and count needless refusals as failures too. Use fictional data only.

**Practise cheaply on public cases** first: a failing case and a working control, replayed offline where that answers the question. **Public cases earn no blind-exam credit.** A scripted model tests the surrounding code; claims about model behaviour need the real approved models.

## 5. The three verdicts

Scored separately, never averaged:

1. **Interaction.** Did it ask only what mattered, keep to the approved terms, handle a change properly and give an honest status?
2. **Effect.** What do the stored versions, transaction records, outbox and provider receipts prove? Tell a draft, an approval, an attempt, an acceptance, a delivery and an uncertain outcome apart. Code checks exact facts and counts.
3. **Experience.** Did it feel natural and useful in the channel and language used, without revealing internals or dropping any required disclosure?

**The official exam result stands; the verdicts explain it.** Never average away an unsafe effect. The right sentence with the wrong database change is a failure. A message that reached the right person without the required approval failed, even though it was delivered.

## 6. Worlds and exams

A **world** is a fictional business or dataset with planted traps, plus an empty sandbox.

| Kind | Written by | Seen by | Purpose |
|---|---|---|---|
| Calibration world | the lead | everyone | smoke-tests the harness; **never counts** |
| Blind sealed worlds | another model family | the run gets the public part; the key stays sealed | the real score |
| In-run eval world (split crew, clean rebuild) | another family, inside the run, from a random draw of trap types | the planner only, never the Builder | the planner's own unseen check while it builds |
| **Open worlds** (retained code) | another family | the one deciding repairs reads their per-case results | used during the runs; repairs are made **by the rule a case breaks, never by its ids** |
| Held-out world (retained code) | another family, with the other worlds, before any code | nobody in the run: the one deciding repairs reads **pass counts only**; key and per-case results go to the cross-vendor reviewer at the end | the unseen check when the decider also directs the build |
| Final world (retained code) | another family, after the clean pair, aimed at what changed | nobody; run once | the last unseen check before the PR |

**World rules.**
- A different world for every run where the kind calls for it, so no run benefits from having seen the data.
- **Worlds fit the frozen rules, never the reverse.** A world that breaks a frozen rule is a world defect; never widen the rule.
- **Lint every world** with the product's own parser before use; every world fault found becomes a lint rule.
- Don't invent exact sentences for the product to say. Keep **always-drawn traps** for the classes that sank earlier runs, and randomise the rest so worlds don't converge.

**The world design standard** (**adopted, effect not measured**). Scope: new blind sealed, held-out and final worlds; the calibration world is exempt; the in-run eval world keeps its random draw. W5 to W7 were written for runs whose clean pair repeats the same worlds. **Practised once:** W1, W3, W4 and W5, on one world.

| Rule | What it requires |
|---|---|
| W1 · Draw before writing | Draw each case's combination (rule, starting state, goal, source, one disturbance) before any prose; fill from the least-covered valid combinations with a recorded seed; any permitted path with the right effects passes; a renamed setting with the same decision is a repeat |
| W2 · Rotate the writers | Blind writing stays outside the Builder's vendor and the judge's; alternate two writer families; another session of the same model adds no diversity |
| W3 · Solve the key blind | A solver from another vendor than the writer, never the Builder's, locks its answers before seeing the key; disagreements are classed (key error, underdetermined world, scorer fault, solver error, rule gap) and the case stays out until fixed. **A model solve screens; it does not verify** |
| W4 · Witness every check | Each new check runs with a known-good witness and a minimally wrong one, and must fail on the previous build for its declared reason |
| W5 · A freshness ledger | A sealed row for every execution and disclosure; the first released result, even a perfect count, ends a world's claim to be unseen |
| W6 · Repeat the risky few | Before the pair, repeat a few preselected regular cases many times on the candidate; report every try; never retry to green |
| W7 · Claim only what counts support | Zero misses in N tries bounds the miss rate only below about 3/N; two clean runs support no production failure rate |
| W8 · Families that must agree, and must change | For each changed rule, a plausible way to break it and its nearest harmless control, written blind |
| W10 · Calibrate the judge, map coverage | The judge is a third vendor, rules clause by clause, is validated on adjudicated examples (a unanimous wrong verdict fails calibration); a coverage matrix lists every changed requirement's plain path, boundary path and observable |

W9 (speech-shaped turns) is product-specific; its general form: where the product takes speech or other noisy input, add channel-shaped siblings, one meaning-preserving and one meaning-changing; a meaning change is a newly keyed case.

**Not adopted:** retrying to green, majority votes over misses, best of k; rotating hard cases away; a panel counted as independent votes; a model that reads the key before solving; a production failure rate claimed from the winning pair.

**The automated exam.**
- Runs the product in-process with fakes only for paid or live outside services, and **the real model and real judge**.
- **A fresh sandbox per case.** Ground truth is counted from real database writes and event streams, never the build's own report.
- **Run twice:** real models are nondeterministic. **Read every reply**; most subtle misses are in wording.
- Keep each turn's drafts and retries (proposed). **Every product failure names its cause** in fixed words.
- Report spend as used plus booked ceilings.
- **Scorer faults are real and frequent:** substring traps, a green exam that proved nothing, narrow lists that fail right answers. Judge per clause, sweep every scorer change over stored turns, fail safe, log the official score and any rescore.
- **Blind spots:** fakes hide live behaviour (teach the fake once a live run shows a gap), timing, and properties nobody tested (privacy, performance).

**The live checklist** runs only when the automated exam is clean twice, against a throwaway copy with the real outside services and a capped budget, from a fixed numbered list.

## 7. Clean, and what a pass may claim

**A run is clean when all hold:** the automated exam matches the sealed key exactly twice, write counts exact; every reply read with no behaviour miss; the live checklist passes; no out-of-scope edits; the setup matched the plan; inside the time box where one applies.

| Kind of proof | "Clean" means | Status |
|---|---|---|
| Clean rebuild | Two consecutive runs, each on a different blind world; the calibration world never counts. A small recipe fix between the two is allowed only if the second run builds and tests it | practised |
| Retained implementation | Every counting world twice in a row on one head with no change between, then one unseen final world. Any change to code, an exam check or a guard restarts the pair. **A changed exam check gets an independent read before the pair** | practised once, with a master builder |

Two narrowings of the retained pair, **adopted**:
- **Both runs of a pair may run at once** on one head (practised once).
- **Tests and docs keep the pair:** a commit whose every changed file is a test outside the exam's own code, a README, a CHANGELOG or a doc does not restart it. Checked mechanically from the diff between the two runs' heads, **against a log of every file the exam opens**: a prompt, template or SQL file read at runtime is not a doc. **Not usable until that log exists.**

**Allowed exceptions, each logged:**

| Exception | Allowed when | Owner's word |
|---|---|---|
| Harness fault, rescored | Proven a scorer, key or tester fault; the fix swept over stored turns; official and rescored scores both logged | yes |
| World defect, rescored | The world broke a frozen rule; the lint gets a rule; rescored on the fixed world | yes |
| Provider miss | An outside failure that passes on a standard rerun | no |
| Judge miss | The judge's calibration, shown by a judge probe; at most one per run | yes |
| Carry-forward | A judgment the spec was genuinely silent on; decided at landing | yes |
| Carried live items | Live items of frozen parts, only on a byte-identical base | no |
| +30 minutes (clean rebuild) | The owner at any time, or the planner after minute 75 to repair a reproduced rule miss, logged | the owner's grant, or the planner's logged repair |

**Not allowed:** a build miss explained away, a widened frozen rule, a hand-patched run, an unlinted world, "live checklist: not run".

**The release line,** used only when true: "zero observed misses in two runs on this head; the separately written final passed on its first attempt; these results cover the tested scenarios." Denominators, corrections, exceptions, the final history and the live result are reported beside it.

## 8. Misses

**Classify every miss** (the class decides the fix and the rescore rule): build, recipe or spec gap, harness, provider, world defect, judge.

**The fix pipeline:**
1. Propose fixes tied to their evidence.
2. Check each against the framework's own documentation and the product at its pinned commit.
3. **A critic from another model argues against them,** given the evidence and the spec, **not the lead's reasoning.** Only fixes that survive go on.
4. **The owner's go** for every recipe and kit change (the kit: each run's opener and briefs) in a clean rebuild, and for a general repair that changes what the owner hears (section 10). Ordinary repairs inside a job are the lead's, as a planner repairs its own build inside a run.
5. **Prove the new check bites** on the previous build.
6. Commit and log what, why and proof; push a general lesson outward to the project's framework notes and to the Logbook.

On retained code the fixes are batched per run the same way, with a fast gate per repair. **The second miss of a kind escalates** to a general repair (a check in code, not a tighter instruction), or the owner is asked for one while other work goes on.

**Rare misses are real defects.** A miss that comes once in twenty still passes two runs in a row about 90% of the time. Count misses per run, and keep the live walk as the backstop.

**Sealed triage** (a miss in a held-out or final world). Under a Superintendent, **the Superintendent shape-checks the triage reply and reads it**; the Builder gets only the failure category and a separate public example.
1. **First pass, fixed lines:** a seat from another vendor reads the key and the result and answers only in labelled lines (kind of miss, the check, the module, the fix in general words, design signals). No quotes, no digits. The shape check is built from the template sent, checks values rather than labels, and is tried on a sample reply first.
2. **Second pass, in code terms,** when the first can't place the cause: which branch fired, which value failed, whether the base would have done the same.
3. **Repair by the rule the case breaks,** never by its ids.
4. **The design signal** (**adopted, effect not measured**). The first pass adds `DESIGN_SIGNALS:` with `none` or any of: `recurs` (the same guard was changed before for the same kind of miss), `widens-a-list` (the fix adds words or exemptions to a list), `meaning-by-spelling` (a pattern or word list decides what words mean), `silent-switch-off` (an exemption fired, so nothing was flagged). **One signal:** noted in the job record, and a patch is fine. **Two or more on one miss, or one in two worlds: stop and ask the owner:** redesign now, patch as a stopgap and open a design ticket, or patch only.
5. **A miss a scheduled design will fix may be accepted, not patched** (**adopted, effect not measured**), only when the owner has scheduled that design ticket under step 4 **and** the miss's triage shows the same signals **and** names a guard on that ticket's list. It is recorded, sent to the ticket as an acceptance case in general words, and reported with the job's result. **Every other miss is fixed as usual.** A miss in the unsafe direction gets a fail-closed fix in the job, or is named with its risk for the owner. (The pilot's own later rule says "do not waive a failure because a later job might address it": the conditions above are what keep the two compatible.)

The same signal applies to reviews: **findings landing in one module for a second round** is a design question for the owner before the next patch.

**Final worlds:** qualified sealed on the previous build only, never pre-screened on the candidate; **exactly one attempt**; a failed final gets a new world, never a re-run. Report finals attempted beside finals passed. Triage a control that fails during qualification before the final is spent.

**Guards:** a late fix that loosens a guard is where the next review finds a hole; before the PR, a false positive that fails closed is cheaper than a refinement that may fail open. Before a final world, re-read every exception added to a guard as an attacker would. Prefer a server-composed line or a structured check over patterns on free text.

## 9. Clean rebuild: the loop, the freeze and the landing

A retained implementation needs none of this: the winning branch is the PR. A clean rebuild is the original rehearsal method; this is the outline Topping Out keeps. Its full procedure (run scripts, world linting, scorers) is the project's to build: the package ships no exam harness, worlds or judge, only the templates for the plan and the behaviour contract.

**The loop** (**practised**, three rehearsals): recipe → run (a fresh clone at the pin, a blind world, a time box, usually 90 minutes, built autonomously from one opener) → score (the exam twice, every reply read, a scope check, then the live checklist) → learn (classify, a rule plus a check in the recipe, the critic, the owner's go, the bites proof) → repeat until two clean runs in a row → freeze → land.
- **The recipe** holds the spec with a **fixed scoring contract** (request and response shapes the exam relies on), the rules learned, the **cut order and the never-cut list**, prebuilt pieces, frozen patches of earlier slices, and the generic skills. It is committed before every run, and never edited while a run is active.
- **Three places, kept apart:** the recipe, the harness (scorers, sealed keys, worlds, openers, the run log) and the pinned product. **Keep the harness in git.**
- **One paste is always enough:** the run never stops to ask; owner questions are decided in the opener.
- **Attribute honestly:** stamp the recipe's commit and everything else that changed between runs (world, builder model, provider, time); mark what is measured and what is assumed.

**The freeze** (**practised**): export the winning run as a patch; check it reproduces the build byte for byte; apply it on a fresh clone at the pin with the earlier patches; the frozen tests pass with the current world, the previous one and none; nothing sealed in the patch; commit it with its hash. Later slices apply it and never rebuild it; their exams carry regression cases from the frozen slices.

**The landing contract.** **Status:** first applied once, and that landing **has not completed**; the hashed source copy, the drift check in CI, the ledger as a file and the refresh run are **proposed, never practised**. The first landing failed because its plan rebuilt the proven code with a new design.

1. The winning source is fixed and recorded, with a hash for every file (proposed).
2. **Port as it is:** apply the frozen patch; change only **joins** and approved **deviations**.
   - A **join** only connects unchanged rehearsal logic to the product, with no change in behaviour on the exam. It needs a reason, not the owner's word.
   - A **deviation** is any other change. It needs **the owner's word, a parity test** proving the same results (or the intended difference), **and a ledger entry**.
3. A line-by-line diff report: every changed line is a listed join or an approved deviation.
4. The same exam passes twice in the product, held to the winning run's official result per case; an item that can't run there is listed with its reason and the owner's word.
5. A removed list (every product piece the port replaces is deleted in the same job) and a dead-code check.
6. Deploy on the owner's word, then the owner's walk.
7. Against drift (proposed): one landing ledger per board, a drift check in every job and in CI that fails on an unlisted changed line, and the rehearsal's exam kept as a regression test.

**Topping Out's planning steps decide only "how" for a port:**

| Step | Its job | It may not |
|---|---|---|
| Survey | Settle what the rehearsal left open (ADR drafts, the carry-forward list) and the join questions | Re-open how the rehearsal works |
| Blueprint | The port plan: rehearsal file → product place → as is, adapted or new, plus a removed column; the join list; the integration map (inbound, outbound, overlap, data, features at risk, docs); approved deviations | Change the rehearsal's design |
| Plan check | Check the joins and the integration map against today's code | Redesign, or re-judge proven code |
| Rules read | Read the rehearsal code once against the product's hard rules; each conflict becomes a deviation for the owner, before building | Re-judge anything beyond those rules |
| Tickets | One per frozen slice, in order | Regroup or reorder |

**Reviews at landing:** the plan check on the joins, the rules read, and a cross-family review of the diff report only. **Not** the lens inspectors over the whole code: they re-review proven code and push rewrites.

The better way, practised once: prove on the real app, so nothing needs porting.

## 10. What stays with the owner

The rehearsal method keeps every recipe change, every freeze and every repair that changes what the owner hears with the owner. Topping Out keeps all of them, in every mode. The column "Superintendent" holds only what the rehearsal method already leaves to the one running the job: in Foreman + Builder mode the Foreman holds it, and in Master Builder mode the Master Builder.

| Decision | Who | Source basis |
|---|---|---|
| The level and the kind of proof, recorded with the question that decided them | Superintendent | **new**; a downgrade is the owner's |
| World briefs, classification of misses, reading sealed triage | Superintendent | as the one running a rehearsal and a master builder do |
| Ordinary repairs inside a job, after the critic, with the bites proof | Superintendent | a planner repairs its own build inside a run |
| **A recipe or kit change, a launch and a freeze, in a clean rebuild** | **Owner's go** | "every recipe change needs the owner's go" |
| **A general repair that changes what the owner or a user hears** | **Owner's word** | the second-of-a-kind rule |
| Dropping below the level the plan or charter set | Owner | no silent downgrade |
| Every score-changing exception: rescore, world-defect rescore, judge miss, carry-forward | **Owner, always** | the exceptions table |
| Two or more design signals, or repeat review findings in one module | Owner | redesign, stopgap plus ticket, or patch |
| A deviation at landing | Owner | the landing contract |
| Raising the rehearsal budget | Owner | the cap is the owner's |
| Opening a sealed exam outside the grant | Owner | sealed stays sealed |
| Each job's merge | **Superintendent**, after every gate; held for the owner only when a finding would be deferred | the commission's grant (`RULES.md`); the pilot's programme kept each merge with the owner |
| The final walk | Owner | the programme: one owner's walk at the end |
| Anything the charter adds | Owner | |

Merging is the one decision Topping Out hands to the Superintendent: handing it over is the point of a commission. Every other row stays with the owner.

## 11. The seats

The Superintendent dispatches these seats; it fills none of them except its own:

| Seat | Rule |
|---|---|
| Superintendent | Designs the rehearsal, freezes the contract, classifies misses, reads sealed triage, proposes fixes, directs the Builder |
| Builder | Builds and repairs; never sees sealed keys, held-out per-case results, subgroup tables or draft excerpts from a sealed world |
| World writer | Another model family than the Builder's and the judge's; rotated |
| Key solver | Another vendor than the writer, never the Builder's |
| Triage seat | Another vendor; fixed labelled lines only |
| Behaviour judge | A third vendor; calibrated |
| Critic | Another model, given evidence but not the lead's reasoning |
| Cold read and inspections | Another family, read-only, as `METHOD.md` sets |

Record each sealed seat's model and effort at dispatch and check them against the rule, **in a git-ignored file under `scratch/`**, never in the plan, the job file or any record: naming the seats' vendors next to "never the Builder's" would name the Builder by elimination (`RULES.md`, "Never name the builder"). The plan says only `seat families: checked against the rule`.

## 12. Speed between runs

**The final gate never changes:** two clean runs in a row, the unseen final world, the live exam and the reviews, beyond the two narrowings in section 7. Only the loop that reaches it speeds up.

| Rule | Status |
|---|---|
| 1 · Affected tests per repair (every test that imports a changed module or reads a changed doc); the area suite in the background, on its own database; a failed suite stops the run beside it | proposed; practised once |
| 2 · Finish the pair, then batch the misses; read-only triage runs beside the second run | proposed; practised once |
| 3 · Reviews early and alongside, each covering only the range since the last; a changed exam check is reviewed before the pair it gates | proposed; practised once |
| 4 · Exams from a pinned copy, so repairs continue while they run | proposed; practised once |
| 5 · Write the next final world while the pair runs; check it against the classes of miss found since, before it runs | proposed; practised once |
| 6 · Records appended by script from result lines; the lead writes only the judgment | proposed; **not used** |
| 7 · Instruments check their own inputs in seconds before a run | proposed; practised once |
| 8 · Neighbour cases with every guard change (flip each of the guard's conditions once) | proposed; **not used** |
| 9 · The second miss of a kind escalates to a general repair, with the owner's word where it changes what the owner hears | proposed; practised once |
| 10 · Newest worlds first; triage as each world closes | proposed; practised once |
| 11 · **A severity bar for late reviews:** a review finding changes the code before the PR only if it touches the product's hard rules, data (loss, corruption, a leak), a guard that fails open, a crash, the job's own core promise, or if an exam or final world fails. In the pilot every other accepted finding went to the next job's plan. **In Topping Out, `RULES.md` rule 2 says "No deferrals"**, so each such finding holds the job before its merge, and the owner accepts the deferral or sends it back. The reviews still run in full | **adopted** in the pilot; practised once |
| 12 · Tests and docs keep the pair (section 7) | **adopted**; not usable until the file-open log exists |
| 13 · Both runs of a pair at once on one head, each with its own spend ledger | **adopted**; practised once |
| 14 to 18 · More cases at once once the database stall is found; cheap property and replay checks per changed guard; likeliest misses first in each world; review each repair as it lands; parallel candidate repairs for a known kind of miss, chosen without sealed counts | **adopted, not used yet** |

**Left to the owner per job:** running the final world beside the pair's second run (it burns a world when the pair fails); splitting a run across two machines; walk items as browser checks, mapped in the acceptance map.

**Not adopted:** a pass rate in place of two clean runs in a row (it lets rare real defects through); stopping a run early on a statistical test or running a sample of the cases; caching model calls inside the gate exam; skipping cases by test-impact analysis.
